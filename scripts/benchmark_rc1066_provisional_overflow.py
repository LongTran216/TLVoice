"""Full-source control + simulated context rejection; never claims real inference."""
import argparse, hashlib, json, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice.story_scene_ai import scene_review, ContextTooLarge
from vnvoice.story_dynamic_identity import is_provisional
from vnvoice.story_structure import content_type

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    source=a.source.read_text(encoding='utf-8-sig');rows=parse_story(source)
    report={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'characters':len(source),'segments':len(rows),'offline_unknown':sum(r.speaker=='Chưa xác định' for r in rows),'inference_executed':False,'ram_benchmarked':False,'accuracy_measured':False,'runs':{}}
    for ctx in (8192,4096):
        for overflow in (False,True):
            attempted=[];evidence=[]
            def request(endpoint,model,prompt,**kw):
                targets=prompt['targets'];attempted.append(len(targets))
                # Simulate a tokenizer refusing groups > 2 targets; not a real token estimate.
                if overflow and len(targets)>2:raise ContextTooLarge(ctx,ctx)
                evidence.extend(prompt.get('anonymous_candidates',[]) if not kw.get('verify') else [])
                return {'results':[{'id':e['target'],'speaker':e['label'],'evidence':[{'id':e['evidence_row'],'quote':e['quote']}]} for e in prompt.get('anonymous_candidates',[])]}
            t=time.perf_counter();out,stats=scene_review(source,rows,endpoint='x',model='x',probe=False,request=request,budget=2000,context_limit=ctx,chronological=True);elapsed=time.perf_counter()-t
            assert ''.join(r.text for r in out)==source and all(source[r.start:r.end]==r.text for r in out)
            assert all(x==y for x,y in zip(rows,out) if x.review=='confirmed')
            changes=[{'row':i,'start':y.start,'end':y.end,'text':y.text,'before':x.speaker,'after':y.speaker} for i,(x,y) in enumerate(zip(rows,out)) if x!=y]
            assert all(is_provisional(c['after']) for c in changes)
            report['runs'][f'{ctx}_{"overflow_mock" if overflow else "control_mock"}']={'stats':stats,'seconds':round(elapsed,3),'preflight_attempts':len(attempted),'source_preserved':True,'provisional_changes':changes,'evidence':evidence,'named_new_speakers':0}
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
