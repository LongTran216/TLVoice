"""Paired E/F benchmark; coverage and source invariants, not accuracy."""
import argparse, hashlib, json, statistics, sys, time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice.story_unified import UNKNOWN, CharacterIndex
from vnvoice.story_discourse_grounding import evidence

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path);p.add_argument('--repeats',type=int,default=3);a=p.parse_args()
    source=a.source.read_text(encoding='utf-8-sig');times={'E':[],'F':[]};rows={}
    for n in range(max(1,a.repeats)):
        for k in (('E','F') if n%2==0 else ('F','E')):
            t=time.perf_counter()
            if k=='E':
                with patch('vnvoice.story_semantic_frames.collect',return_value={}): r=parse_story(source)
            else:r=parse_story(source)
            times[k].append(time.perf_counter()-t)
            assert ''.join(x.text for x in r)==source and all(x.start==(r[i-1].end if i else 0) and x.end-x.start==len(x.text) for i,x in enumerate(r))
            if k in rows:assert rows[k]==r
            rows[k]=r
    assert len(rows['E'])==len(rows['F'])
    _,_,facts=evidence(rows['F'],CharacterIndex(rows['F'],{},include_anchors=False))
    changes=[]
    for i,(x,y) in enumerate(zip(rows['E'],rows['F'])):
        assert (x.start,x.end,x.text,x.kind)==(y.start,y.end,y.text,y.kind)
        if x!=y:
            assert x.review!='confirmed' and y.review=='suggested'
            anchors=[dict(**f.__dict__,source=source[f.start:f.end]) for f in facts.get(i,()) if f.rule.startswith('semantic-frame')]
            assert anchors
            changes.append(dict(row=i,start=y.start,end=y.end,text=y.text,previous=x.speaker,speaker=y.speaker,anchors=anchors))
    out=dict(source_sha256=hashlib.sha256(source.encode()).hexdigest(),characters=len(source),runs={k:dict(seconds_median=statistics.median(times[k]),seconds=times[k],segments=len(rows[k]),dialogue=sum(x.kind=='dialogue' for x in rows[k]),unknown=sum(x.speaker==UNKNOWN for x in rows[k])) for k in times},new_suggestions=sum(c['previous']==UNKNOWN for c in changes),previous_labels_changed=sum(c['previous']!=UNKNOWN for c in changes),confirmed_labels_changed=0,source_preserved=True,accuracy_measured=False,changes=changes)
    print(json.dumps(out,ensure_ascii=False,indent=2))
    if a.output:a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
