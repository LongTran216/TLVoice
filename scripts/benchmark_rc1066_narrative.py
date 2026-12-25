"""Compare the unchanged parser path with RC1066 on an external source.txt."""
import argparse, collections, hashlib, json, statistics, sys, time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story

@patch('vnvoice.story_discourse_grounding.resolve',return_value={})
def main(_disabled_revision_e):
    p=argparse.ArgumentParser(); p.add_argument('source',type=Path); p.add_argument('--output',type=Path); a=p.parse_args(); s=a.source.read_text(encoding='utf-8-sig'); runs={}; results={}
    for name in ('baseline','rc1066'):
        times=[]
        for _ in range(3):
            t=time.perf_counter()
            if name=='baseline':
                with patch('vnvoice.story_narrative_resolution.resolve',return_value={}): r=parse_story(s)
            else:r=parse_story(s)
            times.append(time.perf_counter()-t)
        assert ''.join(x.text for x in r)==s
        assert all(x.start==(r[i-1].end if i else 0) and x.end-x.start==len(x.text) for i,x in enumerate(r))
        results[name]=r; runs[name]={'seconds_median':statistics.median(times),'segments':len(r),'dialogue':sum(x.kind=='dialogue' for x in r),'unknown':sum(x.speaker=='Chưa xác định' for x in r)}
    b,n=results.values(); assert len(b)==len(n); changes=[(x,y) for x,y in zip(b,n) if x!=y]; assert all(x.speaker=='Chưa xác định' and x.review=='pending' and y.review=='suggested' for x,y in changes)
    report={'source_sha256':hashlib.sha256(s.encode()).hexdigest(),'characters':len(s),'runs':runs,'new_suggestions':len(changes),'previous_labels_changed':0,'source_preserved':True,'accuracy_measured':False,'method_counts':dict(collections.Counter(y.method for x,y in changes))}; out=json.dumps(report,ensure_ascii=False,indent=2); print(out)
    if a.output:a.output.write_text(out,encoding='utf-8')
if __name__=='__main__':main()
