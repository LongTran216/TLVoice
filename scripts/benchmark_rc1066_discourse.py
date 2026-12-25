"""Compare Revision D/E on identical text; no inferred accuracy claim."""
import argparse,hashlib,json,statistics,sys,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.story_discourse_grounding import resolve
from vnvoice.story_reader_author import collect,rejection

@patch('vnvoice.story_semantic_frames.collect',return_value={})
def main(_frames):
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path);p.add_argument('--repeats',type=int,default=3);a=p.parse_args()
    source=a.source.read_text(encoding='utf-8-sig');times={'D':[],'E':[]};rows={}
    for rep in range(max(1,a.repeats)):
        for k in (('D','E') if rep%2==0 else ('E','D')):
            t=time.perf_counter()
            if k=='D':
                with patch('vnvoice.story_discourse_grounding.resolve',return_value={}):r=parse_story(source)
            else:r=parse_story(source)
            times[k].append(time.perf_counter()-t);rows[k]=r
            assert ''.join(x.text for x in r)==source and all(x.start==(r[i-1].end if i else 0) and x.end-x.start==len(x.text) for i,x in enumerate(r))
    assert len(rows['D'])==len(rows['E']);changes=[];corrections=[]
    for i,(before,after) in enumerate(zip(rows['D'],rows['E'])):
        assert (before.start,before.end,before.text)==(after.start,after.end,after.text)
        if before!=after:
            assert before.review!='confirmed' and after.review=='suggested'
            entry=dict(row=i,start=after.start,end=after.end,speaker=after.speaker,text=after.text)
            if before.speaker==UNKNOWN:
                assert before.review=='pending';changes.append(entry)
            else:corrections.append(dict(**entry,previous=before.speaker,previous_method=before.method))
    # Replay the new pass to capture its actual evidence and validate exact reproducibility.
    from dataclasses import replace
    d=[replace(x) for x in rows['D']];idx=CharacterIndex(d,{},include_anchors=False)
    evidence=resolve(d,idx);assert d==rows['E']
    for x in evidence['proposals']+evidence['corrections']:
        for f in x['anchors']:f['source']=source[f['start']:f['end']]
    ledger=collect(rows['E'],idx,grounded=True)
    warnings=[dict(row=i,start=rows['E'][i].start,speaker=rows['E'][i].speaker,warning=reason,candidates=list(r.speaker_candidates)) for i,r in ledger.items() if rows['E'][i].speaker!=UNKNOWN and (reason:=rejection(r,rows['E'][i].speaker))]
    out=dict(source_sha256=hashlib.sha256(source.encode()).hexdigest(),characters=len(source),runs={k:dict(seconds_median=statistics.median(times[k]),seconds=times[k],segments=len(rows[k]),dialogue=sum(x.kind=='dialogue' for x in rows[k]),unknown=sum(x.speaker==UNKNOWN for x in rows[k])) for k in times},new_suggestions=len(changes),previous_labels_changed=len(corrections),confirmed_labels_changed=0,corrections=corrections,correction_anchors=evidence['corrections'],source_preserved=True,accuracy_measured=False,discovered_identities=evidence['additions'],changes=changes,source_anchors=evidence['proposals'],audit_warnings=warnings)
    print(json.dumps(out,ensure_ascii=False,indent=2))
    if a.output:a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
