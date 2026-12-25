"""Actual offline attribution comparison against the Engine 2.6 ZIP.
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
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('baseline_zip');p.add_argument('--runs',type=int,default=3);p.add_argument('--output',type=Path,default=ROOT/'reports'/'rc1066_engine27_benchmark.json');a=p.parse_args();source=read_source(a.source)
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
        from vnvoice.story_dynamic_identity import source_descriptor_evidence,is_provisional
        from vnvoice.story_identity_graph import IdentityGraph
        from vnvoice.story_structure import content_type
        import dataclasses
        rows=[Segment(**r) for r in new];idx=CharacterIndex(rows,{},include_anchors=False)
        w={e.row:e for e in source_descriptor_evidence(rows,idx)};graph=IdentityGraph(rows,idx,retrieval=False)
        unknown='Chưa xác định';changes=[]
        for i,(x,y) in enumerate(zip(old,new)):
            if x['speaker']==y['speaker']:continue
            assert x['speaker']==unknown and y['review']=='suggested'
            f=w[i];assert f.quote in rows[f.evidence_row].text
            paths=graph.paths(f.label.split(' [chưa rõ tên @',1)[0].casefold(),f.anchor)
            changes.append(dict(row=i,start=y['start'],end=y['end'],text=y['text'],previous=x['speaker'],speaker=y['speaker'],method=y['method'],change='provisional' if is_provisional(y['speaker']) else 'named',witness=dataclasses.asdict(f),paths=[dict(name=n,edges=[dict(**dataclasses.asdict(e),quote=source[e.start:e.end]) for e in edges]) for n,edges in paths]))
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
        report=dict(note='Actual offline runs on the original source, alternating independent baseline and candidate processes. Reference labels informed development and are not a held-out accuracy estimate. No Qwen inference. All changes are unconfirmed suggestions.',source_sha256=hashlib.sha256(source.encode()).hexdigest(),source_characters=len(source),segments=len(new),source_preserved=True,descriptor_anchors=len(w),change_counts=dict(collections.Counter(x['change'] for x in changes)),summary=summary,added=sum(x['previous']==unknown and x['speaker']!=unknown for x in changes),reassigned=sum(x['previous']!=unknown and x['speaker']!=unknown for x in changes),withdrawn=sum(x['previous']!=unknown and x['speaker']==unknown for x in changes),changes=changes)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='changes'},ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
