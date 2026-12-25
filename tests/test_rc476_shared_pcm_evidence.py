import wave
import numpy as np
import pytest
from vnvoice.recovery_evidence import PCMRecoveryEvidence
from vnvoice.deep_gap_recovery import has_pcm_signal
from test_rc342_acoustic_planning import write


def test_containment_direction():
    e=PCMRecoveryEvidence()
    e.remember(10,20,False,20)
    assert e.lookup(12,18) is False
    assert e.lookup(0,30) is None
    e.remember(30,40,True,20)
    assert e.lookup(25,45) is True
    assert e.lookup(32,38) is None


def test_shared_scan_and_cancellation(tmp_path):
    p=write(tmp_path/'x.wav',np.zeros(16000,dtype=np.int16))
    with wave.open(str(p),'rb') as f:
        e=f._vnvoice_recovery_evidence=PCMRecoveryEvidence()
        assert not has_pcm_signal(f,0,16000)
        assert not has_pcm_signal(f,100,8000)
        assert e.report()==dict(hits=1,scans=1,bytes_read=32000,entries=1)
        from threading import Event
        stop=Event(); stop.set()
        with pytest.raises(InterruptedError): has_pcm_signal(f,100,8000,stop)


def test_positive_not_propagated_to_subset(tmp_path):
    audio=np.zeros(16000,dtype=np.int16);audio[1]=1
    p=write(tmp_path/'x.wav',audio)
    with wave.open(str(p),'rb') as f:
        f._vnvoice_recovery_evidence=PCMRecoveryEvidence()
        assert has_pcm_signal(f,0,16000)
        assert not has_pcm_signal(f,100,8000)


def test_limit():
    e=PCMRecoveryEvidence(2)
    for i in range(3): e.remember(i*10,i*10+1,True,2)
    assert len(e.ranges)==2 and e.lookup(0,1) is None


def test_packed_and_deep_share_evidence(tmp_path):
    from vnvoice.gap_batch_asr import recognize_packed
    from vnvoice.deep_gap_recovery import recover_residual
    from vnvoice.recovery_policy import DecodeBudget
    from test_rc475_budget_salvage import Empty
    p=write(tmp_path/'x.wav',np.zeros(16000,dtype=np.int16))
    opts=dict(beam_size=3,patience=1)
    m=Empty()
    with wave.open(str(p),'rb') as f:
        e=f._vnvoice_recovery_evidence=PCMRecoveryEvidence()
        out=recognize_packed(m,f,[(0,1000)],'zh',opts,retry=False,budget=DecodeBudget(1,2))
        out=recover_residual(m,f,[(0,1000)],out,'zh',opts,mode='balanced',budget=DecodeBudget(1,2))
        assert not m.lengths and not out
        assert e.report()==dict(hits=1,scans=1,bytes_read=32000,entries=1)
