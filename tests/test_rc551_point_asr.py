import shutil
import subprocess
import threading
import wave
from pathlib import Path
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice import point_asr as p
from vnvoice.video_tools import Cue


def make_wav(path, seconds=20, silent=False):
    x=np.zeros(seconds*16000,dtype='<i2') if silent else np.random.default_rng(42).integers(-12000,12000,seconds*16000,dtype=np.int16).astype('<i2')
    with wave.open(str(path),'wb') as f: f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return x


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg unavailable')
def test_real_seek_sample_exact(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache
    src=tmp_path/'src.wav'; x=make_wav(src); dst=tmp_path/'out.wav'
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda *a,**k:pytest.fail('no full decode'))
    assert p.prepare_point_audio(src,dst,12345,14789)['decode']=='seek'
    assert p._read_pcm(dst)==x[12345*16:14789*16].tobytes()


def test_fallback_and_clipping(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache
    src=tmp_path/'src.wav'; x=make_wav(src,2); dst=tmp_path/'out.wav'
    monkeypatch.setattr(p,'_command',lambda *a,**k:b'{}')
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**k:shutil.copyfile(src,dst))
    out=p.prepare_point_audio(src,dst,1500,2500)
    assert out['decode']=='full_fallback' and out['pcm_seconds']==.5
    assert p._read_pcm(dst)==x[24000:].tobytes()


def test_residual_excludes_existing_and_limits():
    audio=np.ones(20*16000,dtype=np.float32)
    assert p.residual_window(audio,[Cue(0,2000,'a'),Cue(13000,20000,'b')],detector=lambda x:[(0,len(x))])==(2120,8120)
    assert p.residual_window(audio,[Cue(0,20000,'a')],detector=lambda x:[(0,len(x))]) is None


def mock_worker(tmp_path,monkeypatch,silent=False):
    from vnvoice import region_asr,model_manager
    src=tmp_path/'src.wav'; make_wav(src,4,silent)
    def prepare(src,dst,a,b,**kw):
        shutil.copyfile(src,dst);return dict(decode='seek',pcm_seconds=4)
    monkeypatch.setattr(p,'prepare_point_audio',prepare)
    monkeypatch.setattr(model_manager,'inspect_model',lambda m:{'ready':True,'path':'fake'})
    calls=[]
    class Lazy:
        def __init__(self,*a): calls.append('init')
        def close(self,retain): calls.append(('close',retain))
        def transcribe(self,x,**kw):
            calls.append(('asr',len(x)))
            return iter([S(start=.1,end=.5,text='hello' if len([c for c in calls if isinstance(c,tuple)])==1 else 'world',words=[])]),S(language='en')
    monkeypatch.setattr(region_asr,'_LazyRegionModel',Lazy)
    return src,calls


def test_worker_absolute_offsets_and_bounded_retry(tmp_path,monkeypatch):
    src,calls=mock_worker(tmp_path,monkeypatch)
    monkeypatch.setattr(p,'residual_window',lambda *a:(1000,2000))
    result=p.recognize_point.__wrapped__(src,10000,14000,'en','small')
    assert [(c.start_ms,c.end_ms,c.text) for c in result]==[(10100,10500,'hello'),(11100,11500,'world')]
    assert result.point_report['calls']==2 and result.point_report['review_keys']==[(11100,11500,'world')]
    assert calls[-1]==('close',True)


def test_digital_zero_never_loads_model(tmp_path,monkeypatch):
    src,calls=mock_worker(tmp_path,monkeypatch,True)
    result=p.recognize_point.__wrapped__(src,0,4000,'en','small')
    assert not result and result.point_report['silent'] and calls==[]


def test_cancel(tmp_path):
    src=tmp_path/'src.wav'; make_wav(src,1)
    e=threading.Event();e.set()
    with pytest.raises(InterruptedError): p.recognize_point.__wrapped__(src,0,500,'en','small',cancel=e)


def test_seek_eligibility():
    meta={'format':{'format_name':'mov,mp4','start_time':'0','duration':'10'},'streams':[{'codec_name':'aac','start_time':'0','duration':'10'}]}
    assert p._seek_eligible(meta,5000)
    meta['streams'][0]['start_time']='0.1'
    assert not p._seek_eligible(meta,5000)


def test_gui_wiring():
    code=(Path(__file__).resolve().parents[1]/'src/vnvoice/video_recovery_controller.py').read_text()
    assert 'self.enqueue(recognize_point,source,a,b' in code
    assert '[Lượt bổ sung · cần nghe]' in code
    assert 'uncertain=approximate | refined | point_uncertain' in code
    assert "selection_indices(results,repeats|boundary,uncertain,'safe')" in code
    from vnvoice.subtitle_completion import selection_indices
    from vnvoice.video_tools import Cue
    cues=[Cue(1000,1500,'safe'),Cue(2000,2500,'uncertain')]
    assert selection_indices(cues,set(),{(2000,2500,'uncertain')},'safe')=={0}
