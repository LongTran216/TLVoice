from types import SimpleNamespace as S
import wave
import pytest
from vnvoice.asr_recovery import gaps, glossary_options, recover_gaps


def test_gaps():
    assert list(gaps([S(start=2,end=3),S(start=2.5,end=4)],6))==[(0.,2),(4,6)]

def test_glossary():
    assert glossary_options('孙悟空，弼马温;孙悟空')=={'hotwords':'孙悟空, 弼马温'}
    with pytest.raises(ValueError): glossary_options('x'*81)

@pytest.mark.parametrize('agree',[True,False])
def test_recovery(tmp_path,agree):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','not compressed')); f.writeframes(b'\x00\x01'*160000)
    class Model:
        calls=0
        def transcribe(self,a,**kw):
            self.calls+=1
            return iter([S(start=.1,end=.8,text='八戒' if agree or self.calls==1 else '悟空',avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.,words=[S(start=.1,end=.8,word='八戒')])]),None
    old=S(start=0,end=2,text='旧')
    out=recover_gaps(Model(),p,[old],'zh',10,{'beam_size':4},gate=lambda a:[(16000,32000)],fraction=.3)
    assert len(out)==(2 if agree else 1)
    if agree: assert out[1].start==pytest.approx(3.1) and out[1].words[0].start==pytest.approx(3.1)

@pytest.mark.parametrize('text,expected',[('八戒',2),('悟空',1)])
def test_independent_verifier(tmp_path,text,expected):
    from vnvoice.asr_recovery import verify_recovered
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(320000))
    a=S(start=0,end=1,text='旧'); b=S(start=3,end=4,text='八戒')
    class Recognizer:
        def create_stream(self): return S(accept_waveform=lambda rate,x:None,result=S(text=text))
        def decode_stream(self,st): pass
    assert len(verify_recovered([a,b],[a],p,Recognizer()))==expected


def test_semantic_boundary():
    from vnvoice.precision_asr import split_word_segments
    a=S(start=0,end=1.1,word='你好。'); b=S(start=1.2,end=2,word='八戒')
    s=S(start=0,end=2,text='你好。八戒',words=[a,b])
    assert [x.text for x in split_word_segments([s])]==['你好。','八戒']
