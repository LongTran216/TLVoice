"""Conservative PCM acceptance at native cue geometry.

Check only exact digital zero on original PCM; never infer that quiet/nonzero
audio is speech. Reuse task-local exact PCM evidence. No timecode mutation.
"""
from .speech_first import check

def signal_cues(stream,cues,cancel=None,report=None):
    from .deep_gap_recovery import has_pcm_signal
    from .recognition_loop_guard import loop_risk, adjacent_loop_indices
    good=[]
    check(cancel)
    cues=list(cues)
    # Geometry must be valid before sorting and comparing adjacent proposals.
    valid=[(i,c) for i,c in enumerate(cues) if type(c.start_ms) is int and type(c.end_ms) is int
           and 0<=c.start_ms<c.end_ms and c.end_ms*16<=stream.getnframes()] if cues and stream is not None else []
    cross={valid[i][0] for i in adjacent_loop_indices([c for _,c in valid])}
    for idx,cue in enumerate(cues):
        check(cancel)
        a,b=cue.start_ms,cue.end_ms
        if type(a) is not int or type(b) is not int or not 0<=a<b or b*16>stream.getnframes():
            if report is not None:report['invalid_candidate_geometry']=report.get('invalid_candidate_geometry',0)+1
            continue
        if idx in cross or loop_risk(cue.text):
            if report is not None:
                report['loop_candidates_deferred']=report.get('loop_candidates_deferred',0)+1
                windows=report.setdefault('loop_candidate_windows',[])
                if (a,b) not in windows:
                    if len(windows)<256:windows.append((a,b))
                    else:report['loop_candidate_windows_truncated']=True
            continue
        if has_pcm_signal(stream,a*16,b*16,cancel):
            good.append(cue)
        elif report is not None:
            report['pcm_zero_candidates_rejected']=report.get('pcm_zero_candidates_rejected',0)+1
            # Bounded positions for listen/review; never create text evidence.
            ranges=report.setdefault('pcm_zero_candidate_windows',[])
            pair=(a,b)
            if pair not in ranges:
                if len(ranges)<256:ranges.append(pair)
                else:report['pcm_zero_candidate_windows_truncated']=True
    return good
