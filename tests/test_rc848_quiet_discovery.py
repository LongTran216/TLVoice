import numpy as np
from vnvoice.acoustic_intelligence import quiet_islands, rescue_regions


def tone(amplitude, n=16000):
    return (amplitude*np.sin(2*np.pi*500*np.arange(n)/16000)).astype(np.float32)


def test_mixed_quiet_signal_and_dc_are_distinguished():
    x=np.concatenate([tone(.15),np.full(16000,.005,np.float32),tone(.005),tone(.15)])
    original=x.copy()
    assert quiet_islands(x)==[(32000,48000)]
    np.testing.assert_array_equal(x,original)


def test_loud_dc_is_not_acoustic_contrast():
    x=np.concatenate([np.full(16000,.15,np.float32),tone(.005)])
    assert quiet_islands(x)==[]


def test_offset_quiet_signal_retained():
    x=np.concatenate([tone(.15),tone(.005)+.002,tone(.15)])
    assert quiet_islands(x)==[(16000,32000)]


def test_rescue_passes_only_real_quiet_island_to_gate():
    x=np.concatenate([tone(.15),np.full(16000,.005,np.float32),tone(.005),tone(.15)])
    calls=[]
    def gate(view, threshold):
        calls.append(len(view))
        return [(0,len(view))] if len(view)==16000 else []
    report={}
    spans,count=rescue_regions(x,[],.5,gate,background_report=report)
    assert spans==[(32000,48000)]
    assert count<=3 and report['local_quiet_rescue_calls']==1
    assert calls[0]==16000
