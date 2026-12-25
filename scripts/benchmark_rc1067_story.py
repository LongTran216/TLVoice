"""Actual offline attribution comparison against the Engine 2.8 ZIP.
Reference labels are assistant-authored, and informed development; not held-out.
No Qwen calls. The baseline is executed in a fresh isolated import process.
"""
import argparse,collections,hashlib,json,os,statistics,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def read_source(path):
    path=Path(path)
    if path.suffix.lower()=='.zip':
        with zipfile.ZipFile(path) as z:s=z.read('source.txt').decode('utf-8-sig')
    else:s=path.read_text(encoding='utf-8-sig')
    return s.replace('\r\n','\n').replace('\r','\n')

WORKER='''import dataclasses,json,sys,time
from vnvoice.character_director import parse_story
s=open(sys.argv[1],encoding='utf-8').read();times=[]
for _ in range(int(sys.argv[3])):
 t=time.perf_counter();r=parse_story(s);times.append(time.perf_counter()-t)
assert ''.join(x.text for x in r)==s and all(s[x.start:x.end]==x.text for x in r)
json.dump({'times':times,'rows':[dataclasses.asdict(x) for x in r]},open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False)
'''

def main():
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('baseline_zip');p.add_argument('--runs',type=int,default=3);p.add_argument('--output',type=Path,default=ROOT/'reports'/'rc1067_story_benchmark.json');a=p.parse_args();source=read_source(a.source)
    if a.runs<1:p.error('--runs must be positive')
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);src=d/'source.txt';src.write_text(source,encoding='utf-8');base=d/'baseline'
        with zipfile.ZipFile(a.baseline_zip) as z:
            for info in z.infolist():
                if info.filename.startswith('VNVoice/src/') and not info.is_dir():
                    if not (base/info.filename).resolve().is_relative_to(base.resolve()):raise ValueError('Unsafe ZIP path')
                    z.extract(info,base)
        results={k:{'times':[]} for k in ('baseline','candidate')}
        for _ in range(a.runs):
            for k,root in [('baseline',base/'VNVoice'),('candidate',ROOT)]:
                out=d/(k+'.json');env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONUTF8='1');subprocess.run([sys.executable,'-c',WORKER,str(src),str(out),'1'],cwd=root,env=env,check=True)
                r=json.loads(out.read_text(encoding='utf-8'));results[k]['times']+=r['times'];results[k]['rows']=r['rows']
        old,new=results['baseline']['rows'],results['candidate']['rows'];assert [(r['start'],r['end'],r['text'],r['kind'],r['subtype']) for r in old]==[(r['start'],r['end'],r['text'],r['kind'],r['subtype']) for r in new]
        sys.path.insert(0,str(ROOT/'src'));from vnvoice.character_director import Segment
        from vnvoice.story_unified import CharacterIndex
        from vnvoice.story_dynamic_identity import is_provisional
        from vnvoice.story_source_ownership import unopposed
        from vnvoice.story_narrative_resolution import resolve_source_turns
        from vnvoice.story_structure import content_type
        import dataclasses
        rows=[Segment(**r) for r in old];idx=CharacterIndex(rows,{},include_anchors=False)
        w=resolve_source_turns(rows,idx,unopposed(rows,idx))
        unknown='Chưa xác định';changes=[]
        for i,(x,y) in enumerate(zip(old,new)):
            if x['speaker']==y['speaker']:continue
            assert x['speaker']==unknown and y['review']=='suggested'
            f=w[i];assert f['actor']==y['speaker']
            assert all(source[e['start']:e['end']]==e['quote'] for e in f['witnesses'])
            changes.append(dict(row=i,start=y['start'],end=y['end'],text=y['text'],previous=x['speaker'],speaker=y['speaker'],method=y['method'],change='named',evidence=f))
        def scores(records):
            names={(x['start'],x['end']):x for x in records};result={}
            for count,path in [(26,'rc1066_engine2_reference26.json'),(89,'rc1066_h_assistant_reference.json')]:
                ref=json.loads((ROOT/'reports'/path).read_text(encoding='utf-8'));r=collections.Counter()
                for x in ref:
                    y=names.get((x['start'],x['end']))
                    if not y or y['text']!=x['text']:r['not_aligned']+=1;continue
                    r['matched' if y['speaker']==x['speaker'] else 'unknown' if y['speaker']==unknown else 'provisional' if is_provisional(y['speaker']) else 'wrong']+=1
                result[str(count)]={k:r[k] for k in ('matched','unknown','provisional','wrong','not_aligned')}
            return result
        summary={}
        for k,r in results.items():
            rr=[Segment(**x) for x in r['rows']];dialogue=[x for x in rr if content_type(x) in ('dialogue','thought')]
            summary[k]=dict(dialogue_thought=len(dialogue),unknown=sum(x.speaker==unknown for x in dialogue),named=sum(x.speaker!=unknown and not is_provisional(x.speaker) for x in dialogue),provisional=sum(is_provisional(x.speaker) for x in dialogue),seconds=r['times'],median_seconds=statistics.median(r['times']),reference=scores(r['rows']))
        from vnvoice.story_scene_ai import scene_windows, narrative_context, budgeted_narrative_windows
        from vnvoice.story_narrative_v2 import target
        planning={}
        for limit,cap in ((4096,2000),(8192,5200)):
            groups=list(scene_windows(rr,max_chars=cap,max_targets=4 if limit==4096 else 12,target_filter=target))
            before=after=added_groups=clipped=0
            for start,end,ids in groups:
                context=narrative_context(rr,start,end,ids,cap)
                old_ids=set(range(start,end));new_ids={e['id'] for e in context}
                assert sum(len(e['text']) for e in context)<=cap
                assert all(rr[e['id']].text[e.get('source_offset',0):e.get('source_end_offset',len(rr[e['id']].text))]==e['text'] for e in context)
                for i in ids:
                    before+=sum(j in old_ids and rr[j].kind=='narration' and bool(rr[j].text.strip()) for j in (i-1,i+1) if 0<=j<len(rr))
                    after+=sum(j in new_ids and rr[j].kind=='narration' and bool(rr[j].text.strip()) for j in (i-1,i+1) if 0<=j<len(rr))
                added_groups+=bool(new_ids-old_ids)
                clipped+=sum('source_offset' in e and e['id'] in old_ids for e in context)
            def pending_count(windows,count):
                return sum(rr[i].speaker==unknown or is_provisional(rr[i].speaker) for _,_,ids in windows[:count] for i in ids)
            budget_planning={str(n):dict(chronological_pending=pending_count(groups,n//2),priority_pending=pending_count(budgeted_narrative_windows(rr,groups,n),n//2)) for n in (40,100)}
            planning[str(limit)]=dict(budget_planning=budget_planning,groups=len(groups),planned_targets=sum(len(t) for _,_,t in groups),adjacent_narration_before=before,adjacent_narration_after=after,groups_with_added_edge=added_groups,scene_prefixes_clipped=clipped,max_context_characters=cap)
        report=dict(scene_context_planning=planning,note='Actual offline runs on the original source, alternating independent baseline and candidate processes. Reference labels informed development and are not a held-out accuracy estimate. No Qwen inference. All changes are unconfirmed suggestions.',source_sha256=hashlib.sha256(source.encode()).hexdigest(),source_characters=len(source),segments=len(new),source_preserved=True,source_turn_proposals=len(w),rules=dict(collections.Counter(x['evidence']['rule'] for x in changes)),change_counts=dict(collections.Counter(x['change'] for x in changes)),summary=summary,added=sum(x['previous']==unknown and x['speaker']!=unknown for x in changes),reassigned=sum(x['previous']!=unknown and x['speaker']!=unknown for x in changes),withdrawn=sum(x['previous']!=unknown and x['speaker']==unknown for x in changes),changes=changes)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='changes'},ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
