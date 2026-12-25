import threading
import wave
import pytest
from vnvoice import narration_content_cache as cache, pipeline, service
from test_rc599_shared_audio import enabled, fake_tts


def silent(path):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,8000,0,'NONE',''))
        f.writeframes(b'\0\0'*800)


def test_shared_admission_rejects_silent(tmp_path):
    wav=tmp_path/'silent.wav'; silent(wav)
    assert pipeline._valid_wav(wav)
    assert not cache.acceptable_raw_audio(wav)


def test_shared_admission_propagates_cancel(tmp_path):
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError):
        cache.acceptable_raw_audio(tmp_path/'missing.wav',cancel=stop)


def test_long_rejects_bad_shared_entry_even_without_signal_option(tmp_path, enabled, monkeypatch):
    wav=tmp_path/'silent.wav'; silent(wav)
    store=cache.ContentAudioCache(pipeline.PROJECT_DIR/cache.CACHE_DIRECTORY,evict=True)
    key=cache.content_key('Xin chào.','','','model-a')
    assert store.publish(key,wav)
    def inspect(path,**kw):
        import soundfile as sf
        a,_=sf.read(path)
        return {'invalid_samples':0,'peak_dbfs':-20 if a.any() else -120}
    monkeypatch.setattr('vnvoice.voice_reference_quality.inspect_reference',inspect)
    report=[]
    pipeline.synthesize_long('Xin chào.',str(tmp_path/'out.wav'),shared_audio=True,performance_callback=report.append)
    assert len(enabled)==1 and report[0]['content_cache_hits']==0
    assert cache.acceptable_raw_audio(store.root/(key+'.wav'))
    service.synthesize('Xin chào.',str(tmp_path/'single.wav'))
    assert len(enabled)==1
