from dataclasses import replace
from vnvoice.video_tools import Cue
from vnvoice.acoustic_acceptance import gap_triage,timing_snapshot,timing_evidence,acoustic_report
from vnvoice.subtitle_evidence_store import EPOCH


def test_gap_partition_conserves_all_regions():
    cues=[Cue(1000,2000,'a'),Cue(6000,7000,'b')]
    gaps=[(800,1000),(2000,4000),(4500,5000),(7000,7200)]
    result=gap_triage(gaps,cues)
    assert result['edge']==2 and result['isolated']==2
    assert result['edge_ms']+result['isolated_ms']==2900
    assert gap_triage(gaps,cues,music=True)['audio_only']==4
    assert gap_triage(None,cues) is None


def test_snapshot_invalidates_settings_and_context():
    scope=('source',('sig',),('small','vi',5,True),'','dialogue','model',123,EPOCH)
    cues=[Cue(1000,2000,'a')]
    def key(s=scope,c=cues,l=(),sp=((1000,2000),),sens='normal',link=None):
        return timing_snapshot(s,c,l,sp,sens,link)
    base=key()
    assert base and base==key()
    for changed in (key(c=[replace(cues[0],text='b')]),key(l={0}),key(sp=()),key(sens='high'),key(link='other'),key(s=scope[:5]+('model2',)+scope[6:])):
        assert changed!=base
    assert key(s=scope[:5]+(None,)+scope[6:]) is None


def test_report_never_reuses_stale_evidence():
    evidence=timing_evidence('snapshot',[object()],{'unchanged':2,'no_evidence':3},0.12)
    assert '2 gần đúng' in acoustic_report([],[],False,evidence,'snapshot')
    assert 'chưa có kết quả' in acoustic_report([],[],False,evidence,'other')
    assert 'chưa có kết quả' in acoustic_report([],[],False,evidence,None)
    assert 'chưa phân biệt' in acoustic_report([(0,100)],[],True,None,None)
    assert timing_evidence(None,[],{},0) is None


def test_many_gaps_partition():
    cues=[Cue(i*2000,i*2000+1000,'a') for i in range(10000)]
    gaps=[(i*2000+1000,i*2000+1150) for i in range(10000)]
    result=gap_triage(gaps,cues)
    assert result['edge']==10000 and result['edge_ms']==1500000
