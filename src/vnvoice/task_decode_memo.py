"""Exact, ephemeral, bounded replay of deterministic Whisper decoder output.

Never stores source-timed cues, audio, automatic-language hypotheses or failed
decodes. Every replay runs the ordinary projection and candidate gates again.
The calling stage still reserves its original logical inference budget.
"""
from collections import OrderedDict
from hashlib import sha256
import json
import math
from types import SimpleNamespace
from .speech_first import check


class TaskDecodeMemo:
    def __init__(self, model, cancel=None, *, max_entries=48, max_bytes=2*1024*1024):
        self.model=model
        self.cancel=cancel
        self.entries=OrderedDict()
        self.max_entries=max(0,max_entries)
        self.max_bytes=max(0,max_bytes)
        self.size=0
        self.peak=0
        self.calls=0
        self.hits=0
        self.seconds=0.
        self.saved_seconds=0.
        self._vnvoice_last_cache_hit=False

    def _key(self,audio,kwargs):
        import numpy as np
        # Preserve exact options, not only beam or transcript language.
        if (not self.max_entries or not self.max_bytes or
                type(kwargs.get('language')) is not str or not kwargs['language'].strip() or
                kwargs['language']=='auto' or kwargs.get('temperature')!=0. or
                kwargs.get('condition_on_previous_text') is not False or
                kwargs.get('vad_filter') is not False or kwargs.get('word_timestamps') is not True or
                kwargs.get('beam_size')==1 or # conflict verifier stays separate
                not isinstance(audio,np.ndarray) or audio.dtype!=np.float32 or audio.ndim!=1 or not audio.size or
                audio.size>16000*30 or not np.isfinite(audio).all()):
            return None
        if any(type(v) not in (bool,int,float,str,type(None)) or
               (type(v) is float and not math.isfinite(v)) for v in kwargs.values()): return None
        config=json.dumps(kwargs,sort_keys=True,separators=(',',':'),allow_nan=False)
        return (audio.size,config,sha256(np.ascontiguousarray(audio).view(np.uint8)).digest())

    def transcribe(self,audio,**kwargs):
        check(self.cancel)
        self._vnvoice_last_cache_hit=False
        key=self._key(audio,kwargs)
        duration=len(audio)/16000
        if key is not None and key in self.entries:
            payload,language=self.entries[key]
            self.entries.move_to_end(key)
            rows=[SimpleNamespace(**(r|{'words':[SimpleNamespace(**w) for w in r['words']]}))
                  for r in json.loads(payload)]
            check(self.cancel)
            self.hits+=1; self.saved_seconds+=duration
            self._vnvoice_last_cache_hit=True
            return iter(rows),SimpleNamespace(language=language)
        self.calls+=1; self.seconds+=duration
        rows,info=self.model.transcribe(audio,**kwargs)
        if key is None: return rows,info
        materialized=[]
        for row in rows:
            check(self.cancel);materialized.append(row)
        check(self.cancel)
        from .deep_gap_recovery import cacheable_context_rows
        from .asr_checkpoint import _row
        try:
            if (getattr(info,'language',kwargs['language'])==kwargs['language'] and
                    cacheable_context_rows(materialized,duration) and
                    all(0<=r.start<r.end<=duration for r in materialized)):
                payload=json.dumps([_row(r,duration) for r in materialized],ensure_ascii=False,allow_nan=False).encode()
                if len(payload)<=self.max_bytes:
                    while self.entries and (len(self.entries)>=self.max_entries or self.size+len(payload)>self.max_bytes):
                        _,(old,_)=self.entries.popitem(last=False);self.size-=len(old)
                    self.entries[key]=(payload,kwargs['language']);self.size+=len(payload)
                    self.peak=max(self.peak,self.size)
        except (ValueError,TypeError,AttributeError,OverflowError):
            pass
        return iter(materialized),info

    def report(self):
        return dict(actual_calls=self.calls,actual_audio_seconds=self.seconds,
                    exact_replays=self.hits,avoided_audio_seconds=self.saved_seconds,
                    peak_payload_bytes=self.peak,entries=len(self.entries),
                    logical_budget_unchanged=True)
