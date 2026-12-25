"""Compare baseline and real local AI on the same source; optional independent labels by offset."""
import argparse,json,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice.story_scene_ai import scene_review, eligible
from vnvoice.story_structure import content_type
from vnvoice.story_ai_evaluation import evaluate

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--model',default='vnvoice-qwen35-4b');p.add_argument('--managed',action='store_true',help='Use existing managed offline Qwen runtime');p.add_argument('--checkpoint',type=Path,help='Optional managed checkpoint database');p.add_argument('--endpoint',default='http://127.0.0.1:8080/v1/chat/completions');p.add_argument('--budget',type=int,default=100);p.add_argument('--gold',type=Path,help='JSON array of {start,end,speaker} independently reviewed');p.add_argument('--output',type=Path,default=Path('scene_ai_benchmark.json'));p.add_argument('--memory-mode',choices=['auto','low','balanced','speed'],default=None);p.add_argument('--kv',choices=['f16','q8_0'],default=None);p.add_argument('--context',type=int,choices=[4096,8192],default=None);p.add_argument('--chronological',action='store_true');p.add_argument('--evidence-db',type=Path);a=p.parse_args()
    text=a.source.read_text(encoding='utf-8-sig');t=time.perf_counter();base=parse_story(text);baseline_seconds=time.perf_counter()-t;t=time.perf_counter()
    progress=lambda x,y,z:print(f'{x}/{y} {z}',flush=True)
    if a.managed:
        from vnvoice.local_ai_runtime import managed_review, ALIAS
        a.model=ALIAS
        out,stats=managed_review(text,base,budget=a.budget,progress=progress,checkpoint=a.checkpoint,memory_mode=a.memory_mode,kv=a.kv,context=a.context,chronological=a.chronological,evidence_path=a.evidence_db)
    else:
        if a.checkpoint: p.error('--checkpoint requires --managed')
        out,stats=scene_review(text,base,endpoint=a.endpoint,model=a.model,budget=a.budget,progress=progress)
    elapsed=time.perf_counter()-t
    def score(rows):
        targets=[r for r in rows if r.kind=='dialogue' and content_type(r) in ('dialogue','thought')]; assigned=sum(r.speaker!='Chưa xác định' for r in targets);d={'targets':len(targets),'assigned':assigned,'coverage':assigned/max(1,len(targets))}
        if a.gold:
            labels={(x['start'],x['end']):x['speaker'] for x in json.loads(a.gold.read_text(encoding='utf-8-sig'))};matched=[(r,labels[(r.start,r.end)]) for r in targets if (r.start,r.end) in labels];answered=[(r,n) for r,n in matched if r.speaker!='Chưa xác định'];d.update(gold_matched=len(matched),gold_total=len(labels),gold_answered=len(answered),gold_correct=sum(r.speaker==n for r,n in answered),precision=sum(r.speaker==n for r,n in answered)/len(answered) if answered else None)
        return d
    report={'model':a.model,'baseline_seconds':baseline_seconds,'ai_seconds':elapsed,'baseline':score(base),'ai':score(out),'stats':stats,'source_preserved':''.join(r.text for r in out)==text,'changes':[{'start':r.start,'end':r.end,'text':r.text,'before':b.speaker,'after':r.speaker} for b,r in zip(base,out) if b.speaker!=r.speaker]}
    if a.gold: report['paired_evaluation']=evaluate(text,base,out,json.loads(a.gold.read_text(encoding='utf-8-sig')))
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='changes'},ensure_ascii=False,indent=2));return int(stats['failed'])
if __name__=='__main__':raise SystemExit(main())
