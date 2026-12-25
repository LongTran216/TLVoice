import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.speech_first import transcribe
from vnvoice.asr_checkpoint import save_stage, load_stage

@pytest.mark.parametrize('bad', ['overlap','text','probability','outside','valid'])
@pytest.mark.parametrize('cached', [False,True])
def test_native_word_integrity(tmp_path,bad,cached):
    p=tmp_path/'a.wav'; cache=tmp_path/'cache'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*32000)
    words=[S(start=.2,end=.5,word='Xin',probability=.9), S(start=.6,end=.9,word=' chào',probability=.8)]
    if bad=='overlap': words[1].start=.4
    if bad=='text': words[1].word=' khác'
    if bad=='probability': words[1].probability=1.5
    if bad=='outside': words[1].end=1.3
    row=S(start=.1,end=.95,text='Xin chào',words=words)
    calls=[]
    class Model:
        def transcribe(self,audio,**kw):
            calls.append(1); return iter([row]),S(language='vi')
    if cached: save_stage(cache,'speech-0-16000',[row],'vi',2.)
    result,lang=transcribe(Model(),p,[(0,16000)],'vi',{'beam_size':5,'patience':1},{},checkpoint_folder=cache)
    assert lang=='vi' and len(result)==1
    assert (result[0].start,result[0].end,result[0].text)==(.1,.95,'Xin chào')
    assert len(result[0].words)==(2 if bad=='valid' else 0)
    assert len(calls)==(0 if cached else 1)
    if not cached: assert len(load_stage(cache,'speech-0-16000',2.)[0][0].words)==len(result[0].words)
