from types import SimpleNamespace as S
import wave
import pytest
from vnvoice import region_asr, model_manager, decoded_audio_cache, region_model_cache


def test_multi_region_reuses_pcm_model_and_checkpoint(tmp_path,monkeypatch):
    import sys
    source=tmp_path/'source.mp4'; source.write_bytes(b'a')
    model=tmp_path/'model'; model.mkdir(); (model/'config.json').write_text('{}')
    calls=[]
    monkeypatch.setattr(model_manager,'inspect_model',lambda *_:dict(ready=True,path=str(model)))
    def prepare(src,dst,**kw):
        calls.append('pcm')
        with wave.open(str(dst),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16000*2*4))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    class Model:
        def transcribe(self,x,**kw):
            calls.append('infer'); return iter([S(start=.1,end=.8,text='你好',words=[],avg_logprob=-.2,no_speech_prob=.1)]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    monkeypatch.setattr(region_model_cache,'acquire',lambda *a:(calls.append('model') or Model(),False))
    monkeypatch.setattr(region_model_cache,'release',lambda:None)
    run=region_asr.recognize_cue_regions.__wrapped__
    args=(source,[(5,2000,3000),(2,0,1000)],'zh','small')
    assert run(*args,checkpoint_dir=tmp_path/'cache')==[(2,'你好'),(5,'你好')]
    assert calls==['pcm','model','infer','infer']
    calls.clear()
    assert run(*args,checkpoint_dir=tmp_path/'cache')==[(2,'你好'),(5,'你好')]
    assert calls==['pcm']

@pytest.mark.parametrize('regions', [[(1,0,1000),(2,500,1500)],[(1,0,100)],[(1,0,1000),(1,2000,3000)]])
def test_invalid_regions(regions):
    with pytest.raises(ValueError):
        region_asr.recognize_cue_regions.__wrapped__('unused',regions,'zh','small')
