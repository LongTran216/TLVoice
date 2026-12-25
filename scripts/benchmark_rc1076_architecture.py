"""Isolated RC1075/1076 contract parity and cross-version checkpoint replay."""
from pathlib import Path
import argparse, json, os, subprocess, sys, tempfile, time, dataclasses, hashlib
from audit_rc1075_architecture import inventory
ROOT=Path(__file__).resolve().parents[1]

def probe(root, checkpoint_root, cached_only):
    sys.path.insert(0,str(root/'src'))
    from vnvoice import __version__
    from vnvoice.character_director import Segment
    from vnvoice.story_scene_ai import scene_review
    from vnvoice.story_narrative_v2 import review,instruction
    from vnvoice.story_ai_checkpoint import POLICY
    from urllib.error import URLError
    from threading import Event
    def make():
        parts=['La Thiên nói: ','“Đi.”','\nChương 2\nLa Lâm nói: ','“Được.”']
        pos=0;rows=[]
        for t in parts:
            q=t.startswith('“')
            rows.append(Segment(pos,pos+len(t),t,'dialogue' if q else 'narration','Chưa xác định' if q else 'Người kể chuyện','unknown' if q else 'rule','pending' if q else 'confirmed','dialogue' if q else 'narration'));pos+=len(t)
        return rows
    def run(engine,mode,path=None):
        r=make();calls=[];cancel=Event()
        def provider(e,m,p,verify=False):
            calls.append(dict(prompt=p,verify=verify))
            if cached_only:raise AssertionError('Cross-version cache miss')
            if mode=='transport' and verify:raise URLError('temporarily offline')
            if mode=='malformed':return {'error':'bad response'}
            response={'results':[dict(id=i,speaker='La Thiên' if i==1 else 'La Lâm',evidence=[dict(id=i-1,quote='La Thiên nói:' if i==1 else 'La Lâm nói:')]) for i in p['targets']]}
            if mode=='cancel':cancel.set()
            return response
        opts=dict(endpoint='x',model='x',probe=False,request=provider,budget=0 if cached_only or mode=='budget' else 10,batch_size=1,cancel=cancel)
        if path:opts.update(checkpoint=path,cache_identity='rc1076-cross-version')
        t=time.perf_counter()
        out,s=engine(''.join(x.text for x in r),r,**opts)
        return dict(rows=[dataclasses.asdict(x) for x in out],stats=s,calls=calls,seconds=time.perf_counter()-t)
    result={'version':__version__,'policy':POLICY,'prompt_sha256':hashlib.sha256(''.join(instruction(v,excerpt=e) for v in (False,True) for e in (False,True)).encode()).hexdigest(),'engines':{}}
    for name,engine in [('narrative',review),('legacy',scene_review)]:
        if cached_only:result['engines'][name]={'warm':run(engine,'clean',checkpoint_root/(name+'.db'))}
        else:result['engines'][name]={m:run(engine,m,checkpoint_root/(name+'.db') if m=='clean' else None) for m in ('clean','transport','malformed','budget','cancel')}
    return result

def compare(baseline,candidate):
    def child(root,cache,read=False):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        cmd=[sys.executable,str(Path(__file__).resolve()),'--probe',str(root),'--cache',str(cache)]
        if read:cmd+=['--cached-only']
        return json.loads(subprocess.check_output(cmd,cwd=root,env=env,timeout=90))
    with tempfile.TemporaryDirectory() as t:
        path=Path(t);(path/'old').mkdir();(path/'new').mkdir()
        b=child(baseline,path/'old');c=child(candidate,path/'new')
        w=child(candidate,path/'old',True)
    old=inventory(baseline);new=inventory(candidate)
    def metrics(x):
        return {k:x[k] for k in ('modules','edge_count','main_static_reachable_count')}|dict(cycle_groups=len(x['cyclic_groups']),mainwindow_methods=len(x['mainwindow_methods']),main_direct_imports=len(x['edges']['main']))
    gates=dict(prompt_policy_unchanged=b['policy']==c['policy'] and b['prompt_sha256']==c['prompt_sha256'],
               mainwindow_methods_reduced=len(new['mainwindow_methods'])<len(old['mainwindow_methods']),
               cycle_groups_reduced=len(new['cyclic_groups'])<len(old['cyclic_groups']))
    for name in b['engines']:
        for case in b['engines'][name]:
            a,z=b['engines'][name][case],c['engines'][name][case]
            gates[name+'_'+case+'_parity']=all(a[k]==z[k] for k in ('rows','stats','calls'))
        cold=b['engines'][name]['clean'];warm=w['engines'][name]['warm']
        gates[name+'_cross_version_cache']=warm['rows']==cold['rows'] and warm['stats']['calls']==0 and warm['stats']['cached_calls']==cold['stats']['calls'] and warm['stats']['outcome']==cold['stats']['outcome']
    return dict(schema=1,scope='Static import graph, deterministic mocked providers; no real AI quality or GUI certification.',baseline_version=b['version'],candidate_version=c['version'],baseline_architecture=metrics(old),candidate_architecture=metrics(new),gates=gates,passed=all(gates.values()),baseline=b,candidate=c,cross_version=w)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--cached-only',action='store_true');p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve(),a.cache,a.cached_only),ensure_ascii=True))
    else:
        if not a.baseline or not a.output:p.error('--baseline and --output required')
        r=compare(a.baseline.resolve(),ROOT);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(r['gates'],ensure_ascii=False));sys.exit(0 if r['passed'] else 1)
