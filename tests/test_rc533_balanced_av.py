import numpy as np
import pytest
from vnvoice.visual_speaker_workspace import balanced_intervals, review_intervals
from vnvoice.visual_active_speaker import inspect_asd
from test_rc527_active_speaker import rows


def report(labels):
    return {'rows':[dict(start_ms=i*2000,end_ms=i*2000+1600,label=l,locked=False) for i,l in enumerate(labels)]}


def test_rare_and_blank_roles_covered():
    r=report(['A']*100+['B','']+['A']*100)
    chosen=balanced_intervals(r,3)
    assert (200000,201600) in chosen and (202000,203600) in chosen
    assert len(chosen)==3


def test_round_robin_and_full_budget():
    r=report(['A']*10+['B']*10)
    chosen=balanced_intervals(r,4)
    assert sum(a<20000 for a,b in chosen)==2
    assert chosen==sorted(set(chosen))
    assert balanced_intervals(r,30)==review_intervals(r)


def test_locked_and_overlap():
    r=report(['A','B','C','D']);r['rows'][0]['locked']=True
    r['rows'][2]['start_ms']=3000
    assert balanced_intervals(r)==[(6000,7600)]


@pytest.mark.parametrize('kind',['missing','late','duplicate','bad_crop'])
def test_skip_unusable_competitors(kind):
    r=rows(2)
    if kind=='missing': r[20]['faces'][1]['_asd_crop']=None
    elif kind=='late': r[20]['faces'].pop()
    elif kind=='duplicate': r[20]['faces'][1]['tracklet']=0
    else: r[20]['faces'][1]['_asd_crop']=np.zeros((4,4))
    def forbidden(*args): pytest.fail('wasted inference')
    out=inspect_asd(r,np.ones(25600),0,1600,40,forbidden,24)
    assert out['calls']==0 and out['status']=='incomplete_visual_competitors'


def test_sampling_reports_actual_calls_and_deferrals():
    from vnvoice.visual_speaker_workspace import sampling_summary
    r=report(['A','B','A'])
    chosen=balanced_intervals(r,2)
    visual={'bursts':[dict(start_ms=a,end_ms=b,asd=dict(status=status,calls=calls)) for (a,b),status,calls in zip(chosen,['experimental_scores','budget_deferred'],[2,0])]}
    result=sampling_summary(r,chosen,visual)
    assert result['selected_windows']==2 and result['asd_calls']==2 and result['budget_deferred']==1
    assert result['labels']=={'A':{'eligible':2,'selected':1,'scored':1},'B':{'eligible':1,'selected':1,'scored':0}}
