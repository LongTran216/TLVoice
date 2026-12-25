import numpy as np
from vnvoice.speaker_signal_quality import signal_quality
from vnvoice.speaker_acoustic_fusion import propose
from test_rc482_acoustic_fusion import fixture

def test_dc_rejected():
    assert signal_quality(np.full(16000,.1))['reason']=='low_ac_energy'

def test_clipping():
    assert signal_quality(np.ones(16000))['reason']=='clipping'

def test_sparse():
    x=np.zeros(16000); x[:640]=.4*np.sin(np.arange(640)*.1)
    assert signal_quality(x)['reason']=='sparse_signal'

def test_valid_signal():
    assert signal_quality(.03*np.sin(np.arange(16000)*.1))['usable']

def test_fusion_rejects_dc_before_embedding():
    f=fixture(); r=propose(*f[:3],lambda a,b:np.full((b-a)*16,.1),f[4]); assert r['calls']==0 and r['results'][0]['identity'] is None
    assert r['signal_quality'][1]['reason']=='low_ac_energy'
