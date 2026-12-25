"""Independent M/N source-tree comparison, no real inference or accuracy claims."""
import argparse, json, os, sys, subprocess, tempfile, zipfile, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PROBE=r'''
import json,sys,time
from pathlib import Path
from dataclasses import asdict
from vnvoice.character_director import parse_story
from vnvoice.story_scene_ai import scene_windows
from vnvoice.story_unified import CharacterIndex
s=Path(sys.argv[1]).read_text(encoding='utf-8-sig');t=time.perf_counter();rows=parse_story(s);elapsed=time.perf_counter()-t
assert ''.join(r.text for r in rows)==s and all(s[r.start:r.end]==r.text for r in rows)
g=None;edges=[];graph_seconds=None
try:
 from vnvoice.story_identity_graph import IdentityGraph
 t=time.perf_counter();g=IdentityGraph(rows,CharacterIndex(rows,{},include_anchors=False));graph_seconds=round(time.perf_counter()-t,3)
 edges=[dict(**asdict(e),quote=s[e.start:e.end]) for e in g.edges]
except ImportError:pass
planning={};hints=[];events=[]
for context,chars,cap in [(8192,5200,12),(4096,2000,4)]:
 t=time.perf_counter();windows=list(scene_windows(rows,max_chars=chars,max_targets=cap));links=[];event_links=[];hint_groups=0;event_groups=0
 for a,b,targets in windows:
  if g is None:continue
  h=g.hints(a,b,limit=1 if context==4096 else 3);e=g.event_hints(targets,limit=1 if context==4096 else 2)
  hint_groups+=bool(h);event_groups+=bool(e);links.extend(h);event_links.extend(e)
 planning[str(context)]=dict(planned_groups=len(windows),planned_targets=sum(len(ts) for _,_,ts in windows),identity_hint_groups=hint_groups,identity_event_groups=event_groups,hint_json_chars=sum(len(json.dumps(v,ensure_ascii=False)) for v in links+event_links),planning_and_retrieval_seconds=round(time.perf_counter()-t,3))
 if context==8192:hints=links;events=event_links
print(json.dumps(dict(segments=len(rows),speech_and_thought=sum(r.subtype in ('dialogue','thought') for r in rows),unknown=sum(r.speaker=='Chưa xác định' for r in rows),parse_seconds_single_run=round(elapsed,3),graph_build_seconds=graph_seconds,planning=planning,identity_edges=edges,short_name_hints=hints,event_hints=events,labels=[dict(start=r.start,end=r.end,speaker=r.speaker,method=r.method,review=r.review) for r in rows]),ensure_ascii=False))
'''
def probe(root,source):
    env={**os.environ,'PYTHONPATH':str(root/'src'),'PYTHONUTF8':'1'}
    return json.loads(subprocess.check_output([sys.executable,'-c',PROBE,str(source)],cwd=root,env=env,text=True,encoding='utf-8'))
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('baseline',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();source=a.source.resolve()
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        with zipfile.ZipFile(a.baseline) as z:
            for name in z.namelist():
                dest=(root/name).resolve()
                if not dest.is_relative_to(root.resolve()):raise ValueError('Unsafe baseline path')
                if '/src/' in name and not name.endswith('/'):z.extract(name,root)
        old=probe(root/'VNVoice',source)
    new=probe(ROOT,source);s=source.read_text(encoding='utf-8-sig')
    old_rows=old.pop('labels');new_rows=new.pop('labels');assert len(old_rows)==len(new_rows)
    changes=[]
    for x,y in zip(old_rows,new_rows):
        assert (x['start'],x['end'])==(y['start'],y['end'])
        if x['speaker']!=y['speaker']:changes.append(dict(before=x,after=y,text=s[x['start']:x['end']]))
    result=dict(source_sha256=hashlib.sha256(s.encode()).hexdigest(),characters=len(s),source_preserved=True,model_inference=False,accuracy_measured=False,M=old,N=new,speaker_changes=changes)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(dict(M={k:v for k,v in old.items() if k not in ('identity_edges','short_name_hints','event_hints')},N={k:v for k,v in new.items() if k not in ('identity_edges','short_name_hints','event_hints')},changes=len(changes),edges=new['identity_edges'],event_hints=new['event_hints']),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
