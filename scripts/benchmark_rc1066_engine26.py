"""Compare Engine 2.5 and 2.6 on the original corpus; separate role from type gains."""
import argparse, collections, dataclasses, hashlib, json, os, statistics, subprocess, sys, tempfile, zipfile
from pathlib import Path
from benchmark_rc1066_engine25 import read_source,WORKER
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('baseline_zip');p.add_argument('--runs',type=int,default=2);p.add_argument('--output',type=Path,default=ROOT/'reports'/'rc1066_engine26_benchmark.json');a=p.parse_args()
    if a.runs<1:p.error('--runs must be positive')
    source=read_source(a.source);sys.path.insert(0,str(ROOT/'src'))
    from vnvoice.character_director import Segment
    from vnvoice.story_unified import CharacterIndex,UNKNOWN
    from vnvoice.story_structure import content_type,contextual_effect
    from vnvoice.story_source_ownership import unopposed,expand_source_index,recover_new_identity_tags
    from vnvoice.story_narrative_v2 import review
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/'source.txt';src.write_text(source,encoding='utf-8');base=d/'baseline'
        with zipfile.ZipFile(a.baseline_zip) as z:
            for info in z.infolist():
                if info.filename.startswith('VNVoice/src/') and not info.is_dir():
                    if not (base/info.filename).resolve().is_relative_to(base.resolve()):raise ValueError('Unsafe ZIP path')
                    z.extract(info,base)
        results={k:{'times':[]} for k in ('baseline','candidate')}
        for _ in range(a.runs):
            for k,root in [('baseline',base/'VNVoice'),('candidate',ROOT)]:
                out=d/(k+'.json');env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONUTF8='1');subprocess.run([sys.executable,'-c',WORKER,str(src),str(out),'1'],cwd=root,env=env,check=True)
                rr=json.loads(out.read_text(encoding='utf-8'));results[k]['times']+=rr['times'];results[k]['rows']=rr['rows']
        old,new=([Segment(**x) for x in results[k]['rows']] for k in ('baseline','candidate'))
        assert [(x.start,x.end,x.text,x.kind) for x in old]==[(x.start,x.end,x.text,x.kind) for x in new]
        idx=CharacterIndex(new,{},include_anchors=False);w=unopposed(new,idx);expanded,extra=expand_source_index(idx,w)
        restored=[dataclasses.replace(x) for x in new]
        for i,x in enumerate(new):
            if x.method=='context-source-registry':restored[i]=dataclasses.replace(old[i])
        recovered=recover_new_identity_tags(restored,idx,w)
        changes=[]
        for i,(x,y) in enumerate(zip(old,new)):
            if x.speaker==y.speaker and content_type(x)==content_type(y):continue
            record=dict(row=i,start=y.start,end=y.end,text=y.text,previous=x.speaker,speaker=y.speaker,old_type=content_type(x),new_type=content_type(y),method=y.method)
            if content_type(y)=='effect' and content_type(x)!='effect':
                left=source[max(0,y.start-200):y.start];right=source[y.end:y.end+220];body=y.text.strip('“”「」『』«»"').strip()
                record.update(change='type_correction',before=left,after=right,contextual_effect=contextual_effect(body,left,right));assert record['contextual_effect']
            elif i in recovered:
                f=recovered[i];assert source[f.start:f.end]==f.quote;record.update(change='named_proposal',witness=dataclasses.asdict(f))
            else:record.update(change='other',before=source[max(0,y.start-200):y.start],after=source[y.end:y.end+220])
            changes.append(record)
        def score(rows):
            lookup={(r.start,r.end):r for r in rows};out={}
            for count,path in [(26,'rc1066_engine2_reference26.json'),(89,'rc1066_h_assistant_reference.json')]:
                counts=collections.Counter()
                for x in json.loads((ROOT/'reports'/path).read_text(encoding='utf-8')):
                    r=lookup.get((x['start'],x['end']))
                    if not r or r.text!=x['text']:counts['not_aligned']+=1;continue
                    counts['matched' if r.speaker==x['speaker'] else 'unknown' if r.speaker==UNKNOWN else 'wrong']+=1
                out[str(count)]={k:counts[k] for k in ('matched','unknown','wrong','not_aligned')}
            return out
        summary={}
        for k,rows in [('baseline',old),('candidate',new)]:
            dt=[r for r in rows if content_type(r) in ('dialogue','thought')]
            summary[k]=dict(dialogue_thought=len(dt),unknown=sum(r.speaker==UNKNOWN for r in dt),named_or_provisional=sum(r.speaker!=UNKNOWN for r in dt),types=dict(collections.Counter(content_type(r) for r in rows)),seconds=results[k]['times'],median_seconds=statistics.median(results[k]['times']),reference=score(rows))
        def provider(e,m,prompt,verify=False):
            for h in prompt.get('source_role_hints',[]):
                assert h['target'] in prompt['targets'];entry=next(x for x in prompt['context'] if x['id']==h['id']);r=new[h['id']];assert r.kind=='narration' and entry['text']==r.text and 0<=h['start']-r.start<h['end']-r.start<=len(r.text)
            return {'results':[]}
        out,stats=review(source,new,endpoint='fake',model='fake',probe=False,request=provider,evidence_path=d/'evidence.sqlite3')
        assert not stats['failed'] and not stats['remaining_targets'] and ''.join(x.text for x in out)==source and all(x.speaker==y.speaker for x,y in zip(out,new))
        report=dict(note='Offline independent baseline/candidate execution. Sound-type corrections are NOT new character assignments. Reference labels are assistant-authored and informed earlier development. AI integration uses an empty fake provider, not Qwen inference.',source_sha256=hashlib.sha256(source.encode()).hexdigest(),source_characters=len(source),segments=len(new),source_preserved=True,summary=summary,registry_original=len(idx.names),registry_expanded=len(expanded.names),registry_new_names=sorted(extra.values()),registry_witnesses=[dict(target=i,**dataclasses.asdict(f)) for i,f in w.items() if f.actor.casefold() in extra],change_counts=dict(collections.Counter(x['change'] for x in changes)),changes=changes,ai_integration={k:v for k,v in stats.items() if k!='diagnostics'})
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k not in ('changes','registry_witnesses','ai_integration')},ensure_ascii=False,indent=2));print('AI hints:',report['ai_integration']['source_role_hint_groups'],report['ai_integration']['source_role_hint_targets']);return 0
if __name__=='__main__':raise SystemExit(main())
