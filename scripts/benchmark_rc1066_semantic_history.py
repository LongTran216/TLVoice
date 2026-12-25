"""Full source verification with a deterministic grammar-based mock provider.
This exercises the validator, scheduler and memory, not model quality.
"""
import argparse, hashlib, json, sys, tempfile, time, zipfile, types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice import story_scene_ai as current
from vnvoice.story_reader_author import collect
from vnvoice.story_unified import CharacterIndex

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--baseline',type=Path);a=p.parse_args()
    source=a.source.read_text(encoding='utf-8-sig');rows=parse_story(source)
    known={r.speaker.casefold():r.speaker for r in rows if r.kind=='dialogue' and (r.review=='confirmed' or r.method in current.PROTECTED) and r.speaker not in current.SPECIAL}
    index=CharacterIndex(rows,known,include_anchors=False);ledger=collect(rows,index,grounded=True)
    def mock(e,m,p,**kw):
        allowed={r['id'] for r in p['context']};out=[]
        for i in p['targets']:
            reading=ledger.get(i)
            if not reading or reading.conflict or len(reading.speaker_candidates)!=1:continue
            actor=reading.speaker_candidates[0]
            for fact in reading.evidence:
                if fact.actor!=actor or fact.role!='speaker' or not fact.pattern.startswith('discourse:'):continue
                for j in (i-1,i+1):
                    if j in allowed and rows[j].kind=='narration' and rows[j].start<=fact.start<fact.end<=rows[j].end:
                        q=source[fact.start:fact.end]
                        if 3<=len(q.strip())<=500 and actor in q:
                            out.append(dict(id=i,speaker=actor,evidence=[dict(id=j,quote=q)]));break
                else:continue
                break
        return {'results':out}
    mods={'K':current}
    if a.baseline:
        with zipfile.ZipFile(a.baseline) as z:
            name=next(n for n in z.namelist() if n.endswith('/src/vnvoice/story_scene_ai.py'))
            module=types.ModuleType('vnvoice._benchmark_j');module.__package__='vnvoice';exec(compile(z.read(name),name,'exec'),module.__dict__);mods['J']=module
    result=dict(characters=len(source),segments=len(rows),source_sha256=hashlib.sha256(source.encode()).hexdigest(),offline_unknown=sum(r.speaker==current.UNKNOWN for r in rows),inference_executed=False,accuracy_measured=False,ram_measured=False,provider='grammar-derived mock, single exact speech-frame citation',runs={})
    for key,mod in mods.items():
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/'evidence.db';t=time.perf_counter();out,stats=mod.scene_review(source,rows,endpoint='x',model='x',budget=2000,probe=False,request=mock,chronological=True,evidence_path=db)
            assert ''.join(x.text for x in out)==source and all(x==y for x,y in zip(rows,out) if x.review=='confirmed')
            result['runs'][key]=dict(stats=stats,seconds=round(time.perf_counter()-t,3),database_bytes=db.stat().st_size,source_preserved=True,changes=[dict(row=i,text=y.text,before=x.speaker,after=y.speaker) for i,(x,y) in enumerate(zip(rows,out)) if x.speaker!=y.speaker])
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    for k,r in result['runs'].items():print(k,r['stats'],'changes',len(r['changes']))
if __name__=='__main__':main()
