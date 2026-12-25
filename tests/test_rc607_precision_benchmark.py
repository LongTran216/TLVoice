import pytest
from vnvoice import tts_precision_benchmark as b

@pytest.mark.parametrize('features,expected',[({'AVX512VNNI':True},True),({'AVXVNNI':True},True),({'AVX2':True},False),({},False),({'AVX512VNNI':False},False)])
def test_gate(features,expected):
    assert b.vnni_support(features) is expected

def test_sdk_gate(monkeypatch):
    monkeypatch.setattr(b,'version',lambda _: '3.8.5')
    monkeypatch.setattr(b,'vnni_support',lambda:False)
    with pytest.raises(RuntimeError,match='VNNI'):
        b.ComparisonEngine('int8')

def test_compare():
    def report(s, threads=4, loads=0):
        return {'rows':[dict(repeat=0,case=0,threads=threads,loads=loads,seconds=s,rtf=s/2)],'median_rtf':s/2}
    r=b.compare(report(2),report(1))
    assert r['speed_ratio']==2 and not r['quality_approved'] and not r['production_changed']
    assert not b.compare(report(2),report(1,2))['comparable']
    assert not b.compare(report(2),report(1,loads=1))['comparable']

def test_audio_stats(tmp_path):
    import soundfile as sf
    import numpy as np
    p=tmp_path/'x.wav';sf.write(p,np.array([0,.5,-.5,0]*1000),8000)
    r=b.audio_stats(p)
    assert r['quiet_fraction']==.5 and r['audio_seconds']==.5 and r['clipped_fraction']==0

def test_explicit_precision_isolated(monkeypatch):
    import types, sys
    from vnvoice.engine import VieNeuEngine
    calls=[]
    monkeypatch.setitem(sys.modules,'vieneu',types.SimpleNamespace(Vieneu=lambda **kw: calls.append(kw)))
    monkeypatch.setattr(b,'version',lambda _: '3.8.5')
    monkeypatch.setattr(b,'vnni_support',lambda:True)
    b.ComparisonEngine('int8')._create_sdk(4)
    VieNeuEngine(use_calibration=False)._create_sdk(4)
    assert calls[0]==dict(mode='v3turbo',backend='onnx',device='cpu',threads=4,precision='int8')
    assert calls[1]==dict(backend='onnx',device='cpu',threads=4)
