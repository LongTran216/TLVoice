import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.asr_recovery import recover_gaps
from vnvoice.adaptive_asr import retry_segments

@pytest.fixture
def pcm(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*160000)
    return p

def row(bad):
    r=S(start=.1,end=.8,text='Xin chào',avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.,words=[S(start=.1,end=.4,word='Xin',probability=.9),S(start=.4,end=.8,word=' chào',probability=.9)])
    if bad=='overlap': r.words[1].start=.3
    if bad=='outside': r.words[1].end=.95
    if bad=='text': r.words[1].word=' khác'
    if bad=='probability': r.words[1].probability=2.
    if bad=='score': r.no_speech_prob=-.1
    return r

@pytest.mark.parametrize('bad',['overlap','outside','text','probability','score','valid'])
@pytest.mark.parametrize('bad_pass',[1,2])
def test_gap_evidence(pcm,bad,bad_pass):
    class Model:
        calls=0
        def transcribe(self,a,**kw):
            self.calls+=1
            return iter([row(bad if self.calls==bad_pass else 'valid')]),None
    m=Model()
    result=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},speech_spans=[(32000,48000)],fraction=.5)
    assert len(result)==(1 if bad=='valid' else 0)
    assert m.calls==(1 if bad!='valid' and bad_pass==1 else 2)

@pytest.mark.parametrize('bad',['outside','valid'])
def test_retry_no_partial_words(pcm,bad):
    old=S(start=2.,end=3.,text='Xin chào',avg_logprob=-1.5,no_speech_prob=.1,compression_ratio=1.,words=[])
    class Model:
        def transcribe(self,a,**kw): return iter([row(bad)]),None
    result=retry_segments(Model(),pcm,[old],'vi',{'beam_size':4},10)
    assert (result[0] is old)==(bad=='outside')
    if bad=='valid': assert len(result[0].words)==2
