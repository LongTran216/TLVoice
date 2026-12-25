"""Compare RC1086 cue triage against the exact previous source.
Uses reference SRT geometry and generated stress cases, never native ASR."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
import os
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]

def worker(source, repeats):
    sys.path.insert(0,str(source/'src'))
    from vnvoice.video_tools import Cue, parse_srt
    from vnvoice.multi_evidence_recognition import acoustic_cue_priorities
    from vnvoice.subtitle_deep_review import plan_evidence_review
    real = parse_srt((ROOT/'tests/media/rc52/reference.srt').read_text(encoding='utf-8-sig'))
    fixture_duration = max(c.end_ms for c in real)+1000
    normal = [Cue(i*4000,i*4000+3000,'这是一个完整的正常句子' if i%31 else '你好') for i in range(1800)]
    normal_duration=7200000
    normal_spans=[(i,i+100) for i in range(0,normal_duration-100,140)]
    stress_duration=120000
    # Dense, overlapping and fragmented evidence: stress, not typical media.
    stress=[Cue(i*35,i*35+20000,'这是一个完整的正常句子' if i%31 else '你好') for i in range(1800)]
    stress_spans=[(i,i+20) for i in range(0,stress_duration-20,25)]
    rows={}
    for label,cues,spans,duration,lang in [
        ('bundled_reference_geometry',real,[(c.start_ms,c.end_ms) for c in real],fixture_duration,'en'),
        ('generated_long_timeline',normal,normal_spans,normal_duration,'zh'),
        ('generated_dense_overlap_stress',stress,stress_spans,stress_duration,'zh')]:
        for name, action in [
            ('acoustic_priorities', lambda:acoustic_cue_priorities(cues,spans,duration,lang)),
            ('review_plan',lambda:plan_evidence_review(cues,spans,duration,(),(),{'mode':'adaptive'},lang))]:
            times=[]; digests=[]
            for _ in range(repeats):
                t=perf_counter(); result=action(); times.append(perf_counter()-t)
                digests.append(hashlib.sha256(json.dumps(result,sort_keys=True,ensure_ascii=False,
                    separators=(',',':')).encode('utf-8')).hexdigest())
            rows[label+'/'+name]=dict(cues=len(cues),spans=len(spans),median_seconds=median(times),
                repeats=repeats,result_sha256=digests[0],stable=len(set(digests))==1)
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path)
    p.add_argument('--worker',type=Path)
    p.add_argument('--output',type=Path)
    p.add_argument('--repeats',type=int,default=5)
    args=p.parse_args()
    if args.repeats<3: p.error('At least 3 repeats')
    if args.worker:
        print(json.dumps(worker(args.worker.resolve(),args.repeats),ensure_ascii=False))
        return 0
    if not args.baseline or not args.output: p.error('--baseline and --output required')
    if args.output.exists(): p.error('Output already exists')
    def run(root):
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--worker',
            str(root),'--repeats',str(args.repeats)],env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1'),text=True,encoding='utf-8',timeout=120))
    a,b=run(args.baseline.resolve()),run(ROOT)
    result={'scope':'Reference SRT geometry plus generated timelines; Python planning only, no model inference.',
            'baseline':a,'candidate':b,'comparison':{},'parity_passed':False}
    for name,old in a.items():
        new=b[name]
        result['comparison'][name]={'identical':old['stable'] and new['stable'] and old['result_sha256']==new['result_sha256'],
            'speedup':old['median_seconds']/max(new['median_seconds'],1e-12)}
    result['parity_passed']=set(a)==set(b) and all(x['identical'] for x in result['comparison'].values())
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(result['comparison'],indent=2))
    return 0 if result['parity_passed'] else 2

if __name__=='__main__':
    raise SystemExit(main())
