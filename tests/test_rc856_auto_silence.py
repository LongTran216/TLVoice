import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.speech_first import transcribe
from vnvoice.asr_checkpoint import save_stage

@pytest.mark.parametrize('cached',[False,True])
def test_auto_language_ignores_silent_checkpoint(tmp_path,cached):
    p=tmp_path/'a.wav'; cache=tmp_path/'cache'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(64000)+b'\x01\x00'*16000)
    if cached: save_stage(cache,'speech-0-32000',[], 'en',3.)
    calls=[]; seen=[]; report={}
    class Model:
        def transcribe(self,audio,**kw):
            calls.append((len(audio),kw['language']))
            return iter([]),S(language='vi')
    rows,lang=transcribe(Model(),p,[(0,32000),(32000,48000)],'auto',{'beam_size':5,'patience':1.},{},checkpoint_folder=cache,skip_exact_silence=True,chunk_callback=lambda a,b,r:seen.append((a,b)),acoustic_report=report)
    assert calls==[(16000,None)] and lang=='vi' and len(seen)==2
    assert report['exact_silence_skipped_samples']==32000

@pytest.mark.parametrize('channels,rate,b',[(2,16000,16000),(1,8000,8000),(1,16000,16001)])
def test_invalid_source_or_bounds(tmp_path,channels,rate,b):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((channels,2,rate,0,'NONE','')); f.writeframes(bytes(rate*channels*2))
    with pytest.raises(ValueError): transcribe(None,p,[(0,b)],'auto',{}, {})

def test_all_silent_auto_remains_unknown(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(32000))
    assert transcribe(None,p,[(0,16000)],'auto',{}, {},skip_exact_silence=True)==([], 'auto')
