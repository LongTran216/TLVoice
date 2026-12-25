from vnvoice.video_tools import Cue
from vnvoice.dubbing_reflow import reflow
from vnvoice.timing_authority import hybrid_timing,dubbing_timing
from vnvoice.subtitle_dubbing import plan_cue_timing,audit_timeline_conflicts


def test_reflow_reduces_peak_even_when_under_cap():
    cues=[Cue(0,500,'a'),Cue(1000,1600,'b'),Cue(1600,2000,'c')]
    lengths=[400,1500,300]
    new=reflow(cues,lengths,2400)
    plan,end=plan_cue_timing(new,lengths,2400,alignment_mode='adaptive')
    assert max(x[2] for x in plan)<2.0
    assert not audit_timeline_conflicts(cues,plan,end)
    assert all(abs(a.start_ms-b.start_ms)<=350 for a,b in zip(cues,new))
    assert cues[1].start_ms==1000


def test_impossible_stays_unchanged():
    cues=[Cue(0,400,'a')]
    assert reflow(cues,[2000],400)==cues


def test_independent_clocks():
    r=dict(visual_original=[dict(start_ms=100,end_ms=900)],speech_original=[dict(start_ms=300,end_ms=1100)],comparisons=[dict(visual_index=0,speech_indices=[0],exact=True,needs_review=False)])
    result=hybrid_timing(r)['rows'][0]
    assert result['start_delta_ms']==200 and result['status']=='timing_difference'
    assert result['dubbing'] is None
    r['comparisons'][0]['needs_review']=True
    assert hybrid_timing(r)['rows'][0]['acoustic'] is None


def test_no_fake_acoustic_provenance():
    cue=Cue(100,900,'a'); row=dict(start_ms=150,fitted_ms=400)
    assert dubbing_timing(row,cue)['dubbing'] is None
    result=dubbing_timing(row,cue,verified=True)
    assert result['dubbing']['end_ms']==550 and result['acoustic'] is None
