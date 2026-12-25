import threading
from types import SimpleNamespace
import wave
import shutil
import pytest
from vnvoice.task_runtime import TaskRunner
from vnvoice.speaker_modes import render_speaker_labels
from vnvoice.asr_runtime import extract_audio
from vnvoice.subtitle_dubbing import render_subtitle_dubbing
from vnvoice import video_ocr

@pytest.mark.parametrize('confidence',[float('nan'),float('inf'),None,2,'bad'])
def test_bad_speaker_confidence(confidence):
    p=SimpleNamespace(speaker='S',presentation='Thiên nam',confidence=confidence)
    assert render_speaker_labels(['S'],[p],'gender')==['Chưa xác định']

def test_interrupted_is_cancelled(tmp_path):
    runner=TaskRunner(tmp_path/'jobs.db')
    def handler(ctx,*args):
        ctx.checkpoint({'stage':1},1,2)
        raise InterruptedError('stop')
    runner.register('asr',handler)
    job=runner.submit('asr',{})
    runner.run(job)
    assert runner.store.get(job)['state']=='cancelled'
    assert runner.store.get(job)['checkpoint']=={'stage':1}

def test_dub_precancel():
    token=threading.Event();token.set()
    with pytest.raises(InterruptedError): render_subtitle_dubbing([], 'out.wav',cancel=token)

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg missing')
def test_asr_changed_source(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache
    src=tmp_path/'source.wav';dst=tmp_path/'target.wav';dst.write_bytes(b'old')
    with wave.open(str(src),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(32000))
    monkeypatch.setattr(decoded_audio_cache,'source_unchanged',lambda *a:False)
    with pytest.raises(RuntimeError,match='thay đổi'):extract_audio(src,dst)
    assert dst.read_bytes()==b'old'

def test_ocr_source_changed(tmp_path,monkeypatch):
    import numpy as np
    src=tmp_path/'source.mp4';src.write_bytes(b'old')
    monkeypatch.setattr(video_ocr,'probe',lambda *a:(320,240,1))
    def frames(*a,**kw):
        for i in range(video_ocr.PROFILES['balanced']):
            yield i,np.zeros((40,80),dtype=np.uint8)
        src.write_bytes(b'changed source')
    monkeypatch.setattr(video_ocr,'frames',frames)
    with pytest.raises(RuntimeError,match='thay đổi'):
        video_ocr.extract_video_ocr(src,reader=lambda x:('hello',.99),checkpoint_dir=tmp_path/'cache')


def test_encoder_no_video(monkeypatch):
    from vnvoice import smart_video_encoder as e
    monkeypatch.setattr(e,'inspect',lambda x:{'streams':[{'codec_type':'audio'}]})
    with pytest.raises(ValueError,match='track video'):e.choose_encoding('x','null')
