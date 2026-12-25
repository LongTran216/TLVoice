import hashlib
import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d
from vnvoice.video_tools import Cue


def seed(tmp_path):
    cache=tmp_path/'cache'; cache.mkdir()
    key=hashlib.sha256(repr(('18.0rc6-onnx','same','',1.0,None)).encode()).hexdigest()
    p=cache/(key+'.wav'); sf.write(p,np.full(4800,0.2),24000)
    return cache,p


def test_repeated_checkpoint_validated_once(tmp_path,monkeypatch):
    cache,p=seed(tmp_path); calls=[]; original=d.validate_voice_audio
    def count(path,*a,**kw):
        calls.append(path); return original(path,*a,**kw)
    monkeypatch.setattr(d,'validate_voice_audio',count)
    report={}; out=tmp_path/'out.wav'
    d.render_subtitle_dubbing([Cue(0,500,'same'),Cue(1000,1500,'same')],str(out),target_duration_ms=2000,checkpoint_dir=cache,timing_out=report)
    assert calls.count(p)==1
    assert report['base_cache_hits']==1 and report['base_task_reuses']==1
    data,_=sf.read(out,dtype='int16'); assert np.array_equal(data[:4800],data[24000:28800])


def test_changed_checkpoint_preserves_existing_output(tmp_path):
    cache,p=seed(tmp_path); out=tmp_path/'out.wav'; out.write_bytes(b'old')
    def progress(done,total,msg):
        if msg.startswith('Căn chỉnh') and done==1:
            sf.write(p,np.full(4800,0.4),24000)
    with pytest.raises(RuntimeError,match='Checkpoint giọng đã thay đổi|Audio câu đã thay đổi'):
        d.render_subtitle_dubbing([Cue(0,500,'same')],str(out),target_duration_ms=1000,checkpoint_dir=cache,progress=progress)
    assert out.read_bytes()==b'old'


def test_cancel_validation(tmp_path):
    import threading
    _,p=seed(tmp_path); cancel=threading.Event(); cancel.set()
    with pytest.raises(InterruptedError): d.validate_voice_audio(p,24000,cancel)
