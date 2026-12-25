import wave
import numpy as np
from vnvoice.recovery_policy import PaddingEvidence, DecodeBudget, fit_silent_padding


def test_repeated_budget_changes_reuse_exact_edges(tmp_path):
    p=tmp_path/'a.wav'
    audio=np.zeros(48000,dtype='<i2'); audio[16000:24000]=1200
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(audio.tobytes())
    with wave.open(str(p),'rb') as f:
        evidence=PaddingEvidence(f)
        for seconds in (1.3,1.4,1.2,1.3):
            expected=fit_silent_padding(f,400,2100,(1000,1500),DecodeBudget(1,seconds))
            actual=fit_silent_padding(f,400,2100,(1000,1500),DecodeBudget(1,seconds),evidence=evidence)
            assert actual==expected
        assert evidence.reads==2
        assert evidence.hits==6


def test_stream_identity_and_bounded_cache(tmp_path):
    paths=[tmp_path/'a.wav',tmp_path/'b.wav']
    for i,p in enumerate(paths):
        audio=np.zeros(48000,dtype='<i2'); audio[16000:24000]=1200
        if i: audio[6400:11200]=1
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(audio.tobytes())
    with wave.open(str(paths[0]),'rb') as a, wave.open(str(paths[1]),'rb') as b:
        evidence=PaddingEvidence(a,limit=1)
        assert fit_silent_padding(a,400,2100,(1000,1500),DecodeBudget(1,1.3),evidence=evidence)==(600,1900)
        assert len(evidence.entries)==1
        assert fit_silent_padding(b,400,2100,(1000,1500),DecodeBudget(1,1.3),evidence=evidence) is None
        assert evidence.reads==2
