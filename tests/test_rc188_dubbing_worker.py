import hashlib
from pathlib import Path
from threading import Event
import numpy as np
import pytest
import soundfile as sf
from vnvoice.video_tools import Cue
from vnvoice import dubbing_worker as worker
from vnvoice.subtitle_dubbing import render_subtitle_dubbing as direct


def test_isolated_cached_render_matches_direct(tmp_path, monkeypatch):
    from vnvoice import config
    from vnvoice.db import init_db
    init_db()
    cache=tmp_path/'cache'; cache.mkdir()
    cue=Cue(0,1000,'Xin chào')
    key=hashlib.sha256(repr(('18.0rc6-onnx',cue.text,'',1.0,None)).encode()).hexdigest()
    sf.write(cache/(key+'.wav'),np.sin(np.arange(12000)*.03)*.2,24000,subtype='PCM_16')
    a={}; b={}
    direct([cue],str(tmp_path/'direct.wav'),target_duration_ms=1000,checkpoint_dir=cache,timing_out=a)
    output=worker.render_subtitle_dubbing([cue],str(tmp_path/'worker.wav'),target_duration_ms=1000,checkpoint_dir=cache,timing_out=b)
    assert Path(output).is_file()
    phases = {"prepare", "synthesis_and_cache", "timing_and_review", "fit_mix_publish"}
    for report in (a, b):
        timings = report.pop("stage_seconds")
        assert set(timings) == phases
        assert all(np.isfinite(v) and v >= 0 for v in timings.values())
        for key in ("model_profile_seconds", "reference_recheck_seconds"):
            value = report.pop(key)
            assert np.isfinite(value) and value >= 0
    assert a==b
    assert np.array_equal(sf.read(output)[0],sf.read(tmp_path/'direct.wav')[0])
    assert list(config.LOG_DIR.glob('dubbing-worker-*.json'))


def test_cancel_before_spawn(tmp_path):
    token=Event(); token.set()
    with pytest.raises(InterruptedError):
        worker.render_subtitle_dubbing([Cue(0,1000,'a')],str(tmp_path/'out.wav'),cancel=token)
    assert not (tmp_path/'out.wav').exists()


def test_history_scope_restores(monkeypatch):
    from vnvoice import service
    assert service._record_tts_history.get()
    with pytest.raises(RuntimeError):
        with service.suppress_tts_history():
            assert not service._record_tts_history.get()
            raise RuntimeError('test')
    assert service._record_tts_history.get()


def test_invalid_worker_job_preserves_output(tmp_path):
    out=tmp_path/'out.wav'; out.write_bytes(b'old')
    with pytest.raises(RuntimeError,match='Timecode'):
        worker.render_subtitle_dubbing([Cue(100,0,'a')],str(out))
    assert out.read_bytes()==b'old'


def test_worker_synthesis_pause_and_manual_resume(tmp_path, monkeypatch):
    # Real child process, deterministic fake SDK; no model download or inference.
    from vnvoice.db import init_db, list_jobs
    init_db()
    prior_ids={j['id'] for j in list_jobs(100)}
    sdk=tmp_path/'sdk'; sdk.mkdir()
    (sdk/'vieneu.py').write_text('''import os
from pathlib import Path
import numpy as np
import soundfile as sf
from vnvoice.tts_memory import TTSMemoryPause
class Vieneu:
    def __init__(self, backend, device, threads): assert backend == "onnx" and device == "cpu" and 1 <= threads <= 8
    def infer(self, text, **kw):
        log=Path(os.environ['RC188_CALLS'])
        with log.open('a',encoding='utf8') as f: f.write(text+'\\n')
        if text=='second' and os.environ.get('RC188_PAUSE')=='1':
            raise TTSMemoryPause('Tạm dừng tạo giọng để bảo vệ RAM · test')
        return np.sin(np.arange(6000)*.03)*.2
    def save(self, audio, path): sf.write(path,audio,24000,subtype='PCM_16')
''',encoding='utf8')
    import os
    monkeypatch.setenv('PYTHONPATH',str(sdk)+os.pathsep+os.environ.get('PYTHONPATH',''))
    log=tmp_path/'calls'; monkeypatch.setenv('RC188_CALLS',str(log)); monkeypatch.setenv('RC188_PAUSE','1')
    cues=[Cue(0,1000,'first'),Cue(1000,2000,'second')]
    target=tmp_path/'out.wav'; target.write_bytes(b'old')
    cache=tmp_path/'cache'
    from vnvoice.tts_memory import TTSMemoryPause
    with pytest.raises(TTSMemoryPause):
        worker.render_subtitle_dubbing(cues,str(target),target_duration_ms=2000,checkpoint_dir=cache)
    assert target.read_bytes()==b'old' and len(list(cache.glob('*.wav')))==1
    monkeypatch.setenv('RC188_PAUSE','0')
    worker.render_subtitle_dubbing(cues,str(target),target_duration_ms=2000,checkpoint_dir=cache)
    assert log.read_text().splitlines()==['first','second','second']
    assert sf.info(target).frames==48000
    assert not any('vnvoice_dub_' in (j['output_path'] or '') for j in list_jobs(100) if j['kind']=='tts' and j['id'] not in prior_ids)
