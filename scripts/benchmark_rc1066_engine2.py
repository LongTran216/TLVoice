"""Compare legacy P and Narrative 2.0 on reference scenes. No reference answers in prompts."""
import argparse,hashlib,json,sys,time,zipfile,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--plan-only',action='store_true');p.add_argument('--both',action='store_true',help='also run legacy P');p.add_argument('--memory-ablation',action='store_true',help='also run Engine 2.1 without remote context');p.add_argument('--history-ablation',action='store_true',help='compare Engine 2.2 with and without speculative reader history');p.add_argument('--reference',choices=('26','89'),default='26');p.add_argument('--budget',type=int,default=40);p.add_argument('--context',type=int,choices=(4096,8192),default=8192);p.add_argument('--output',type=Path,default=ROOT/'reports'/'rc1066_engine2_real.json');args=p.parse_args()
    from vnvoice.character_director import parse_story
    from vnvoice import story_scene_ai as old,story_narrative_v2 as new
    from vnvoice.local_ai_runtime import managed_review
    if args.source.suffix.lower()=='.zip':
        with zipfile.ZipFile(args.source) as z:text=z.read('source.txt').decode('utf-8-sig')
    else:text=args.source.read_text(encoding='utf-8-sig')
    text=text.replace('\r\n','\n').replace('\r','\n');sha=hashlib.sha256(text.encode()).hexdigest()
    if sha!='735300d79888dd048163fe52a6f9a0de88afcc54ad8525e0c944b56bb556477e':p.error('Dùng đúng source.txt trong Test(2).zip gốc.')
    t=time.monotonic();rows=parse_story(text);parse_s=time.monotonic()-t
    ref=json.loads((ROOT/'reports'/('rc1066_engine2_reference26.json' if args.reference=='26' else 'rc1066_h_assistant_reference.json')).read_text(encoding='utf-8'));lookup={(x.start,x.end):i for i,x in enumerate(rows)}
    wanted={}
    for x in ref:
        i=lookup.get((x['start'],x['end']));assert i is not None and rows[i].text==x['text'];wanted[i]=x
    def score(rs):
        return dict(correct=sum(rs[i].speaker==x['speaker'] for i,x in wanted.items()),unknown=sum(rs[i].speaker=='Chưa xác định' for i in wanted),wrong_or_other=sum(rs[i].speaker not in ('Chưa xác định',x['speaker']) for i,x in wanted.items()))
    max_chars=2000 if args.context==4096 else 5200;max_targets=4 if args.context==4096 else 12
    old_windows=list(old.scene_windows(rows,max_chars,max_targets));new_windows=list(old.scene_windows(rows,max_chars,max_targets,target_filter=new.target))
    def plan(ws,exact=False):
        selected=[w for w in ws if set(w[2])&wanted.keys()];ids={i for w in ws for i in w[2]};chosen={i for w in selected for i in w[2]}
        if exact:chosen&=wanted.keys()
        return dict(full_groups=len(ws),full_targets=len(ids),selected_groups=len(selected),selected_targets=len(chosen),reference_planned=len(wanted.keys()&chosen),nominal_max_calls=2*len(selected))
    report=dict(note='Nhãn tham khảo do trợ lý đọc, không phải nghiệm thu độc lập. Plan-only không chạy model. Nhãn không được đưa vào prompt.',source_sha256=sha,parse_seconds=round(parse_s,3),reference_count=len(wanted),baseline=score(rows),legacy_plan=plan(old_windows),engine2_plan=plan(new_windows,exact=True),plan_only=args.plan_only,context=args.context,results={})
    def execute(engine):
        traced=[];original=old.request_scene
        def trace(endpoint,model,prompt,**kw):
            event=dict(targets=prompt['targets'],phase='author' if kw.get('verify') else 'reader');traced.append(event)
            t=time.monotonic()
            try:result=original(endpoint,model,prompt,**kw);event['response']=result;return result
            except Exception as exc:event['error']=str(exc);raise
            finally:event['seconds']=round(time.monotonic()-t,3)
        old_plan=old.scene_windows
        def filtered(*a,**kw):return (w for w in old_plan(*a,**kw) if wanted.keys()&set(w[2]))
        opts=dict(budget=args.budget,batch_size=12,memory_mode='low',context=args.context,kv='f16',progress=lambda x,y,z:print(f'{x}/{y} {z}',flush=True))
        try:
            with tempfile.TemporaryDirectory() as temp, patch.object(old,'request_scene',trace):
                if engine in ('engine2','engine2_without_memory','engine2_without_history'):out,stats=managed_review(text,rows,narrative_v2=True,selected_target_ids=list(wanted),source_memory=engine!='engine2_without_memory',semantic_history=engine!='engine2_without_history',evidence_path=Path(temp)/'evidence.db',**opts)
                else:
                    with patch.object(old,'scene_windows',filtered):out,stats=managed_review(text,rows,chronological=True,**opts)
            report['results'][engine]=dict(score=score(out),stats=stats,complete=not (stats.get('failed') or stats.get('remaining_groups') or stats.get('skipped_targets') and engine.startswith('engine2')),details=[dict(**x,baseline=rows[i].speaker,final=out[i].speaker) for i,x in wanted.items()],raw_requests=traced)
        except Exception as exc:report['results'][engine]=dict(error=type(exc).__name__+': '+str(exc),raw_requests=traced)
    if not args.plan_only:
        if args.both:execute('legacy')
        if args.memory_ablation:execute('engine2_without_memory')
        if args.history_ablation:execute('engine2_without_history')
        execute('engine2')
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='results'},ensure_ascii=False,indent=2));print('Report:',args.output)
    return int(any('error' in x or not x.get('complete') for x in report['results'].values()))
if __name__=='__main__':raise SystemExit(main())
