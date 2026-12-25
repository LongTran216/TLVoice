"""Compare independent K/L source trees; labels are not measured accuracy."""
import argparse, collections, hashlib, json, os, subprocess, sys, tempfile, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PROBE=r'''
import json,sys,time
from pathlib import Path
from vnvoice.character_director import parse_story
from vnvoice.story_scene_ai import eligible,scene_windows
source=Path(sys.argv[1]).read_text(encoding='utf-8-sig');t=time.perf_counter();rows=parse_story(source);elapsed=time.perf_counter()-t
assert ''.join(x.text for x in rows)==source and all(source[x.start:x.end]==x.text for x in rows)
print(json.dumps(dict(seconds=elapsed,eligible=sum(eligible(x) for x in rows),groups=len(list(scene_windows(rows))),rows=[dict(start=x.start,end=x.end,text=x.text,speaker=x.speaker,kind=x.kind,subtype=x.subtype,method=x.method,review=x.review) for x in rows]),ensure_ascii=False))
'''
def probe(root,source):
    env={**os.environ,'PYTHONPATH':str(root/'src'),'PYTHONUTF8':'1'}
    return json.loads(subprocess.check_output([sys.executable,'-c',PROBE,str(source)],cwd=root,env=env,text=True,encoding='utf-8'))
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('baseline',type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--reference',type=Path);a=p.parse_args();source=a.source.resolve()
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        with zipfile.ZipFile(a.baseline) as z:
            # Only Python sources are required; validate archive paths first.
            for name in z.namelist():
                dest=(root/name).resolve()
                if not dest.is_relative_to(root.resolve()):raise ValueError('Unsafe baseline path')
                if '/src/' in name and not name.endswith('/'):z.extract(name,root)
        old=probe(root/'VNVoice',source)
    new=probe(ROOT,source);s=source.read_text(encoding='utf-8-sig');U='Chưa xác định';changes=[]
    assert len(old['rows'])==len(new['rows'])
    for x,y in zip(old['rows'],new['rows']):
        assert (x['start'],x['end'],x['text'])==(y['start'],y['end'],y['text'])
        if x['speaker']!=y['speaker']:
            changes.append(dict(start=x['start'],end=x['end'],text=x['text'],before=x['speaker'],after=y['speaker'],before_method=x['method'],after_method=y['method'],context_before=s[max(0,x['start']-350):x['start']],context_after=s[x['end']:x['end']+350]))
    def summarize(d):
        r=d['rows']; return dict(segments=len(r),dialogue_and_thought=sum(x['subtype'] in ('dialogue','thought') for x in r),unknown=sum(x['speaker']==U for x in r),author_run=sum(x['method']=='context-author-run' for x in r),eligible=d['eligible'],groups=d['groups'],parse_seconds_single_run=round(d['seconds'],3))
    result=dict(source_sha256=hashlib.sha256(s.encode()).hexdigest(),characters=len(s),source_preserved=True,model_inference=False,accuracy_measured=False,K=summarize(old),L=summarize(new),changes_summary=dict(withdrawn=sum(x['before']!=U and x['after']==U for x in changes),new_proposals=sum(x['before']==U and x['after']!=U for x in changes),different_named=sum(x['before']!=U and x['after']!=U for x in changes)),changes=changes)
    if a.reference:
        ref=json.loads(a.reference.read_text(encoding='utf-8-sig'));result['assistant_reference_unverified']={}
        for key,d in [('K',old),('L',new)]:
            by_span={(x['start'],x['end'],x['text']):x['speaker'] for x in d['rows']};hits=collections.Counter('match' if (n:=by_span.get((x['start'],x['end'],x['text'])))==x['speaker'] else 'unknown' if n==U else 'different' if n else 'missing' for x in ref)
            result['assistant_reference_unverified'][key]=dict(hits)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='changes'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
