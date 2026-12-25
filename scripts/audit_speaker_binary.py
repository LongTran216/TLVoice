"""Audit actual Nam/Nữ decisions, not just raw ECAPA output. No downloads."""
import argparse
from collections import Counter
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from vnvoice.speaker_identity import binary_decision, binary_context_decisions, supported_timing
from vnvoice.voice_classifier import LABELS, UNKNOWN
from math import isfinite


def old_decision(region, a, result, ev):
    label, score = result
    if ev is not None:
        ev = replace(ev, flags=tuple(f for f in ev.flags if f != 'strong_window_consensus'))
        if set(ev.flags) <= {'leading_gap','trailing_gap'}:
            ev = replace(ev, flags=())
    if (not a.overlap and not a.alternatives and label in LABELS
            and isfinite(score) and .85 <= score <= 1 and supported_timing(region, ev, 800)):
        return label
    return UNKNOWN


def audit(regions, assessments, results, timing):
    if not len(regions) == len(assessments) == len(results) == len(timing):
        raise ValueError('Số dòng bằng chứng không khớp')
    prior_timing = [replace(e, silent_rival_clear=False) if e is not None else None for e in timing]
    prior248, _ = binary_context_decisions(regions, assessments, results, prior_timing)
    decisions, _ = binary_context_decisions(regions, assessments, results, prior_timing, identity_verdicts=getattr(results, "identity_verdicts", None))
    prior250 = decisions
    prior253, _ = binary_context_decisions(regions, assessments, results, prior_timing, identity_verdicts=getattr(results, "identity_verdicts", None), turn_votes=getattr(results, "turn_votes", None))
    decisions, _ = binary_context_decisions(regions, assessments, results, timing, identity_verdicts=getattr(results, "identity_verdicts", None), turn_votes=getattr(results, "turn_votes", None))
    rows = []
    for i,(region,a,raw,ev) in enumerate(zip(regions,assessments,results,timing)):
        old = old_decision(region,a,raw,ev)
        (new,score),reason = decisions[i]
        prior247 = binary_decision(region,a,raw,prior_timing[i])[0][0]
        rows.append(dict(row=i+1,start_ms=region[0],end_ms=region[1],raw_label=raw[0],raw_score=raw[1],
                         previous=old,rc247=prior247,rc248=prior248[i][0][0],rc250=prior250[i][0][0],rc253=prior253[i][0][0],current=new,score=score,reason=reason,
                         diarization=asdict(a),vad=asdict(ev) if ev is not None else None))
    n=len(rows)
    return dict(total=n,previous_assigned=sum(r['previous']!=UNKNOWN for r in rows),
                rc247_assigned=sum(r['rc247']!=UNKNOWN for r in rows),
                rc250_assigned=sum(r['rc250']!=UNKNOWN for r in rows),
                rc253_assigned=sum(r['rc253']!=UNKNOWN for r in rows),
                current_assigned=sum(r['current']!=UNKNOWN for r in rows),
                reasons=dict(Counter(r['reason'] for r in rows)),rows=rows)


def score_reference(report, reference):
    """Exact interval join; never guess a reference label from nearby timecodes."""
    import csv
    rows = {}
    with Path(reference).open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            key = (int(row['start_ms']), int(row['end_ms']))
            value = row['label'].strip().lower()
            if key in rows or value not in ('male', 'female') or key[0] < 0 or key[1] <= key[0]:
                raise ValueError('Dòng tham chiếu không hợp lệ hoặc trùng')
            rows[key] = LABELS[0 if value == 'male' else 1]
    if not rows:
        raise ValueError('Không có nhãn tham chiếu')
    from collections import Counter
    counts = Counter((r['start_ms'],r['end_ms']) for r in report['rows'])
    if any(counts[key] != 1 for key in rows):
        raise ValueError('Timecode tham chiếu phải khớp duy nhất một câu phụ đề')
    selected = [r for r in report['rows'] if (r['start_ms'],r['end_ms']) in rows]
    expected = [rows[(r['start_ms'],r['end_ms'])] for r in selected]
    # Compare the same manually labelled subset for all three policies.
    from benchmark_voice_classifier import metrics
    return {k:metrics(expected,[r[k] for r in selected]) for k in ('previous','rc247','rc248','rc250','rc253','current')}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--media',required=True); p.add_argument('--subtitles',required=True)
    p.add_argument('--variant',choices=['v1','v2'],default='v2'); p.add_argument('--speakers',type=int,default=0)
    p.add_argument('--reference',help='CSV start_ms,end_ms,label (male/female), optional labelled subset');
    p.add_argument('--output',required=True); p.add_argument('--ffmpeg',default='ffmpeg')
    args=p.parse_args()
    from vnvoice.video_tools import read_subtitles
    from vnvoice.speaker_diarization import diarize_video
    from vnvoice.speaker_quality import assess_cues
    from vnvoice.voice_classifier import analyze_cues, model_path, valid_model
    if not valid_model(model_path(args.variant),args.variant):
        p.error('Model đã chọn chưa cài hoặc sai SHA-256')
    if args.speakers < 0: p.error('Số người nói phải >= 0')
    cues=read_subtitles(args.subtitles)
    regions=[(c.start_ms,c.end_ms) for c in cues]
    if not regions: p.error('Không có phụ đề')
    start=time.perf_counter()
    def progress(done,total,text): print(f'{done}/{total} {text}',flush=True)
    from vnvoice.stage_metrics import StageMetrics
    metrics = StageMetrics()
    turns=metrics.call("diarization", diarize_video,args.media,num_speakers=args.speakers,cues=regions,progress=progress)
    assessments=metrics.call("cue_assessment", assess_cues,cues,turns,conservative=True)
    results=metrics.call("binary_analysis", analyze_cues,args.media,regions,args.ffmpeg,variant=args.variant,progress=progress,identity_assessments=assessments,speaker_turns=turns)
    report=metrics.call("policy_comparison", audit,regions,assessments,results,results.timing)
    report["performance"] = metrics.snapshot()
    report["binary_performance"] = results.performance
    report.update(model=args.variant,requested_speakers=args.speakers,elapsed_seconds=time.perf_counter()-start,
                  methodology='Same raw votes and timing, previous/current policy; coverage is NOT accuracy. No reference labels.')
    if args.reference:
        report['reference_metrics'] = score_reference(report,args.reference)
        report['methodology'] += ' Reference metrics are computed only on the exact labelled subset.'
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f: json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(out)

if __name__=='__main__': main()
