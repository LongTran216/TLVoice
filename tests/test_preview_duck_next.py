import pytest
import numpy as np
import soundfile as sf
from threading import Event
from vnvoice.preview_duck import narration_envelope, duck_factor


def test_real_wav_duck_and_release(tmp_path):
    path=tmp_path/'voice.wav'
    sr=16000
    sf.write(path,np.concatenate([np.zeros(sr),.4*np.sin(2*np.pi*440*np.arange(sr)/sr),np.zeros(sr)]),sr)
    envelope=narration_envelope(path)
    assert len(envelope[0])==60
    assert duck_factor(envelope,500,1)==1
    assert duck_factor(envelope,1500,1)<.5
    assert duck_factor(envelope,1500,0)==1
    assert duck_factor(envelope,2100,1)<1
    assert duck_factor(envelope,2400,1)==1
    assert duck_factor(envelope,1500,1)<.5  # seek backwards


def test_cancel(tmp_path):
    path=tmp_path/'voice.wav'; sf.write(path,np.zeros(16000),16000)
    token=Event();token.set()
    with pytest.raises(InterruptedError): narration_envelope(path,token)


def test_no_envelope():
    assert duck_factor(None,100,1)==1


def test_reference_block_stats(tmp_path):
    from vnvoice.voice_reference_quality import inspect_reference
    path=tmp_path/'reference.wav'
    sf.write(path,np.r_[np.zeros(8000),np.full(24000,.1)],16000)
    result=inspect_reference(path)
    assert result['dc_offset']==pytest.approx(.075,abs=.001)
    assert result['block_p10_dbfs']==-120
    assert result['block_p90_dbfs']==-20
    assert any('DC' in w for w in result['warnings'])
