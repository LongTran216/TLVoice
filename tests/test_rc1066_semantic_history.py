from vnvoice.story_scene_ai import scene_review, validated
from vnvoice.story_disk_evidence import DiskEvidence
from vnvoice.story_reader_author import collect
from vnvoice.story_unified import CharacterIndex
from test_rc1066_cognitive_scene import build


def test_history_scoped_and_not_future(tmp_path):
    rows=build([('narration','An Nhiên nói: '),('dialogue','“Đi.”'),('narration','Bạch Vân đứng đó.'),('dialogue','“Về.”')])
    source=''.join(r.text for r in rows);store=DiskEvidence(tmp_path/'memory.db',source,rows,{})
    store.reset_hypotheses()
    assert store.record_agreement(rows,1,0,'An Nhiên',[(0,'An Nhiên nói:')])
    assert store.hypothesis_hints(3,0,['An Nhiên'],before_offset=rows[3].start)[0]['status']=='unconfirmed_agreement'
    assert not store.hypothesis_hints(3,1,['An Nhiên'],before_offset=rows[3].start)
    assert not store.hypothesis_hints(1,0,['An Nhiên'],before_offset=rows[1].start)
    assert not store.hypothesis_hints(3,0,['Bạch Vân'],before_offset=rows[3].start)
    assert store.record_agreement(rows,1,0,'An Nhiên',[(2,'Bạch Vân đứng đó.')])
    assert not store.hypothesis_hints(3,0,['An Nhiên'],before_offset=rows[2].start)
    store.reset_hypotheses(); assert not store.hypothesis_hints(3,0,['An Nhiên'],before_offset=rows[3].start)


def test_chronological_hints_only_reader(tmp_path):
    rows=build([('narration','An Nhiên nhìn Bạch Vân. '),('narration','An Nhiên đứng đó. '),('dialogue','“Đi.”'),('narration',' An Nhiên đứng đó. '),('dialogue','“Về.”'),('narration',' An Nhiên nhìn Bạch Vân.')]);source=''.join(r.text for r in rows);seen=[]
    def request(e,m,p,**kw):
        seen.append((p,kw['verify']))
        return {'results':[{'id':i,'speaker':'An Nhiên','evidence':[{'id':0,'quote':'An Nhiên nhìn Bạch Vân.'},{'id':1,'quote':'An Nhiên đứng đó.'}]} for i in p['targets']]}
    out,stats=scene_review(source,rows,endpoint='x',model='x',probe=False,request=request,batch_size=1,chronological=True,evidence_path=tmp_path/'memory.db')
    assert stats['semantic_hypotheses_saved']==2
    assert stats['semantic_memory_groups']==1
    assert any(p.get('prior_hypotheses') for p,v in seen if not v)
    assert all('prior_hypotheses' not in p for p,v in seen if v)
    assert out[2].review=='suggested' and out[4].review=='suggested'


def test_grounded_direct_citation_requires_frame():
    rows=build([('narration','An Nhiên ngăn Bạch Vân lại, cười nhạt một tiếng, nói: '),('dialogue','“Không được.”')]);idx=CharacterIndex(rows,{'an nhiên':'An Nhiên','bạch vân':'Bạch Vân'},include_anchors=False);ledger=collect(rows,idx,grounded=True)
    p={'context':[{'id':i,'kind':r.kind,'text':r.text} for i,r in enumerate(rows)],'targets':[1],'candidates':['An Nhiên','Bạch Vân']}
    def answer(name,q):return {'results':[{'id':1,'speaker':name,'evidence':[{'id':0,'quote':q}]}]}
    assert validated(answer('An Nhiên',rows[0].text.strip()),p,rows,idx,ledger)
    assert not validated(answer('Bạch Vân',rows[0].text.strip()),p,rows,idx,ledger)
    assert not validated(answer('An Nhiên','An Nhiên'),p,rows,idx,ledger)


def test_resume_replays_memory_deterministically(tmp_path):
    rows=build([('narration','An Nhiên nhìn Bạch Vân. '),('narration','An Nhiên đứng đó. '),('dialogue','“Đi.”'),('narration',' An Nhiên đứng đó. '),('dialogue','“Về.”')]);source=''.join(r.text for r in rows)
    def request(e,m,p,**kw):
        return {'results':[{'id':i,'speaker':'An Nhiên','evidence':[{'id':0,'quote':'An Nhiên nhìn Bạch Vân.'},{'id':1,'quote':'An Nhiên đứng đó.'}]} for i in p['targets']]}
    kw=dict(endpoint='x',model='x',probe=False,request=request,batch_size=1,chronological=True,evidence_path=tmp_path/'memory.db',checkpoint=tmp_path/'checkpoint.db',cache_identity='test')
    _,s=scene_review(source,rows,budget=2,**kw);assert s['completed_targets']==1
    out,s=scene_review(source,rows,budget=2,**kw);assert s['cached_calls']==2 and s['calls']==2 and s['semantic_memory_groups']==1
    out2,s2=scene_review(source,rows,budget=0,**kw);assert out==out2 and s2['cached_calls']==4 and s2['semantic_memory_groups']==1
