import wave
import struct
from types import SimpleNamespace as S
import pytest
from vnvoice.speech_first import transcribe

@pytest.mark.parametrize('nonzero', [False, True])
def test_cross_review_cache_respects_silence(tmp_path, nonzero):
    wav=tmp_path/'source.wav'; cache=tmp_path/'cache'
    with wave.open(str(wav),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(struct.pack('<h',int(nonzero))+bytes(31998))
    calls=[]
    class Model:
        def transcribe(self,audio,**kw):
            calls.append(len(audio))
            return iter([S(start=.1,end=.8,text='hello',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]),S(language='en')
    args=(Model(),wav,[(0,16000)],'en',{'beam_size':5,'patience':1.}, {})
    rows,_=transcribe(*args,checkpoint_folder=cache)
    assert len(rows)==1
    received=[]
    transcribe(*args,checkpoint_folder=cache,skip_exact_silence=True,chunk_callback=lambda a,b,r:received.append(r))
    assert len(received)==1 and len(received[0])==int(nonzero)
    assert calls==[16000]
    rows,_=transcribe(*args,checkpoint_folder=cache)
    assert len(rows)==1 and calls==[16000]
