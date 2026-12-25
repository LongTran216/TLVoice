from threading import Event
import pytest
from vnvoice import dubbing_worker as w
from vnvoice.tts_memory import TTSMemoryPause
from vnvoice.video_tools import Cue


def test_stable_samples_and_timeout():
    now=[0]; readings=iter([3000, None, 3000, 3000, 3000])
    def snapshot():
        n=next(readings); return None if n is None else {'available':n*2**20}
    assert w.wait_for_memory(None, snapshot=snapshot, clock=lambda:now[0], sleep=lambda n:now.__setitem__(0,now[0]+n))
    assert now[0]==4
    assert not w.wait_for_memory(None, timeout=3, snapshot=lambda:None, clock=lambda:now[0], sleep=lambda n:now.__setitem__(0,now[0]+n))


def test_cancel_wait():
    event=Event();event.set()
    with pytest.raises(InterruptedError): w.wait_for_memory(event)


@pytest.mark.parametrize('extra,expected', [({},2),({'regenerate_rows':(0,)},1),({'review_only':True},1),({'quality_retry':True},1),({'checkpoint_dir':None},1)])
def test_bounded_retry(monkeypatch,tmp_path,extra,expected):
    calls=[]
    def attempt(*a,**kw):
        calls.append(kw);raise TTSMemoryPause('test')
    monkeypatch.setattr(w,'_render_once',attempt)
    monkeypatch.setattr(w,'wait_for_memory',lambda *a:True)
    settings=dict(checkpoint_dir=tmp_path);settings.update(extra)
    with pytest.raises(TTSMemoryPause): w.render_subtitle_dubbing([Cue(0,1000,'a')],str(tmp_path/'out.wav'),auto_resume=True,**settings)
    assert len(calls)==expected


def test_resume_success(monkeypatch,tmp_path):
    calls=[]
    def attempt(*a,**kw):
        calls.append(kw)
        if len(calls)==1: raise TTSMemoryPause('test')
        return 'ok'
    monkeypatch.setattr(w,'_render_once',attempt)
    monkeypatch.setattr(w,'wait_for_memory',lambda *a:True)
    assert w.render_subtitle_dubbing([Cue(0,1000,'a')],str(tmp_path/'out.wav'),checkpoint_dir=tmp_path,auto_resume=True)=='ok'
    assert calls[0]['checkpoint_dir']==calls[1]['checkpoint_dir']


def test_actual_child_resume_reuses_first_checkpoint(tmp_path, monkeypatch):
    import os
    import soundfile as sf
    sdk=tmp_path/'sdk'; sdk.mkdir()
    (sdk/'vieneu.py').write_text('''import os
from pathlib import Path
import numpy as np
import soundfile as sf
from vnvoice.tts_memory import TTSMemoryPause
class Vieneu:
    def __init__(self, backend, device, threads): assert backend == "onnx" and device == "cpu" and 1 <= threads <= 8
    def infer(self, text, **kw):
        log=Path(os.environ['RC220_CALLS'])
        with log.open('a',encoding='utf8') as f: f.write(text+'\\n')
        marker=log.with_suffix('.paused')
        if text=='second' and not marker.exists():
            marker.touch(); raise TTSMemoryPause('Tạm dừng tạo giọng để bảo vệ RAM · test')
        return np.sin(np.arange(6000)*.03)*.2
    def save(self, audio, path): sf.write(path,audio,24000,subtype='PCM_16')
''',encoding='utf8')
    monkeypatch.setenv('PYTHONPATH',str(sdk)+os.pathsep+os.environ.get('PYTHONPATH',''))
    log=tmp_path/'calls'; monkeypatch.setenv('RC220_CALLS',str(log))
    target=tmp_path/'out.wav'; target.write_bytes(b'old')
    cache=tmp_path/'cache'
    def wait(cancel, progress):
        assert target.read_bytes()==b'old'
        assert len(list(cache.glob('*.wav')))==1
        progress(3*2**30, 40)
        return True
    monkeypatch.setattr(w,'wait_for_memory',wait)
    updates=[]
    w.render_subtitle_dubbing([Cue(0,1000,'first'),Cue(1000,2000,'second')],str(target),target_duration_ms=2000,checkpoint_dir=cache,auto_resume=True,progress=lambda *a:updates.append(a))
    assert log.read_text().splitlines()==['first','second','second']
    assert sf.info(target).frames==48000
    assert any('phục hồi checkpoint' in u[2] for u in updates)
