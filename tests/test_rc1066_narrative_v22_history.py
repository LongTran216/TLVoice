from vnvoice.story_narrative_v2 import review,validate
from vnvoice.story_disk_evidence import DiskEvidence
from test_rc1066_cognitive_scene import build


def fixture():
    return build([('narration','An Nhiên nhìn Bạch Vân. '),('narration','An Nhiên đứng đó. '),('dialogue','“Đi.”'),('narration',' An Nhiên đứng đó. '),('dialogue','“Về.”'),('narration',' An Nhiên nhìn Bạch Vân.')])


def run(rows,provider,**kw):
    return review(''.join(r.text for r in rows),rows,endpoint='x',model='x',probe=False,request=provider,batch_size=1,**kw)


def answer(e,m,p,verify=False):
    return {'results':[dict(id=i,speaker='An Nhiên',evidence=[dict(id=0,quote='An Nhiên nhìn Bạch Vân.'),dict(id=i-1,quote='An Nhiên đứng đó.')]) for i in p['targets']]}


def test_history_reader_only_and_exact_source(tmp_path):
    r=fixture();seen=[]
    def provider(e,m,p,verify=False):
        seen.append((p,verify));return answer(e,m,p,verify)
    out,s=run(r,provider,evidence_path=tmp_path/'mem.db')
    assert s['semantic_hypotheses_saved']==2 and s['semantic_memory_groups']==1
    source=''.join(x.text for x in r)
    histories=[x for p,v in seen if not v for x in p.get('prior_hypotheses',[])]
    assert len(histories)==1 and histories[0]['status']=='unconfirmed_agreement'
    assert all(source[c['start']:c['end']]==c['quote'] and c['end']<=r[4].start for c in histories[0]['citations'])
    assert all('prior_hypotheses' not in p for p,v in seen if v)
    assert out[2].speaker==out[4].speaker=='An Nhiên'


def test_resume_rebuilds_history(tmp_path):
    r=fixture();kw=dict(evidence_path=tmp_path/'mem.db',checkpoint=tmp_path/'ck.db',cache_identity='test')
    _,s=run(r,answer,budget=2,**kw);assert s['completed_targets']==1
    out,s=run(r,answer,budget=2,**kw);assert s['calls']==2 and s['cached_calls']==2 and s['semantic_memory_groups']==1
    again,s=run(r,answer,budget=0,**kw);assert out==again and s['cached_calls']==4


def test_history_disabled(tmp_path):
    r=fixture();out,s=run(r,answer,evidence_path=tmp_path/'mem.db',semantic_history=False)
    assert s['semantic_hypotheses_saved']==s['semantic_memory_groups']==0 and s['verified_agreements']==2


def test_recent_history_without_name_bounded(tmp_path):
    r=fixture();store=DiskEvidence(tmp_path/'mem.db',''.join(x.text for x in r),r,{});store.reset_hypotheses()
    assert store.record_agreement(r,2,0,'An Nhiên',[(0,'An Nhiên nhìn Bạch Vân.')])
    assert store.hypothesis_hints(4,0,[],before_offset=r[4].start,allow_recent=True)
    assert not store.hypothesis_hints(40,0,[],before_offset=r[4].start,allow_recent=True)
    assert not store.hypothesis_hints(4,1,[],before_offset=r[4].start,allow_recent=True)
    assert not store.hypothesis_hints(4,0,[],before_offset=r[4].start)


def test_two_valid_disagree_retract_prior(tmp_path):
    r=fixture();r[2].speaker='An Nhiên';r[2].method='rule';r[2].review='suggested'
    def provider(e,m,p,verify=False):
        return {'results':[dict(id=i,speaker='Bạch Vân' if verify else 'An Nhiên',evidence=[dict(id=0,quote='An Nhiên nhìn Bạch Vân.'),dict(id=i-1,quote='An Nhiên đứng đó.')]) for i in p['targets']]}
    out,s=run(r,provider,evidence_path=tmp_path/'mem.db')
    assert s['disputed_prior_roles']==1 and out[2].speaker=='Chưa xác định' and out[2].review=='pending'
    assert out[2].method=='semantic-narrative-conflict' and s['semantic_hypotheses_saved']==0
    assert s['diagnostics'][0]['previous']=='An Nhiên' and r[2].speaker=='An Nhiên'


def test_history_never_accepted_as_local_citation():
    r=fixture();p={'context':[dict(id=3,kind='narration',type='narration',text=r[3].text)],'targets':[4], 'prior_hypotheses':[dict(actor='An Nhiên',citations=[dict(row=0,quote='An Nhiên nhìn Bạch Vân.')])]}
    assert not validate({'results':[dict(id=4,speaker='An Nhiên',evidence=[dict(id=0,quote='An Nhiên nhìn Bạch Vân.')])]},p,r,'hash')[0]


def test_remote_citation_cannot_override_local_scope(tmp_path):
    r=fixture()
    def remote(e,m,p,verify=False):
        return {'results':[dict(id=i,speaker='An Nhiên',evidence=[dict(id=0,quote='An Nhiên nhìn Bạch Vân.')]) for i in p['targets']]}
    out,s=run(r,remote,evidence_path=tmp_path/'mem.db')
    assert s['verified_agreements']==s['semantic_hypotheses_saved']==0
    assert all(d['reader']=='no_local_ownership_witness' for d in s['diagnostics'])
    assert out[2].speaker==out[4].speaker=='Chưa xác định'
