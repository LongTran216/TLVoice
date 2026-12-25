"""Compare Revision B path and Revision C on an external, unchanged source."""
import argparse, json, hashlib, statistics, sys, time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story

@patch('vnvoice.story_discourse_grounding.resolve',return_value={})
def main(_disabled_revision_e):
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    s=a.source.read_text(encoding='utf-8-sig');runs={};times={'B':[],'C':[]};rows={}
    for _ in range(3):
        for key in ('B','C'):
            t=time.perf_counter()
            if key=='B':
                with patch('vnvoice.story_scene_identity.resolve_scene_identity',return_value={}), patch('vnvoice.story_scene_identity.resolve_addressed_subject',return_value={}):r=parse_story(s)
            else:r=parse_story(s)
            times[key].append(time.perf_counter()-t);rows[key]=r
            assert ''.join(x.text for x in r)==s
            assert all(x.start==(r[i-1].end if i else 0) and x.end-x.start==len(x.text) for i,x in enumerate(r))
    for k,r in rows.items():runs[k]={'seconds_median':statistics.median(times[k]),'segments':len(r),'dialogue':sum(x.kind=='dialogue' for x in r),'unknown':sum(x.speaker=='Chưa xác định' for x in r)}
    assert len(rows['B'])==len(rows['C']);changes=[]
    for x,y in zip(rows['B'],rows['C']):
        if x!=y:
            assert x.speaker=='Chưa xác định' and x.review=='pending' and y.review=='suggested' and (x.start,x.end,x.text)==(y.start,y.end,y.text)
            changes.append({'start':y.start,'end':y.end,'speaker':y.speaker,'method':y.method})
    report={'source_sha256':hashlib.sha256(s.encode()).hexdigest(),'characters':len(s),'runs':runs,'new_suggestions':len(changes),'previous_labels_changed':0,'source_preserved':True,'accuracy_measured':False,'changes':changes}
    out=json.dumps(report,ensure_ascii=False,indent=2);print(out)
    if a.output:a.output.write_text(out,encoding='utf-8')
if __name__=='__main__':main()
