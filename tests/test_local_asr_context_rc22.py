import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.chinese_asr import decode_wav, resolve_gap_verifier, create_recognizer

def test_english_paraformer():
    assert resolve_gap_verifier('paraformer-zh','en',inspect=lambda n:{'ready':True})[0]=='paraformer-zh'
    assert resolve_gap_verifier('paraformer-zh','vi')[0]=='none'
    with pytest.raises(ValueError): create_recognizer('unknown','zh','.')

def test_empty_retry_bounded(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(32000))
    lengths=[]
    class R:
        def create_stream(self): return S(accept_waveform=lambda rate,a:lengths.append(len(a)),result=S(text=''))
        def decode_stream(self,s): s.result.text='' if len(lengths)==1 else '你好'
    out=decode_wav(p,R(),lambda x:[(4000,6000),(6500,9000)])
    assert lengths==[2000,5700,2500]
    assert [(c.start_ms,c.end_ms) for c in out]==[(250,375),(406,562)]
