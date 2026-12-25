"""Actual original-story parsing and A/B planning. No Qwen inference; counts
are opportunities within an uncached two-pass call budget, NOT role accuracy."""
import argparse,hashlib,json,os,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def worker(source_path,out,variant):
    from vnvoice.character_director import parse_story
    from vnvoice.story_narrative_v2 import target
    from vnvoice.story_scene_ai import scene_windows,budgeted_narrative_windows,narrative_context
    from vnvoice.story_dynamic_identity import is_provisional
    from vnvoice.story_memory import UNKNOWN
    s=Path(source_path).read_text(encoding='utf-8-sig').replace('\r\n','\n').replace('\r','\n')
    t=time.perf_counter();r=parse_story(s);elapsed=time.perf_counter()-t
    assert ''.join(x.text for x in r)==s and all(s[x.start:x.end]==x.text for x in r)
    ids=[i for i,x in enumerate(r) if target(x)]
    unresolved=lambda i:r[i].speaker==UNKNOWN or is_provisional(r[i].speaker)
    cases=[]
    for context,cap in [(4096,4),(8192,12)]:
        chars=2000 if context==4096 else 5200
        mix=list(scene_windows(r,max_chars=chars,max_targets=cap,target_filter=target))
        for budget in (40,100,200,2000):
            now=time.perf_counter()
            if variant=='baseline':
                plans=budgeted_narrative_windows(r,mix,budget)
                info={'mode':'mixed'}
            else:
                from vnvoice.story_scene_ai import uncertainty_first_plan,local_ownership_scope
                plans,info=uncertainty_first_plan(r,chars,cap,budget,target_filter=target)
            assert sorted(i for _,_,ii in plans for i in ii)==sorted(i for _,_,ii in mix for i in ii)
            chosen=plans[:budget//2]; targets=[i for _,_,ii in chosen for i in ii]
            assert len(set(targets))==len(targets)
            assert [ii[0] for _,_,ii in chosen]==sorted(ii[0] for _,_,ii in chosen)
            scope_count=0
            if variant=='candidate':
                for a,b,ii in chosen:
                    c=narrative_context(r,a,b,ii,chars)
                    assert sum(len(x['text']) for x in c)<=chars
                    scopes=local_ownership_scope(r,c,ii)
                    scope_count+=sum(bool(v) for v in scopes.values())
            cases.append(dict(context=context,budget=budget,groups=len(plans),prioritized_groups=len(chosen),
                              targets=len(targets),unresolved=sum(unresolved(i) for i in targets),
                              named=sum(not unresolved(i) for i in targets),
                              scope_visible=scope_count if variant=='candidate' else None,
                              planning_seconds=time.perf_counter()-now,**info))
    signature=hashlib.sha256(json.dumps([(x.start,x.end,x.text,x.kind,x.speaker,x.method,x.review) for x in r],ensure_ascii=False).encode()).hexdigest()
    Path(out).write_text(json.dumps(dict(source_sha256=hashlib.sha256(s.encode()).hexdigest(),source_characters=len(s),segments=len(r),role_signature=signature,parse_seconds=elapsed,eligible=len(ids),unresolved=sum(unresolved(i) for i in ids),cases=cases),ensure_ascii=False),encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('baseline_zip');p.add_argument('--output',default=str(ROOT/'reports/rc1070_story_planning.json'));a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        with zipfile.ZipFile(a.baseline_zip) as z:
            for e in z.infolist():
                if e.filename.startswith('VNVoice/src/') and not e.is_dir():
                    if not (d/e.filename).resolve().is_relative_to(d.resolve()):raise ValueError('unsafe archive')
                    z.extract(e,d)
        results={}
        for k,root in [('baseline',d/'VNVoice'),('candidate',ROOT)]:
            out=d/(k+'.json')
            subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',str(Path(a.source).resolve()),str(out),k],env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONUTF8='1'),cwd=root,check=True)
            results[k]=json.loads(out.read_text(encoding='utf-8'))
        assert results['baseline']['role_signature']==results['candidate']['role_signature']
        out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(dict(note=__doc__,offline_roles_identical=True,results=results),ensure_ascii=False,indent=2),encoding='utf-8')
        for x,y in zip(results['baseline']['cases'],results['candidate']['cases']):
            print(x['context'],x['budget'],x['unresolved'],y['unresolved'],y['mode'],'scope',y['scope_visible'],'/',y['targets'])
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--worker':worker(*sys.argv[2:])
    else:main()
