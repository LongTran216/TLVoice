from types import SimpleNamespace as S
import shutil
import sys
import wave
import os
from vnvoice import region_asr, model_manager, decoded_audio_cache, region_model_cache, cache_telemetry
from vnvoice.shared_region_cache import prune


def test_text_and_word_review_share_exact_inference(tmp_path, monkeypatch):
    source=tmp_path/'source.wav'
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16000*2*4))
    model=tmp_path/'model'; model.mkdir(); (model/'config.json').write_text('{}')
    calls=[]
    monkeypatch.setattr(model_manager,'inspect_model',lambda *_:dict(ready=True,path=str(model)))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw:shutil.copyfile(src,dst))
    class Model:
        def transcribe(self,x,**kw):
            calls.append(kw)
            return iter([S(start=.1,end=.8,text='hello',words=[S(start=.1,end=.8,word='hello',probability=.9)],avg_logprob=-.2,no_speech_prob=.1)]),S(language=kw['language'])
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    monkeypatch.setattr(region_model_cache,'acquire',lambda *a:(Model(),False))
    for name in ('release','touch','reclaim'): monkeypatch.setattr(region_model_cache,name,lambda:None)
    cache=tmp_path/'cache'; before=cache_telemetry.snapshot()
    single=region_asr.recognize_region.__wrapped__
    words=region_asr.recognize_word_regions.__wrapped__
    cues=region_asr.recognize_cue_regions.__wrapped__
    assert single(source,0,1000,'en','small',checkpoint_dir=cache)=='hello'
    assert len(words(source,[(0,1000)],'en','small',checkpoint_dir=cache))==1
    assert cues(source,[(1,0,1000)],'en','small',checkpoint_dir=cache)==[(1,'hello')]
    assert len(calls)==1
    stats=cache_telemetry.delta(before,cache_telemetry.snapshot())['speech_chunks']
    assert (stats['hit'],stats['miss'])==(2,1)
    assert single(source,0,1000,'en','small',glossary='hello',checkpoint_dir=cache)=='hello'
    assert len(calls)==2
    assert len(words(source,[(2000,3000)],'en','small',checkpoint_dir=cache))==1
    assert single(source,2000,3000,'en','small',checkpoint_dir=cache)=='hello'
    assert len(calls)==3


def test_stage_budget_and_unrelated_files(tmp_path):
    folder=tmp_path/'shared_region_asr'/('a'*64); folder.mkdir(parents=True)
    old=folder/'speech-0-100.json'; new=folder/'speech-100-200.json'; other=folder/'project.json'
    for p in (old,new,other): p.write_bytes(b'1234')
    os.utime(old,(1,1)); os.utime(new,(2,2))
    assert prune(folder,max_bytes=4,max_stages=1)==1
    assert not old.exists() and new.exists() and other.exists()
