from unittest.mock import Mock
from types import SimpleNamespace
from vnvoice.recovery_evidence import SpectralRecoveryEvidence
from vnvoice.recovery_policy import rank_evidence_groups

def test_repeat_exact_ranges_reuses_read_and_profile(monkeypatch):
    import vnvoice.dialogue_recovery as dr
    import vnvoice.background_intelligence as bi
    read=Mock(return_value=None); profile=Mock(return_value={'kind':'stable_spectrum'})
    monkeypatch.setattr(dr,'_pcm',read); monkeypatch.setattr(bi,'profile',profile)
    stream=SimpleNamespace(_vnvoice_spectral_evidence=SpectralRecoveryEvidence())
    groups=[(0,2000,[(500,1500)]),(3000,5000,[(3500,4500)])]
    assert rank_evidence_groups(groups,stream)==rank_evidence_groups(groups,stream,music=True)
    assert read.call_count==profile.call_count==2
    assert stream._vnvoice_spectral_evidence.report()==dict(hits=2,scans=2,bytes_avoided=64000,entries=2)

def test_exact_only_bounded_copy_and_isolation():
    read=Mock(); profile=Mock(return_value={'kind':'unknown'})
    e=SpectralRecoveryEvidence(1); s=object()
    a=e.profile(s,0,16,read,profile); a['kind']='wrong'
    assert e.profile(s,0,16,read,profile)['kind']=='unknown'
    e.profile(s,0,15,read,profile); e.profile(s,0,16,read,profile)
    SpectralRecoveryEvidence().profile(object(),0,16,read,profile)
    assert read.call_count==4 and len(e.entries)==1

def test_failure_not_cached():
    import pytest
    e=SpectralRecoveryEvidence(); read=Mock(side_effect=ValueError('truncated'))
    with pytest.raises(ValueError): e.profile(None,0,16,read,Mock())
    assert e.report()==dict(hits=0,scans=0,bytes_avoided=0,entries=0)

def test_fullscreen_rejects_audio_and_busy():
    from test_rc879_workspace_state import method
    run=method('fullscreen_preview')
    for available,mode in [(False,0),(True,1)]:
        obj=SimpleNamespace(preview_available=lambda:available,preview_mode=Mock(),_preview_path='video.mp4',_preview_screen=Mock())
        obj.preview_mode.currentIndex.return_value=mode
        run(obj)
        assert not hasattr(obj,'_fullscreen_dialog')
