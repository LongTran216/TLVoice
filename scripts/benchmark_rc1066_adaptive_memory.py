"""Actual full-source scheduling + SQLite evidence dry run; no model inference."""
import argparse,hashlib,json,sys,time,tempfile,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice.story_scene_ai import scene_review,scene_windows,prioritize_windows,UNKNOWN
from vnvoice.ai_memory_profile import select_profile,profile_dict,GIB
from vnvoice.story_ai_evaluation import evaluate

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--reference',type=Path);a=p.parse_args()
    source=a.source.read_text(encoding='utf-8-sig');t=time.perf_counter();rows=parse_story(source);parse_seconds=time.perf_counter()-t
    assert ''.join(r.text for r in rows)==source and all(source[r.start:r.end]==r.text for r in rows)
    data={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'characters':len(source),'segments':len(rows),'offline_unknown':sum(r.speaker==UNKNOWN for r in rows),'source_preserved':True,'parse_seconds':parse_seconds,'inference_executed':False,'ram_benchmarked':False,'profiles':{str(n):profile_dict(select_profile(n*GIB,'auto','f16')) for n in (5,6,7,8,10)},'plans':{}}
    for ctx,chars,targets in [(8192,5200,12),(4096,2000,4)]:
        for chronological in (False,True):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'evidence.sqlite3'; prompts=[]
                def request(e,m,p,**kw):
                    prompts.append({'targets':p['targets'],'chars':sum(len(r['text']) for r in p['context']),'hints':len(p.get('historical_evidence',[])),'json_chars':len(json.dumps(p,ensure_ascii=False))})
                    return {'results':[]}
                t=time.perf_counter();out,stats=scene_review(source,rows,endpoint='x',model='x',budget=2000,probe=False,request=request,context_limit=ctx,chronological=chronological,evidence_path=path if chronological else None);elapsed=time.perf_counter()-t
                assert out==rows and not stats['failed'] and stats['remaining_targets']==0
                planned=[j for q in prompts[:50] for j in q['targets']]
                data['plans'][f'{ctx}_{"chronological" if chronological else "priority"}']={'stats':stats,'dry_run_seconds':round(elapsed,3),'database_bytes':path.stat().st_size if path.exists() else 0,'mean_source_chars':round(statistics.mean(q['chars'] for q in prompts),1),'mean_prompt_json_chars':round(statistics.mean(q['json_chars'] for q in prompts),1),'max_prompt_json_chars':max(q['json_chars'] for q in prompts),'unknown_with_100_calls_worst_case':sum(rows[j].speaker==UNKNOWN for j in planned),'notes':'Mock empty replies; no actual AI, tokens, RAM or accuracy measured. Budget estimate assumes two calls per group.'}
    if a.reference:data['reference_baseline']=evaluate(source,rows,rows,json.loads(a.reference.read_text(encoding='utf-8-sig')))
    a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
