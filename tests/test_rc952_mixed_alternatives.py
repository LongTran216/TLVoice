import pytest
from vnvoice.mixed_review import MixedReview, timing_views
from vnvoice.mixed_review_store import save_mixed, restore_mixed
from vnvoice.review_workspace import ReviewRow
from vnvoice.video_tools import Cue
from vnvoice.cue_alignment import TimingProposal
from test_rc668_mixed_store import key


def test_mixed_alternative_roundtrip_and_plan(tmp_path):
    k=key(); r=MixedReview(k)
    cues=[Cue(0,1000,'first'),Cue(2000,3000,'second')]
    r.stage(k,'content',[(0,'fixed')],[ReviewRow(0,1000,'first','fixed')])
    r.stage(k,'addition',[Cue(1100,1500,'old',17,18,False,'A')],[ReviewRow(1100,1500,'—','old',alternative='new')])
    t=[TimingProposal(1,2100,3100)]
    r.stage(k,'timing',t,timing_views(cues,t))
    assert save_mixed(tmp_path,r)
    r=restore_mixed(tmp_path,k,cues,4000)
    assert r.alternatives()=={1:'new'}
    assert r.plan(cues,[0,1,2],duration_ms=4000)[1][1].text=='old'
    groups,result=r.plan(cues,[0,1,2],duration_ms=4000,alternatives=[1])
    assert result[1]==Cue(1100,1500,'new',17,18,False,'A')
    assert groups['addition']==[result[1]]
    assert [c.text for c in result]==['fixed','new','second']
    assert r.proposals()[1].value.text=='old'
    for selected,alts in [([0],[1]),([0,1],[0]),([1],[1,1]),([1],[True])]:
        with pytest.raises(ValueError): r.plan(cues,selected,duration_ms=4000,alternatives=alts)

@pytest.mark.parametrize('cue,row',[
    (Cue(100,500,'old',karaoke=True),ReviewRow(100,500,'—','old',alternative='new')),
    (Cue(100,500,'old'),ReviewRow(100,501,'—','old',alternative='new')),
    (Cue(100,500,'old'),ReviewRow(100,500,'—','stale',alternative='new')),
    (Cue(100,500,'old'),ReviewRow(100,500,'—','old',alternative=r'{\k12}new')),
])
def test_unsafe_alternative(cue,row):
    r=MixedReview('k'); r.stage('k','addition',[cue],[row]); assert r.alternatives()=={}
    with pytest.raises(ValueError): r.plan([], [0],duration_ms=1000,alternatives=[0])


def test_alternative_survives_batch_collection():
    r=MixedReview('k'); r.prepare_recovery([[(100,500,'isolated')],[(600,900,'isolated')]])
    r.finish_recovery_batch('k',0,[Cue(100,500,'old')],[ReviewRow(100,500,'—','old',alternative='new')])
    r.finish_recovery_batch('k',1,[Cue(600,900,'other')],[ReviewRow(600,900,'—','other')])
    assert r.alternatives()=={0:'new'}
    assert [c.text for c in r.plan([], [0,1],duration_ms=1000,alternatives=[0])[1]]==['new','other']


def test_invalid_alternative_on_existing_content_checkpoint(tmp_path):
    k=key(); r=MixedReview(k)
    r.stage(k,'content',[(0,'fixed')],[ReviewRow(0,500,'old','fixed',alternative='other')])
    assert save_mixed(tmp_path,r)
    assert restore_mixed(tmp_path,k,[Cue(0,500,'old')],1000) is None
