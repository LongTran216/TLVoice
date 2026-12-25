from test_rc547_av_resolution import fixture
from vnvoice.unified_av_resolution import audition_intervals, proposals, resolve
import pytest

def test_verified_reference_and_original():
    a,b,c=fixture()
    assert proposals(a,b)['results'][0]['reference_rows']==[1]
    assert audition_intervals(a,b,2)==((2,2000,3600),(1,0,1600))
    assert resolve(a,b,[2],c,[],{})==[(1,'A')]

@pytest.mark.parametrize('row',[1,3,0,True,None])
def test_no_unapproved_clip(row):
    a,b,c=fixture(); assert audition_intervals(a,b,row)==()

@pytest.mark.parametrize('case',['duplicate','conflict','overlap','invalid_time','locked'])
def test_no_unsafe_reference(case):
    a,b,c=fixture()
    if case=='duplicate': b['pairs'].append(dict(b['pairs'][0]))
    elif case=='conflict': b['pairs'].append(dict(rows=[2,3],status='modality_conflict'))
    elif case=='overlap': a['rows'][1]['start_ms']=1000
    elif case=='invalid_time': a['rows'][0]['start_ms']=-1
    else: a['rows'][1]['locked']=True
    assert audition_intervals(a,b,2)==()
