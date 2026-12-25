"""A/B isolated subprocesses, deterministic providers; quality/runtime benchmark is NOT implied."""
import argparse, json, os, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def probe(root):
    sys.path.insert(0,str(root/'src'))
    # Fixture code is local and does not import pytest.
    from vnvoice.character_director import Segment
    from vnvoice.story_narrative_v2 import review
    from vnvoice import __version__
    from urllib.error import URLError
    def rows(*parts):
        pos=0;out=[]
        for t in parts:
            q=t.startswith('“');k='dialogue' if q else 'narration'
            out.append(Segment(pos,pos+len(t),t,k,'Chưa xác định' if q else 'Người kể chuyện','unknown' if q else 'rule','pending' if q else 'confirmed',k));pos+=len(t)
        return out
    def run(r,request,**kw):
        msgs=[];t=time.perf_counter()
        out,s=review(''.join(x.text for x in r),r,endpoint='x',model='x',probe=False,request=request,progress=lambda *x:msgs.append(x),**kw)
        return dict(seconds=time.perf_counter()-t,eligible=s['eligible'],skipped=s.get('skipped_targets',0),
                    remaining=s.get('remaining_targets'),completed=s.get('completed_targets'),outcome=s.get('outcome'),
                    calls=s['calls'],cached=s.get('cached_calls',0),agreements=s.get('verified_agreements',0),
                    deferred=s.get('service_deferred_targets',0),message=msgs[-1][-1] if msgs else None,
                    preserved=''.join(x.text for x in out)==''.join(x.text for x in r))
    def provider(e,m,p,verify=False):
        return {'results':[dict(id=i,speaker='La Thiên',evidence=[dict(id=i-1,quote='La Thiên nói:')]) for i in p['targets']]}
    r=rows('La Thiên nói: ','“Đi.”','\nChương 2\nLa Thiên nói: ','“Được.”')
    result={'version':__version__,
            'long':run(rows('La Thiên nói: ','“'+'Dài. '*1200+'”'),provider),
            'scope':run(r,provider,selected_target_ids=[1]),
            'clean':run(r,provider,batch_size=1)}
    with tempfile.TemporaryDirectory() as t:
        def failure(e,m,p,verify=False):
            if verify:raise URLError('offline')
            return provider(e,m,p,verify)
        opts=dict(checkpoint=Path(t)/'c.db',cache_identity='bench',batch_size=1,budget=10,skip_empty_verification=False)
        result['deep_transport']=run(r,failure,**opts)
        result['resume']=run(r,provider,**opts)
    return result

def compare(baseline,candidate):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],env=env,cwd=root,timeout=90))
    b=child(baseline);c=child(candidate)
    gates=dict(long_accounting=c['long']['remaining']==1 and c['long']['outcome']=='incomplete',
               selected_accounting=c['scope']['eligible']==1 and c['scope']['skipped']==0,
               deep_recovery=c['deep_transport']['deferred']==2 and c['deep_transport']['outcome']=='paused',
               clean_parity=b['clean']['agreements']==c['clean']['agreements'] and b['clean']['calls']==c['clean']['calls'],
               resume_parity=b['resume']['agreements']==c['resume']['agreements']==2 and c['resume']['cached']==1,
               preservation=all(x['preserved'] for x in c.values() if isinstance(x,dict)))
    return dict(schema=1,scope='Synthetic structural replay; seconds are diagnostic only, not speed or quality evidence.',baseline=b,candidate=c,gates=gates,passed=all(gates.values()))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve()),ensure_ascii=True))
    else:
        if not a.baseline or not a.output:p.error('--baseline and --output required')
        r=compare(a.baseline.resolve(),ROOT);a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(r['gates'],ensure_ascii=False));sys.exit(0 if r['passed'] else 1)
