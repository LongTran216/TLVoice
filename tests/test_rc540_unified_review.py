import copy
import pytest
from vnvoice.unified_av_review import combine
from vnvoice.visual_face_review import review
from test_rc539_face_review import data,unit


def fixture(labels=('A','B'), identities=('X','X'), visual_same=True):
    a,v=data(labels)
    f=review(a,v,lambda ms,box:unit(0 if visual_same else int(ms>=3000)))
    ac=dict(source=a['source'],anchors=[dict(row=i+1,identity=x) for i,x in enumerate(identities)],rows=[],label_audit={},acoustic=dict(reference_banks_complete=True,duplicate_pcm_groups=[],valid_reference_rows=[1,2]))
    return a,ac,f

@pytest.mark.parametrize('labels,ids,same,status',[(('A','B'),('X','X'),True,'joint_split_candidate'),(('A','A'),('X','Y'),False,'joint_merge_candidate'),(('A','B'),('X','Y'),True,'modality_conflict'),(('A','B'),('X','X'),False,'modality_conflict'),(('A','A'),('X','X'),True,'joint_consistency'),(('A','B'),('X','Y'),False,'joint_consistency')])
def test_joint(labels,ids,same,status):
    args=fixture(labels,ids,same); old=copy.deepcopy(args)
    r=combine(*args); assert r['pairs'][0]['status']==status and r['pairs'][0]['locked']
    assert args==old

def test_duplicate_abstain():
    a,ac,f=fixture(); ac['acoustic']['duplicate_pcm_groups']=[[1,2]]
    assert combine(a,ac,f)['pairs'][0]['voice']=='unknown'

def test_incomplete_abstain():
    a,ac,f=fixture(); ac['acoustic']['reference_banks_complete']=False
    assert combine(a,ac,f)['pairs'][0]['voice']=='unknown'

def test_stale_rejected():
    a,ac,f=fixture(); f['comparisons'][0]['labels'][0]='stale'
    with pytest.raises(ValueError): combine(a,ac,f)

def test_audio_only_preserved():
    a,ac,f=fixture(); ac['rows']=[dict(row=2,proposed_identity='X',status='label_agrees',visual_links=[])]
    assert combine(a,ac,f)['audio_only_rows']==[2]
