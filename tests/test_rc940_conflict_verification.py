import wave
from test_rc937_confidence_conflict import hypothesis
from test_rc356_deep_recall import Model,wav
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from vnvoice.conflict_verification import verify_conflicts
from vnvoice.video_tools import Cue


def test_review_alternate_without_mutating_cue(tmp_path):
    m=Model([[hypothesis(.6,1.1,'甲',.95)]])
    cues=[Cue(1000,1500,'乙')]
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(m,f,{(1000,1500,1000,1500,'乙','甲')},cues,'zh',DecodeBudget(1,2))
    assert r['calls']==1 and r['audio_ms']==1700
    assert r['examples'][0]['status']=='supports_alternative'
    assert cues[0].text=='乙' and not r['independent']
    assert m.calls[0][1]['beam_size']==1


def test_budget_and_stale_conflict(tmp_path):
    m=Model([])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        c={(1000,1500,1000,1500,'乙','甲')}
        assert verify_conflicts(m,f,c,[Cue(1000,1500,'乙')],'zh',DecodeBudget(0,0))['deferred']==1
        assert verify_conflicts(m,f,c,[Cue(1000,1500,'丙')],'zh',DecodeBudget(1,2))['calls']==0
    assert not m.calls


def test_integrated_deep_review(tmp_path):
    m=Model([[hypothesis(.6,1.1,'甲',.5),hypothesis(.6,1.1,'乙',.96)], [hypothesis(.6,1.1,'甲',.95)]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1},mode='deep',budget=DecodeBudget(2,4))
    assert len(m.calls)==2 and out[0].text=='乙'
    assert out.deep_report['conflict_verification']['examples'][0]['status']=='supports_alternative'
    assert out.deep_report['content_overlap_audit']['review_required']
    assert out.deep_report['calls']==2


def test_shifted_alternative_and_ambiguous_result(tmp_path):
    conflicts={(1000,1500,1100,1600,'甲','乙')}
    cues=[Cue(1000,1500,'甲')]
    for rows,status in [([hypothesis(.7,1.2,'乙',.95)],'supports_alternative'),([hypothesis(.6,1.1,'甲',.95),hypothesis(.7,1.2,'乙',.95)],'inconclusive')]:
        with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
            r=verify_conflicts(Model([rows]),f,conflicts,cues,'zh',DecodeBudget(1,3))
        assert r['examples'][0]['status']==status


def test_optional_decode_failure_preserves_result(tmp_path):
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(Model([]),f,{(1000,1500,1000,1500,'乙','甲')},[Cue(1000,1500,'乙')],'zh',DecodeBudget(1,2))
    assert r['calls']==1 and r['examples'][0]['status']=='decode_error'
