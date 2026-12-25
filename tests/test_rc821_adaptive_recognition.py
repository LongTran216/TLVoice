from types import SimpleNamespace as S
import pytest
from vnvoice.cue_review_context import core_text


def word(a,b,t): return S(start=a,end=b,word=t)
def row(a,b,t,words=()): return S(start=a,end=b,text=t,words=words)

@pytest.mark.parametrize('words', [
    [word(1.1,1.6,'hello'),word(1.5,1.8,' world')],
    [word(1.1,1.5,'hello')],
    [word(1.5,1.8,'hello'),word(1.1,1.4,' world')],
    [word(float('nan'),1.4,'hello'),word(1.5,1.8,' world')],
])
def test_contained_segment_with_invalid_tokens(words):
    assert core_text([row(1.1,1.9,'hello world',words)],1000,2000)==''


def test_valid_tokens_and_no_tokens():
    assert core_text([row(1.1,1.9,'hello world',[word(1.1,1.4,'hello'),word(1.5,1.8,' world')])],1000,2000)=='hello world'
    assert core_text([row(1.1,1.9,'hello world')],1000,2000)=='hello world'


def test_nonfinite_segment_cannot_be_ignored():
    assert core_text([row(1.1,1.9,'hello'),row(float('nan'),.5,'bad')],1000,2000)==''

@pytest.mark.parametrize('bad', ['duplicate','foreign'])
def test_invalid_callback_fails_before_pruning(tmp_path,monkeypatch,bad):
    import wave, shutil
    from vnvoice import region_asr,model_manager,decoded_audio_cache
    source=tmp_path/'source.wav'
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16000*2*4))
    monkeypatch.setattr(model_manager,'inspect_model',lambda *_:dict(ready=True,path=str(tmp_path/'model')))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw:shutil.copyfile(src,dst))
    from unittest.mock import Mock
    prune=Mock(); monkeypatch.setattr(region_asr,'prune',prune)
    def invalid(*args,**kw):
        cb=kw['chunk_callback']; cb(0,16000,[])
        cb(0,16000,[]) if bad=='duplicate' else cb(100,200,[])
    monkeypatch.setattr(region_asr,'transcribe',invalid)
    with pytest.raises(RuntimeError,match='trùng hoặc sai vùng'):
        region_asr.recognize_cue_regions.__wrapped__(source,[(0,0,1000),(1,2000,3000)],'en','small')
    prune.assert_not_called()


def test_exact_silence_skips_only_zero_windows(tmp_path,monkeypatch):
    import wave, struct
    from vnvoice.speech_first import transcribe
    from vnvoice import asr_checkpoint
    from unittest.mock import Mock
    p=tmp_path/'test.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(bytes(32000)+struct.pack('<h',1)+bytes(31998))
    calls=[]; callbacks=[]
    class Model:
        def transcribe(self,audio,**kw):
            calls.append(len(audio)); return iter([]), S(language='en')
    save=Mock(); monkeypatch.setattr(asr_checkpoint,'save_stage',save)
    opts={'beam_size':5,'patience':1.0}
    transcribe(Model(),p,[(0,16000),(16000,32000)],'en',opts,{},chunk_callback=lambda a,b,r:callbacks.append((a,b,r)),skip_exact_silence=True)
    assert calls==[16000]
    assert callbacks==[(0,16000,[]),(16000,32000,[])]
    assert save.call_count==1
    calls.clear()
    transcribe(Model(),p,[(0,16000),(16000,32000)],'en',opts,{})
    assert calls==[16000,16000]
