from types import SimpleNamespace
import pytest
from vnvoice.timed_regions import region_filter
from vnvoice import subtitle_removal as sr

def test_identical_regions_coalesce_without_filling_gap():
    f=region_filter([(10,10,30,20,0,1),(10,10,30,20,.5,2),(10,10,30,20,3,4)],160,120,4)
    assert f.count('delogo=')==1
    assert 'gte(t,0.000000)*lt(t,2.000000)+gte(t,3.000000)*lt(t,4.000000)' in f

def test_legacy_removal_preserves_existing_output(tmp_path,monkeypatch):
    source=tmp_path/'source.mp4'; source.write_bytes(b'source')
    target=tmp_path/'target.mp4'; target.write_bytes(b'old')
    monkeypatch.setattr(sr,'require_executable',lambda _: 'ffmpeg')
    def failed(cmd,**kwargs):
        from pathlib import Path
        Path(cmd[-1]).write_bytes(b'incomplete')
        return SimpleNamespace(returncode=1,stderr='failure')
    monkeypatch.setattr(sr.subprocess,'run',failed)
    with pytest.raises(RuntimeError): sr.remove_subtitles(source,target)
    assert target.read_bytes()==b'old'
    assert source.read_bytes()==b'source'
    assert sorted(x.name for x in tmp_path.iterdir())==['source.mp4','target.mp4']

def test_empty_schedule_rejected(tmp_path):
    with pytest.raises(ValueError,match='ít nhất'): sr.remove_subtitles_safe(tmp_path/'a.mp4',tmp_path/'b.mp4',regions=[])

def test_render_cancel_when_progress_is_silent(tmp_path,monkeypatch):
    import threading, time, sys, subprocess
    from vnvoice import video_tools as vt
    video=tmp_path/'source.mp4'; video.write_bytes(b'video')
    voice=tmp_path/'voice.wav'; voice.write_bytes(b'voice')
    real_popen=subprocess.Popen
    procs=[]
    def spawn(*args,**kwargs):
        p=real_popen([sys.executable,'-c','import time; time.sleep(20)'],**kwargs)
        procs.append(p)
        return p
    monkeypatch.setattr(vt,'ffmpeg_available',lambda:True)
    monkeypatch.setattr(vt,'require_executable',lambda _: 'ffmpeg')
    monkeypatch.setattr(vt.subprocess,'Popen',spawn)
    stop=threading.Event(); timer=threading.Timer(.3,stop.set); timer.start()
    start=time.monotonic()
    try:
        with pytest.raises(RuntimeError,match='hủy'):
            vt.render_video(str(video),str(tmp_path/'out.mp4'),narration=str(voice),stop_event=stop)
        assert time.monotonic()-start<5
        assert procs and procs[0].poll() is not None
    finally:
        timer.cancel()
        for p in procs:
            if p.poll() is None: p.kill(); p.wait()
