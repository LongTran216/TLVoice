from dataclasses import asdict
import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_recovery import apply_recovery
from vnvoice.recovery_alignment import align_candidates

def candidate(cues, **kw):
    return dict(start_ms=0,end_ms=4000,text='recovered',output_index=0,original=asdict(cues[0]),original_group=list(map(asdict,cues)),accepted=True,**kw)

def test_nested_group_keeps_outer_end():
    cues=[Cue(500,3500,'a'),Cue(1000,2000,'b')]
    out,_=apply_recovery(cues,dict(recovery_candidates=[candidate(cues)]),[0])
    assert [(c.start_ms,c.end_ms) for c in out]==[(500,3500)]

def test_ctc_cannot_shrink_nested_group(tmp_path):
    import numpy as np
    import soundfile as sf
    wav=tmp_path/'a.wav';sf.write(wav,np.zeros(64000),16000)
    cues=[Cue(500,3500,'a'),Cue(1000,2000,'b')]
    p=candidate(cues)
    assert align_candidates([p],wav,lambda *_:(500,2500))[0]['timing_status']=='original_asr'
    with pytest.raises(ValueError,match='bao phủ'):
        apply_recovery(cues,dict(recovery_candidates=[dict(p,timing_status='ctc_supported',aligned_start_ms=500,aligned_end_ms=2500)]),[0])

def test_insert_then_ctc_overlap_is_rejected():
    cues=[Cue(2000,3000,'a')]
    insert=dict(start_ms=500,end_ms=1500,text='new',output_index=None,original=None,accepted=True)
    p=candidate(cues,timing_status='ctc_supported',aligned_start_ms=1000,aligned_end_ms=3000)
    for plans in ([insert,p],[p,insert]):
        with pytest.raises(ValueError,match='chồng'):
            apply_recovery(cues,dict(recovery_candidates=plans),[0,1])
    assert cues==[Cue(2000,3000,'a')]

def test_duplicate_ownership_even_if_text_unchanged():
    cues=[Cue(500,1500,'recovered')];p=candidate(cues)
    with pytest.raises(ValueError): apply_recovery(cues,dict(recovery_candidates=[p,p]),[0,1])

@pytest.mark.parametrize('a',[-1,0.5,True])
def test_invalid_timestamp(a):
    p=dict(start_ms=a,end_ms=1000,text='new',output_index=None,original=None,accepted=True)
    with pytest.raises(ValueError): apply_recovery([],dict(recovery_candidates=[p]),[0])

@pytest.mark.parametrize('index',[-1,0.5,True,4])
def test_invalid_output_index(index):
    cues=[Cue(500,1500,'a')];p=candidate(cues);p['output_index']=index
    with pytest.raises(ValueError): apply_recovery(cues,dict(recovery_candidates=[p]),[0])
