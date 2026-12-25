from types import SimpleNamespace as S
import wave
import shutil
import sys
from vnvoice import region_asr, model_manager, decoded_audio_cache, region_model_cache


def test_shared_exact_region_checkpoint(tmp_path, monkeypatch):
    source=tmp_path/'source.wav'
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16000*2*4))
    model=tmp_path/'model'; model.mkdir(); (model/'config.json').write_text('{}')
    calls=[]
    monkeypatch.setattr(model_manager,'inspect_model',lambda *_:dict(ready=True,path=str(model)))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw:shutil.copyfile(src,dst))
    class Model:
        def transcribe(self,x,**kw):
            calls.append('infer'); return iter([S(start=.1,end=.8,text='hello',words=[],avg_logprob=-.2,no_speech_prob=.1)]),S(language=kw['language'])
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    monkeypatch.setattr(region_model_cache,'acquire',lambda *a:(calls.append('model') or Model(),False))
    monkeypatch.setattr(region_model_cache,'release',lambda:None)
    monkeypatch.setattr(region_model_cache,'touch',lambda:None)
    monkeypatch.setattr(region_model_cache,'reclaim',lambda:None)
    single=region_asr.recognize_region.__wrapped__
    multi=region_asr.recognize_cue_regions.__wrapped__
    cache=tmp_path/'cache'
    assert single(source,0,1000,'en','small',checkpoint_dir=cache)=='hello'
    assert multi(source,[(7,0,1000)],'en','small',checkpoint_dir=cache)==[(7,'hello')]
    assert calls==['model','infer']
    assert multi(source,[(8,2000,3000)],'en','small',checkpoint_dir=cache)==[(8,'hello')]
    assert single(source,2000,3000,'en','small',checkpoint_dir=cache)=='hello'
    assert calls==['model','infer']*2
    # Neither changed language, glossary, beam nor bounds may reuse results.
    for a,b,lang,beam,hints in [(0,1000,'zh',5,''),(0,1000,'en',6,''),(0,1000,'en',5,'hello'),(1,1001,'en',5,'')]:
        before=len(calls)
        assert single(source,a,b,lang,'small',beam,hints,cache)=='hello'
        assert len(calls)==before+2
    (model/'config.json').write_text('{"changed":true}')
    before=len(calls)
    assert single(source,0,1000,'en','small',checkpoint_dir=cache)=='hello'
    assert len(calls)==before+2
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*64000)
    before=len(calls)
    assert single(source,0,1000,'en','small',checkpoint_dir=cache)=='hello'
    assert len(calls)==before+2


def test_cue_batch_opens_pcm_only_twice(tmp_path, monkeypatch):
    source=tmp_path/'source.wav'
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16000*2*10))
    monkeypatch.setattr(model_manager,'inspect_model',lambda *_:dict(ready=True,path=str(tmp_path/'model')))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw:shutil.copyfile(src,dst))
    class Model:
        def transcribe(self,x,**kw):
            # Return deliberately unsorted rows; preserve old ordering.
            return iter([S(start=.5,end=.8,text='second',words=[]),S(start=.1,end=.4,text='first',words=[])]),S(language='en')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    monkeypatch.setattr(region_model_cache,'acquire',lambda *a:(Model(),False))
    monkeypatch.setattr(region_model_cache,'touch',lambda:None)
    monkeypatch.setattr(region_model_cache,'reclaim',lambda:None)
    original=wave.open; opens=[]; progress=[]
    def counted(*a,**kw):
        opens.append(a[0]); return original(*a,**kw)
    monkeypatch.setattr(wave,'open',counted)
    result=region_asr.recognize_cue_regions.__wrapped__(source,[(i,i*1000,(i+1)*1000) for i in range(10)],'en','small',progress=lambda *a:progress.append(a))
    assert result==[(i,'first second') for i in range(10)]
    assert len(opens)==2
    assert [p[0] for p in progress]==list(range(1,11))
