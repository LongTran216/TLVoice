import struct
import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.speech_first import transcribe

@pytest.mark.parametrize('cached',[False,True])
@pytest.mark.parametrize('core_nonzero',[False,True])
def test_context_does_not_mask_core_silence(tmp_path,cached,core_nonzero):
    wav=tmp_path/'source.wav'; cache=tmp_path/'cache'
    samples=[0]*16000
    samples[100]=500; samples[15000]=500
    if core_nonzero: samples[8000]=1
    with wave.open(str(wav),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(struct.pack('<16000h',*samples))
    calls=[]
    class Model:
        def transcribe(self,audio,**kw):
            calls.append(len(audio))
            return iter([S(start=.3,end=.7,text='hello',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]),S(language='en')
    args=(Model(),wav,[(0,16000)],'en',{'beam_size':5,'patience':1.}, {})
    if cached: transcribe(*args,checkpoint_folder=cache)
    seen=[]
    transcribe(*args,checkpoint_folder=cache,skip_exact_silence=True,silence_core_bounds={(0,16000):(4000,12000)},chunk_callback=lambda a,b,r:seen.append(r))
    assert len(seen)==1 and len(seen[0])==int(core_nonzero)
    assert len(calls)==int(cached or core_nonzero)
    # Ordinary review still sees its original evidence; a skipped core isn't cached.
    rows,_=transcribe(*args,checkpoint_folder=cache)
    assert len(rows)==1 and len(calls)==1

def test_invalid_core_bounds(tmp_path):
    wav=tmp_path/'source.wav'
    with wave.open(str(wav),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(32000))
    with pytest.raises(ValueError,match='Biên kiểm chứng'):
        transcribe(None,wav,[(0,16000)],'en',{}, {},skip_exact_silence=True,silence_core_bounds={(0,16000):(-1,100)})

@pytest.mark.parametrize('conservative',[False,True])
def test_review_worker_uses_original_cue_bounds(tmp_path,monkeypatch,conservative):
    import shutil
    from vnvoice import region_asr, model_manager, decoded_audio_cache, region_model_cache
    source=tmp_path/'source.wav'
    samples=[0]*48000; samples[12000]=300; samples[35000]=300
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(struct.pack('<48000h',*samples))
    monkeypatch.setattr(model_manager,'inspect_model',lambda *_:dict(ready=True,path=str(tmp_path/'model')))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw:shutil.copyfile(src,dst))
    calls=[]
    class Model:
        def transcribe(self,x,**kw):
            calls.append(len(x))
            return iter([S(start=.4,end=1.2,text='hello',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]),S(language='en')
    import sys
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    monkeypatch.setattr(region_model_cache,'acquire',lambda *a:(Model(),False))
    monkeypatch.setattr(region_model_cache,'touch',lambda:None)
    monkeypatch.setattr(region_model_cache,'reclaim',lambda:None)
    result=region_asr.recognize_cue_regions.__wrapped__(source,[(0,1000,2000)],'en','small',context_bounds={0:(650,2350)},skip_exact_silence=conservative)
    assert result==[(0,'' if conservative else 'hello')]
    assert calls==([] if conservative else [27200])
