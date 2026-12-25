"""Offline before/after recovery evaluation on human-verified SRT, no AI needed."""
import argparse
import json
import math
from bisect import bisect_right
from pathlib import Path
from .subtitle_benchmark import compare
from .cue_alignment import normalized
from .video_tools import read_subtitles


def cue_coverage(reference, prediction):
    """Per reference cue interval coverage, not a semantic match or speech detector."""
    merged=[]
    for a,b in sorted((c.start_ms,c.end_ms) for c in prediction if normalized(c.text)):
        if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else: merged.append((a,b))
    ends=[b for a,b in merged]
    result=[]
    for i,c in enumerate(reference,1):
        if not normalized(c.text): continue
        a,b=c.start_ms,c.end_ms
        j=bisect_right(ends,a); shared=0
        while j<len(merged) and merged[j][0]<b:
            x,y=merged[j]; shared+=max(0,min(b,y)-max(a,x)); j+=1
        result.append(dict(row=i,start_ms=a,end_ms=b,covered_ms=shared,ratio=shared/(b-a)))
    return result


def evaluate_recovery(reference,before,after,*,primary_seconds=None,recovery_seconds=None,duration_seconds=None):
    """Compare identical reference, report coverage and CER together (no accuracy claim)."""
    for rows in (reference,before,after):
        for c in rows:
            if not (math.isfinite(c.start_ms) and math.isfinite(c.end_ms) and 0<=c.start_ms<c.end_ms):
                raise ValueError('Timecode không hợp lệ')
    for value in (primary_seconds,recovery_seconds,duration_seconds):
        if value is not None and (type(value) not in (int,float) or not math.isfinite(value) or value<=0):
            raise ValueError('Thời gian phải là số dương hữu hạn')
    if duration_seconds is not None and any(c.end_ms>duration_seconds*1000 for rows in (reference,before,after) for c in rows):
        raise ValueError('Timecode vượt thời lượng nguồn')
    text_cues=lambda rows:[c for c in rows if normalized(c.text)]
    base=compare(text_cues(reference),text_cues(before)); final=compare(text_cues(reference),text_cues(after))
    old=cue_coverage(reference,before); new=cue_coverage(reference,after)
    changes=[dict(row=x['row'],start_ms=x['start_ms'],end_ms=x['end_ms'],before=x['ratio'],after=y['ratio']) for x,y in zip(old,new) if x['ratio']!=y['ratio']]
    return dict(before=base,after=final,reference_nonempty_cues=len(old),
                uncovered_before=sum(x['covered_ms']==0 for x in old),uncovered_after=sum(x['covered_ms']==0 for x in new),
                newly_covered=sum(x['covered_ms']==0 and y['covered_ms']>0 for x,y in zip(old,new)),
                newly_uncovered=sum(x['covered_ms']>0 and y['covered_ms']==0 for x,y in zip(old,new)),
                uncovered_reference_rows_before=[x['row'] for x in old if x['covered_ms']==0],
                uncovered_reference_rows_after=[x['row'] for x in new if x['covered_ms']==0],
                cue_coverage_changes=changes,cer_delta=final['cer']-base['cer'],
                primary_seconds=primary_seconds,recovery_seconds=recovery_seconds,duration_seconds=duration_seconds,
                recovery_to_primary=recovery_seconds/primary_seconds if recovery_seconds is not None and primary_seconds is not None else None,
                recovery_rtf=recovery_seconds/duration_seconds if recovery_seconds is not None and duration_seconds is not None else None,
                scope='Human reference, same media/language. Temporal coverage is not semantic correctness. CER is global normalized text. Times supplied by operator; not measured by scorer.')


def main(argv=None):
    p=argparse.ArgumentParser(description='Đánh giá phụ đề trước và sau phục hồi với SRT chuẩn')
    for name in ('reference','before','after'): p.add_argument(name,type=Path)
    p.add_argument('--primary-seconds',type=float); p.add_argument('--recovery-seconds',type=float); p.add_argument('--duration-seconds',type=float)
    args=p.parse_args(argv)
    result=evaluate_recovery(*(read_subtitles(getattr(args,n)) for n in ('reference','before','after')),primary_seconds=args.primary_seconds,recovery_seconds=args.recovery_seconds,duration_seconds=args.duration_seconds)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    return 0

if __name__=='__main__': raise SystemExit(main())
