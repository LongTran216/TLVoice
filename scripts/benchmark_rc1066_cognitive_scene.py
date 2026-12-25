"""Reproducible G/H scheduling comparison on exact source. No model required.
The legacy function is the Revision G scheduling implementation; neither
planning metrics nor the reference sample imply measured inference quality.
"""
import argparse,hashlib,json,statistics,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice.story_scene_ai import scene_windows, prioritize_windows, eligible, UNKNOWN, SCENE
from vnvoice.story_scene_memory import _BREAK
from vnvoice.story_structure import content_type,narrative_evidence
from vnvoice.story_ai_evaluation import evaluate

def legacy_windows(rows,max_chars=5200,max_targets=12):
    boundaries=[0]+[i for i,r in enumerate(rows) if i and r.kind=='narration' and any(p.search(narrative_evidence({'kind':r.kind,'type':content_type(r),'text':r.text})) for p in (SCENE,_BREAK))]+[len(rows)]
    for start,end in zip(boundaries,boundaries[1:]):
        targets=[i for i in range(start,end) if eligible(rows[i])];pos=0
        while pos<len(targets):
            first=targets[pos]; last=first; group=[first]; pos+=1
            while pos<len(targets) and len(group)<max_targets and rows[targets[pos]].end-rows[first].start<=max_chars//2:
                last=targets[pos]; group.append(last); pos+=1
            if rows[last].end-rows[first].start>max_chars:continue
            a,b=first,last+1
            while a>start and rows[b-1].end-rows[a-1].start<=max_chars and first-a<12:a-=1
            while b<end and rows[b].end-rows[a].start<=max_chars and b-last<13:b+=1
            yield a,b,group

def metrics(rows,windows):
    ids=[i for a,b,t in windows for i in t]
    assert len(set(ids))==len(ids)
    assert all(rows[b-1].end-rows[a].start<=5200 for a,b,t in windows)
    def budget(n):
        planned=[i for a,b,t in windows[:n//2] for i in t]
        return {'targets':len(planned),'unknown':sum(rows[i].speaker==UNKNOWN for i in planned)}
    return {'groups':len(windows),'targets':len(ids),'unknown':sum(rows[i].speaker==UNKNOWN for i in ids),'max_requests_two_pass':2*len(windows),'mean_source_chars_per_window':statistics.mean(rows[b-1].end-rows[a].start for a,b,t in windows) if windows else 0,'total_source_chars_across_windows':sum(rows[b-1].end-rows[a].start for a,b,t in windows),'budget_40_worst_case':budget(40),'budget_100_worst_case':budget(100),'budget_2000_worst_case':budget(2000)}

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--reference',type=Path);a=p.parse_args()
    s=a.source.read_text(encoding='utf-8-sig');rows=parse_story(s);assert ''.join(x.text for x in rows)==s
    old=list(legacy_windows(rows));new=prioritize_windows(rows,scene_windows(rows));expected={i for i,r in enumerate(rows) if eligible(r) and len(r.text)<=5200}
    assert {i for _,_,t in new for i in t}==expected
    d={'source_sha256':hashlib.sha256(s.encode()).hexdigest(),'characters':len(s),'segments':len(rows),'offline_unknown':sum(r.speaker==UNKNOWN for r in rows),'G':metrics(rows,old),'H':metrics(rows,new),'inference_executed':False,'accuracy_measured_by_inference':False,'source_preserved':True,'notes':'Budget metrics assume two new requests per group, no cache; actual throughput depends on model responses. H changes AI scheduling and prompt, not offline parser.'}
    if a.reference:d['assistant_reference_baseline']=evaluate(s,rows,rows,json.loads(a.reference.read_text(encoding='utf-8-sig')))
    a.output.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(d,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
