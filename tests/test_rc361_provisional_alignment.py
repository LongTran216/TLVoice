import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice.independent_gap_review import provisional_bounds, independent_review
from vnvoice import chinese_asr as ca
from test_rc359_independent_gap import Recognizer

@pytest.fixture
def signal():
    x=np.zeros(32000,dtype=np.float32); x[8000:24000]=.1; return x

def test_narrow_with_complete_tokens(signal):
    assert provisional_bounds(S(tokens=['你','好'],timestamps=[.55,1.2]),'你好',signal,1000,3000)==(1380,2620)

@pytest.mark.parametrize('tokens,times', [(['你'],[.55]),(['你','好'],[.55]),(['你','好'],[1.2,.55]),(['你','好'],[.55,float('nan')]),(['你','好'],[.55,2.1]),(['你','好'],[True,1.2]),([],[])])
def test_invalid_metadata_keeps_region(signal,tokens,times):
    assert provisional_bounds(S(tokens=tokens,timestamps=times),'你好',signal,1000,3000)==(1000,3000)

def test_no_trailing_silence_no_invented_end(signal):
    signal[24000:]=.1
    assert provisional_bounds(S(tokens=['你','好'],timestamps=[.55,1.2]),'你好',signal,1000,3000)==(1380,3000)

def test_checkpoint_preserves_provisional_status(signal,tmp_path,monkeypatch):
    p=tmp_path/'audio.wav'; model=tmp_path/'model'; model.mkdir()
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes((signal*32767).astype('<i2').tobytes())
    class R(Recognizer):
        def create_stream(self):
            st=super().create_stream(); st.result.tokens=['你','好']; st.result.timestamps=[.55,1.2]; return st
    m=R(text='你好'); monkeypatch.setattr(ca,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':str(model)},'')); monkeypatch.setattr(ca,'create_recognizer',lambda *a:m)
    for _ in range(2):
        with wave.open(str(p),'rb') as f: out=independent_review(f,[(0,2000)],[],'zh','sensevoice',checkpoint_root=tmp_path/'cache',wav=p)
        assert out.independent_report['approximate']==out.independent_report['refined']==[(380,1620,'你好')]
    assert m.calls==1 and out.independent_report['reused']==1
