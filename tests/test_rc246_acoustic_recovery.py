import wave
import numpy as np
from vnvoice.acoustic_intelligence import describe, recovery_view
from vnvoice.dialogue_recovery import scan_gaps_pcm
from vnvoice.video_tools import Cue


def tone(freq, amplitude, n=16000):
    return (amplitude*np.sin(2*np.pi*freq*np.arange(n)/16000)).astype(np.float32)


def test_quiet_original_gain_preserves_wave_shape():
    x=tone(500,.008); before=x.copy()
    y,route=recovery_view(x)
    assert route=='original_gain'
    np.testing.assert_allclose(y,x*3,atol=1e-7)
    np.testing.assert_array_equal(x,before)


def test_low_frequency_dominance_routes_to_band():
    x=tone(25,.1)+tone(500,.01)
    y,route=recovery_view(x)
    assert route=='speech_band' and len(y)==len(x)
    assert np.std(y)<np.std(x)


def test_invalid_and_silence():
    assert recovery_view(np.zeros(1000))[1]=='unusable'
    assert recovery_view(np.array([np.nan]))[1]=='unusable'
    assert describe(np.zeros((2,320)))['kind']=='unknown'


def test_tail_counts_and_clipping_precedes_quiet():
    x=np.concatenate([np.zeros(320),np.ones(100)*.1])
    assert describe(x)['peak_db']>-30
    x=np.zeros(32000);x[-200:]=1
    assert describe(x)['kind']=='clipped'


def test_provenance_and_no_extra_vad_calls(tmp_path):
    p=tmp_path/'sample.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes((tone(500,.008,48000)*32768).astype('<i2').tobytes())
    calls=[]
    def gate(x,threshold):
        calls.append(threshold)
        return [(0,8000)] if threshold==.35 else [(0,len(x))]
    out=scan_gaps_pcm(p,[Cue(0,1000,'old')],gate=gate)
    assert out['primary_vad_spans']==[(16000,24000)]
    assert out['alternate_vad_spans']==[(24000,48000)]
    assert out['speech_spans']==[(16000,48000)]
    assert out['acoustic_routes']=={'original_gain':1}
    assert calls==[.35,.25]


def test_local_gain_recovers_sustained_quiet_without_clipping():
    from vnvoice.acoustic_intelligence import local_quiet_gain
    x=np.concatenate([tone(500,.5,16000),tone(500,.01,24000),np.zeros(8000,dtype=np.float32)])
    before=x.copy(); y=local_quiet_gain(x)
    assert len(y)==len(x) and np.max(np.abs(y))<=1
    assert np.max(np.abs(y[24000:32000]))>1.9*np.max(np.abs(x[24000:32000]))
    np.testing.assert_array_equal(y[:12000],x[:12000])
    assert not np.any(y[-8000:])
    np.testing.assert_array_equal(x,before)
    assert local_quiet_gain(np.zeros(16000,dtype=np.float32)).sum()==0


def test_local_gain_ignores_isolated_quiet_block():
    from vnvoice.acoustic_intelligence import local_quiet_gain
    x=np.concatenate([tone(500,.5,8000),tone(500,.01,4000),tone(500,.5,8000)])
    assert local_quiet_gain(x) is x
