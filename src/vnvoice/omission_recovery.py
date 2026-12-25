"""Conservative insertion-only recovery on final cues with acoustic evidence."""
import math
import wave
from collections import Counter
from dataclasses import replace
from .recognition_agreement import text_key
from .completeness_asr import missing_parts, INSERTION_POLICY
from .recognition_performance import EvidenceCache, ctc_window_key


def recover_omissions(cues, wav, report, aligner, *, cancel=None, checkpoint=None, progress=None, allowed=None):
    import numpy as np
    allowed_ids = None if allowed is None else {id(r) for r in allowed}
    out = list(cues)
    proposals = list(report.get('possible_omissions', []))
    from .interval_index import IntervalIndex
    cue_index = IntervalIndex(out, lambda c: (c.start_ms, c.end_ms))
    normalized = [text_key(c.text) for c in out]
    invalid_intervals = [i for i, c in enumerate(out) if c.start_ms >= c.end_ms]
    plans = []
    accepted = []
    remaining = []
    cache = EvidenceCache(checkpoint, 'ctc', report)
    def check():
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy kiểm chứng nội dung')
    with wave.open(str(wav), 'rb') as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (16000, 1, 2):
            raise ValueError('PCM không hợp lệ')
        for index, p in enumerate(proposals):
            check()
            if progress: progress(index, 2*len(proposals), f'CTC nội dung · kiểm tra {index+1}/{len(proposals)}')
            try:
                lo, hi = p['start'], p['end']
                text = p['candidate'].strip()
                original = p['original']
                if not (math.isfinite(lo) and math.isfinite(hi) and 0 <= lo < hi <= f.getnframes()/16000 and .18 <= hi-lo <= 12.001):
                    raise ValueError('invalid interval')
                if p.get('reason')=='single_view_native_unconfirmed' and missing_parts(original,text):
                    remaining.append(dict(p,recovery_status='native_anchor_unconfirmed'));continue
                if p.get('reason') != 'contextual_insertion_agreement' or not missing_parts(original,text):
                    raise ValueError('not insertion')
                # New pipeline proposals require an independent native timing
                # anchor before forced alignment can authorize an insertion.
                # Legacy report consumers retain the historical behavior.
                if report.get('native_insertion_policy') and (p.get('native_anchor_status')!='native_anchor_agreement' or not p.get('native_anchors')):
                    remaining.append(dict(p,recovery_status='native_anchor_unconfirmed')); continue
                a,b = round(lo*1000),round(hi*1000)
                original_key = text_key(original)
                hits = [i for i in sorted(cue_index.hits(a,b) + invalid_intervals)
                        if normalized[i] == original_key and abs(out[i].start_ms-a)<=350 and abs(out[i].end_ms-b)<=350 and out[i].start_ms<b and a<out[i].end_ms]
                if len(hits)!=1:
                    raise ValueError('ambiguous cue')
                plans.append((p,hits[0],text,a,b))
            except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
                remaining.append(dict(p, recovery_status='invalid_or_ambiguous'))
        counts = Counter(i for _,i,*_ in plans)
        for index,(p,i,text,a,b) in enumerate(plans):
            check()
            if progress: progress(len(proposals)+index,2*len(proposals),f'CTC nội dung · vùng {index+1}/{len(plans)} · {a/1000:.2f}–{b/1000:.2f}s')
            if allowed_ids is not None and id(p) not in allowed_ids:
                remaining.append(dict(p, recovery_status="budget_deferred")); continue
            c = out[i]
            # Preserve final timing, speaker and style. Reject competing proposals.
            if counts[i]!=1 or c.karaoke or any(j!=i and c.start_ms<out[j].end_ms and out[j].start_ms<c.end_ms for j in cue_index.hits(c.start_ms,c.end_ms) + invalid_intervals):
                remaining.append(dict(p,recovery_status='conflicting_or_protected')); continue
            lo,hi=max(a,c.start_ms),min(b,c.end_ms)
            if report.get('native_insertion_policy'):
                anchors=p.get('native_anchors',[])
                try:
                    valid=all(math.isfinite(w['start']) and math.isfinite(w['end']) and lo/1000<=w['start']<w['end']<=hi/1000 for w in anchors)
                except (KeyError,TypeError,ValueError):valid=False
                if not valid:
                    remaining.append(dict(p,recovery_status='native_anchor_outside_final_cue'));continue
            if not 180<=hi-lo<=12000 or lo<0 or hi*16>f.getnframes():
                remaining.append(dict(p,recovery_status='invalid_audio_window')); continue
            def compute():
                f.setpos(lo*16)
                data=f.readframes((hi-lo)*16)
                if len(data)!=32*(hi-lo): raise ValueError('PCM bị cắt cụt')
                pcm=np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
                return aligner(pcm,text)
            from .inference_director import BudgetExhausted
            try: bounds=cache.run(ctc_window_key(lo*16,hi*16,text),compute,cancel)
            except BudgetExhausted:
                remaining.append(dict(p,recovery_status='inference_budget')); continue
            check()
            if cache.valid_for_key(ctc_window_key(lo*16,hi*16,text),bounds) and bounds is not None and 0<=bounds[0]<bounds[1]<=hi-lo and bounds[1]-bounds[0]>=80:
                out[i]=replace(c,text=text)
                accepted.append(dict(p,start_ms=c.start_ms,end_ms=c.end_ms,method='contextual_insertion_ctc'))
            else:
                remaining.append(dict(p,recovery_status='ctc_unconfirmed'))
    check()
    if progress and proposals: progress(2*len(proposals),2*len(proposals),'CTC nội dung · hoàn tất kiểm tra')
    check()
    report['omission_policy']=INSERTION_POLICY
    report['possible_omissions']=remaining
    report['omission_recovered_items']=accepted
    report['omission_recovered']=len(accepted)
    return out
