"""Controlled C/D comparison, independently auditable exact source spans."""
import argparse, hashlib, json, statistics, sys, time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.story_reader_author import audit

@patch('vnvoice.story_discourse_grounding.resolve',return_value={})
def main(_disabled_revision_e):
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path);p.add_argument('--audit',type=Path);p.add_argument('--repeats',type=int,default=3);a=p.parse_args()
    source=a.source.read_text(encoding='utf-8-sig');digest=hashlib.sha256(source.encode()).hexdigest();times={k:[] for k in ('C','D')};rows={}
    for _ in range(max(1,a.repeats)):
        for key in ('C','D'):
            t=time.perf_counter()
            if key=='C':
                with patch('vnvoice.story_reader_author.resolve',return_value={}):r=parse_story(source)
            else:r=parse_story(source)
            times[key].append(time.perf_counter()-t);rows[key]=r
            assert ''.join(x.text for x in r)==source and all(x.start==(r[i-1].end if i else 0) and x.end-x.start==len(x.text) for i,x in enumerate(r))
    assert len(rows['C'])==len(rows['D']);changes=[]
    for before,after in zip(rows['C'],rows['D']):
        assert (before.start,before.end,before.text)==(after.start,after.end,after.text)
        if before!=after:
            assert before.speaker==UNKNOWN and before.review=='pending' and after.review=='suggested'
            changes.append(dict(start=after.start,end=after.end,speaker=after.speaker,method=after.method))
    ledger=audit(rows['D'],CharacterIndex(rows['D'],{},include_anchors=False))
    out=dict(source_sha256=digest,characters=len(source),runs={k:dict(seconds_median=statistics.median(times[k]),segments=len(rows[k]),dialogue=sum(x.kind=='dialogue' for x in rows[k]),unknown=sum(x.speaker==UNKNOWN for x in rows[k])) for k in times},new_suggestions=len(changes),previous_labels_changed=0,source_preserved=True,accuracy_measured=False,changes=changes,ledger=dict(rows=len(ledger),explicit_speakers=sum(bool(x['speaker_candidates']) for x in ledger),explicit_topics=sum(bool(x['explicit_topics']) for x in ledger),addressee_candidates=sum(bool(x['addressee_candidates']) for x in ledger),recent_action=sum(bool(x['action_evidence']) for x in ledger),departure_evidence=sum(bool(x['departed']) for x in ledger),warnings=sum(bool(x['warning']) for x in ledger),conflicts=sum(bool(x['conflict']) for x in ledger)))
    print(json.dumps(out,ensure_ascii=False,indent=2))
    if a.output:a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    if a.audit:a.audit.write_text(json.dumps(dict(schema=1,source_hash=digest,rows=ledger),ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
