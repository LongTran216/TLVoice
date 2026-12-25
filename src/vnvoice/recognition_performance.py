"""Validated regional evidence cache and monotonic inference telemetry."""
from collections import OrderedDict
import hashlib
import json
import math
import os
from time import perf_counter
from pathlib import Path
from .asr_checkpoint import _checksum
from .cache_telemetry import record as record_cache
from .cache_eviction import linked

MAX_REGION_BYTES = 256*1024


def ctc_window_key(start_frame, end_frame, text):
    """Exact 16 kHz PCM window; caller namespaces by audio and model identity."""
    return ['ctc-pcm16-v1', int(start_frame), int(end_frame), text]


class EvidenceCache:
    def __init__(self, folder, kind, report):
        if kind not in ('independent', 'ctc'): raise ValueError('Unknown evidence kind')
        self.folder = Path(folder) if folder is not None else None
        self.kind, self.report = kind, report
        self._memory = OrderedDict()

    def valid(self, value):
        if self.kind == 'independent': return isinstance(value, str) and len(value) <= 32768
        return value is None or (isinstance(value, (tuple,list)) and len(value)==2 and all(type(x) in (int,float) and math.isfinite(x) for x in value) and 0 <= value[0] < value[1])

    def valid_for_key(self, key, value):
        if not self.valid(value): return False
        if self.kind != 'ctc' or not key or key[0] != 'ctc-pcm16-v1': return True
        if value is None: return True
        return (all(type(x) is int for x in value) and value[1]-value[0]>=80
                and value[1]*16<=key[2]-key[1])

    def run(self, key, compute, cancel=None):
        def check():
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng')
        check()
        keyhash=hashlib.sha256(json.dumps(key,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
        path=self.folder/f'evidence-{self.kind}-{keyhash}.json' if self.folder is not None else None
        def stamp():
            if path is None: return None
            from .cache_eviction import fingerprint, linked
            try:
                return None if linked(path) else fingerprint(path)
            except (OSError, ValueError):
                return None
        def remember(value, disk_stamp=None):
            if not self.valid_for_key(key, value): return value
            value = tuple(value) if isinstance(value, (list, tuple)) else value
            if path is None or disk_stamp is not None:
                self._memory[keyhash] = (value, disk_stamp)
                self._memory.move_to_end(keyhash)
                if len(self._memory) > 32:
                    self._memory.popitem(last=False)
            return value
        if keyhash in self._memory:
            check()
            value, previous = self._memory[keyhash]
            if path is None or (previous is not None and stamp() == previous):
                self._memory.move_to_end(keyhash)
                self.report[self.kind+'_memory_hits']=self.report.get(self.kind+'_memory_hits',0)+1
                record_cache('regional_evidence', 'hit')
                return value
            self._memory.pop(keyhash, None)
        missing = object()
        def load():
            if path is not None:
                try:
                    if not linked(path) and path.stat().st_size <= MAX_REGION_BYTES:
                        # Touch before reading so the retained fingerprint is
                        # the one actually validated, not an unverified replacement.
                        try: os.utime(path,None)
                        except OSError: pass
                        before=stamp()
                        data=json.loads(path.read_text(encoding='utf-8'))
                        if before is not None and stamp()==before and data.get('schema')==1 and data.get('key')==keyhash and data.get('checksum')==_checksum({k:v for k,v in data.items() if k!='checksum'}) and self.valid_for_key(key, data['value']):
                            check(); self.report[self.kind+'_cache_hits']=self.report.get(self.kind+'_cache_hits',0)+1
                            record_cache('regional_evidence', 'hit')
                            return remember(data['value'], before)
                except InterruptedError: raise
                except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError,OverflowError): pass
            return missing
        def infer(publish):
            check()
            start=perf_counter()
            self.report[self.kind+'_calls']=self.report.get(self.kind+'_calls',0)+1
            from .inference_director import BudgetExhausted
            try: value=compute()
            except BudgetExhausted:
                self.report[self.kind+'_calls']-=1
                raise
            finally: self.report[self.kind+'_inference_seconds']=self.report.get(self.kind+'_inference_seconds',0.)+perf_counter()-start
            check()
            record_cache('regional_evidence', 'miss')
            disk_stamp = None
            if publish and self.valid_for_key(key, value):
                try:
                    from .autonomous import atomic_json
                    data=dict(schema=1,key=keyhash,value=value); data['checksum']=_checksum(data)
                    if not linked(path) and len(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")) <= MAX_REGION_BYTES:
                        atomic_json(path,data)
                        disk_stamp = stamp()
                        record_cache('regional_evidence', 'store')
                except (OSError,ValueError,TypeError): pass
            return remember(value, disk_stamp)
        cached=load()
        if cached is not missing: return cached
        if path is None: return infer(False)
        # Preserve model-before-file lock ordering. Cache hits need no lease.
        from .resource_runtime import model_scope
        from .evidence_lock import evidence_lock
        with model_scope(cancel=cancel, task='regional evidence'):
            cached=load()
            if cached is not missing: return cached
            with evidence_lock(self.folder, keyhash, cancel) as locked:
                if not locked: return infer(False)
                cached=load()
                if cached is not missing: return cached
                return infer(True)


class LazyEngine:
    """Instantiate only on cache miss; scope lifetime to one verification stage."""
    def __init__(self, factory):
        self.factory=factory
        self.instance=None
    def get(self):
        if self.instance is None: self.instance=self.factory()
        return self.instance
    def __call__(self,*args,**kwargs): return self.get()(*args,**kwargs)
    def create_stream(self): return self.get().create_stream()
    def decode_stream(self,stream): return self.get().decode_stream(stream)
