"""Recover independently detected speech only with local acoustic CTC evidence."""
import math
import wave
from .video_tools import Cue


def recover_aligned(cues, wav, report, aligner, *, cancel=None, checkpoint=None, progress=None, allowed=None, speech_spans=None):
    import numpy as np
    allowed_ids = None if allowed is None else {id(r) for r in allowed}
    from .recognition_performance import EvidenceCache, ctc_window_key
    cache=EvidenceCache(checkpoint,"ctc",report)
    out=list(cues)
    remaining=[]
    convergence=isinstance(report.get("acoustic_view_routing"),dict)
    partial=0
    from .recovery_convergence import remaining_records, intervals, covered_window, sample_bounds
    from .interval_geometry import OccupiedIndex
    occupied=OccupiedIndex(intervals(out,cues=True)) if convergence else None
    recovered=[]
    with wave.open(str(wav),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(16000,1,2):
            raise ValueError('PCM không hợp lệ')
        entries = report['unresolved']
        for i, entry in enumerate(entries):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phục hồi CTC')
            if progress: progress(i, len(entries), f'CTC phục hồi · vùng {i+1}/{len(entries)} · {entry.get("start",0):.2f}–{entry.get("end",0):.2f}s')
            if allowed_ids is not None and id(entry) not in allowed_ids:
                remaining.append(entry); continue
            if entry.get('reason')!='independent_only_no_verified_timecode' or not entry.get('independent_checked'):
                remaining.append(entry); continue
            text=str(entry.get('independent','')).strip()
            lo,hi=entry['start'],entry['end']
            if not text or not math.isfinite(lo) or not math.isfinite(hi) or not 0<=lo<hi<=f.getnframes()/16000 or hi-lo>12.001:
                remaining.append(entry); continue
            if convergence and covered_window(occupied,lo,hi):
                remaining.append(dict(entry,reason='ctc_occupied_review'))
                report['ctc_covered_skipped']=report.get('ctc_covered_skipped',0)+1
                continue
            a,b=round(lo*16000),round(hi*16000)
            def read_target():
                f.setpos(a)
                data=f.readframes(b-a)
                if len(data)!=2*(b-a): raise ValueError('PCM bị cắt cụt')
                return data
            target=read_target() if convergence else None
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phục hồi CTC')
            if target is not None and target.count(b"\x00")==len(target):
                remaining.append(dict(entry,reason='ctc_pcm_zero'))
                report['ctc_pcm_zero_rejected']=report.get('ctc_pcm_zero_rejected',0)+1
                report['ctc_zero_target_avoided']=report.get('ctc_zero_target_avoided',0)+1
                continue
            def compute():
                data=target if target is not None else read_target()
                pcm=np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
                return aligner(pcm,text)
            from .inference_director import BudgetExhausted
            try: bounds=cache.run(ctc_window_key(a,b,text),compute,cancel)
            except BudgetExhausted:
                remaining.append(dict(entry,reason="inference_budget")); continue
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phục hồi CTC')
            if bounds is not None and cache.valid_for_key(ctc_window_key(a,b,text),bounds):
                start,end=(round(a/16+x) for x in bounds)
                if math.ceil(lo*1000-1e-6)<=start<end<=math.floor(hi*1000+1e-6) and end-start>=80 and not any(start<c.end_ms and c.start_ms<end for c in out):
                    cue=Cue(start,end,text)
                    if convergence:
                        # Check final aligned interval even on a CTC cache hit.
                        left,right=start*16,end*16
                        f.setpos(left);data=f.readframes(right-left)
                        if len(data)!=2*(right-left):raise ValueError('PCM bị cắt cụt')
                        if cancel is not None and cancel.is_set():raise InterruptedError('Đã hủy phục hồi CTC')
                        if data.count(b'\x00')==len(data):
                            remaining.append(dict(entry,reason='ctc_pcm_zero'))
                            report['ctc_pcm_zero_rejected']=report.get('ctc_pcm_zero_rejected',0)+1
                            continue
                        occupied.add(left,right)
                        tails=remaining_records(lo,hi,[cue],reason='ctc_partial_coverage',spans=speech_spans,cues=True,occupied_samples=occupied.visible(*sample_bounds(lo,hi)))
                        remaining.extend(tails);partial+=len(tails)
                    out.append(cue); recovered.append({'start_ms':start,'end_ms':end,'text':text,'method':'independent_ctc'}); continue
            remaining.append(dict(entry,reason='independent_ctc_unconfirmed'))
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phục hồi CTC')
    if progress and entries: progress(len(entries),len(entries),'CTC phục hồi · hoàn tất kiểm tra')
    report['unresolved']=remaining
    if convergence:report['ctc_partial_regions']=partial
    report['ctc_recovered']=len(recovered)
    report['ctc_recovered_items']=recovered
    report['recovered']+=len(recovered)
    return sorted(out,key=lambda c:c.start_ms)
