import shutil
import subprocess
import threading
import pytest
from vnvoice import long_video_composer as c
from vnvoice import composer_cycle_cache as cache


def test_cancel_copy(tmp_path):
    source=tmp_path/'source'; source.write_bytes(b'x'*2048)
    root=tmp_path/'cache'; target=tmp_path/'target'
    cache.store(root,'key',source,lambda:None,suffix='.pcm')
    def cancel(): raise InterruptedError('cancel')
    with pytest.raises(InterruptedError):
        cache.restore(root,'key',target,cancel,suffix='.pcm')
    assert not target.exists()
    with pytest.raises(InterruptedError):
        cache.store(root,'other',source,cancel,suffix='.pcm')
    assert not list(root.glob('*.tmp'))


def test_resume_after_mux_cancel(tmp_path,monkeypatch):
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'; b=tmp_path/'b.wav'
    for args in [['-f','lavfi','-i','testsrc2=size=320x180:rate=15','-t','1','-c:v','libx264',str(v)],['-f','lavfi','-i','sine=frequency=400','-t','1',str(a)],['-f','lavfi','-i','sine=frequency=800','-t','1',str(b)]]:
        subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=20)
    opt=c.ComposeOptions(width=640,height=360,fps=15)
    cancel=threading.Event(); calls=[]; original=c._run
    def run(args,*rest,**kw):
        calls.append(args); return original(args,*rest,**kw)
    monkeypatch.setattr(c,'_run',run)
    def progress(p,total,stage):
        if p>=70 and stage.startswith('Ghép audio'): cancel.set()
    with pytest.raises(InterruptedError):
        c.compose_long_video([v],[a,b],tmp_path/'result.mp4',opt,cancel=cancel,progress=progress)
    assert not (tmp_path/'result.mp4').exists()
    assert not list(tmp_path.glob('.vnvoice-compose-*'))
    assert len(calls)==4  # 2 chapters, visual segment, attempted mux
    calls.clear()
    r=c.compose_long_video([v],[a,b],tmp_path/'result.mp4',opt)
    assert r['audio_cache_hits']==2 and r['cycle_cache_hits']==1
    assert len(calls)==1 and r['duration']==pytest.approx(2,abs=.05)
    calls.clear()
    r=c.compose_long_video([v],[a,b],tmp_path/'preview.mp4',opt,preview_seconds=1.2)
    assert r['audio_cache_hits']==0 and r['cycle_cache_hits']==0
