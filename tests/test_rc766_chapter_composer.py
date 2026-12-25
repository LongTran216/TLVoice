import shutil
import subprocess
import threading
import pytest
from vnvoice.long_video_composer import ComposeOptions,compose_long_video,inspect_composition

@pytest.fixture(scope='module')
def chapters(tmp_path_factory):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    p=tmp_path_factory.mktemp('chapters')
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','color=blue:size=320x180:rate=15','-t','0.8','-c:v','libx264',str(p/'v.mp4'))
    ff('-f','lavfi','-i','sine=frequency=440:sample_rate=22050','-t','1.2',str(p/'1.wav'))
    ff('-f','lavfi','-i','sine=frequency=880:sample_rate=44100','-t','1.4','-ac','2',str(p/'2.flac'))
    return p

OPT=ComposeOptions(width=640,height=360,fps=15)

def test_order_and_duration(chapters):
    p=chapters; audio=[p/'2.flac',p/'1.wav']; events=[]
    info=inspect_composition([p/'v.mp4'],audio,OPT)
    assert info['audio_lengths']==pytest.approx([1.4,1.2])
    r=compose_long_video([p/'v.mp4'],audio,p/'joined.mp4',OPT,progress=lambda a,b,c:events.append(a))
    assert r['audio_count']==2 and r['duration']==pytest.approx(2.6,abs=.025)
    assert abs(r['video_duration']-2.6)<=1/15+.01
    assert events==sorted(events) and events[-1]==100
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',r['path'],'-map','0:a:0','-f','s16le','-ar','48000','-ac','1','-'])
    import array
    samples=array.array('h',raw)
    def crossing(start,end):
        x=samples[int(start*48000):int(end*48000)]
        return sum(a<=0<b for a,b in zip(x,x[1:]))/(end-start)
    assert crossing(.2,.8)==pytest.approx(880,abs=15)
    assert crossing(1.6,2.2)==pytest.approx(440,abs=15)

def test_preview_crosses_boundary(chapters):
    p=chapters
    r=compose_long_video([p/'v.mp4'],[p/'1.wav',p/'2.flac'],p/'preview.mp4',OPT,preview_seconds=1.35)
    assert r['duration']==pytest.approx(1.35,abs=.025)

def test_invalid_chapters(chapters):
    p=chapters
    for audio in ([],[p/'1.wav',p/'v.mp4'],[p/'1.wav',p/'missing.wav']):
        with pytest.raises(ValueError): inspect_composition([p/'v.mp4'],audio,OPT)

def test_cancel_during_chapter_normalization(chapters):
    p=chapters; c=threading.Event()
    def callback(a,b,s):
        if s.startswith('Chuẩn hóa') or a>=20: c.set()
    with pytest.raises(InterruptedError): compose_long_video([p/'v.mp4'],[p/'1.wav',p/'2.flac'],p/'cancel.mp4',OPT,cancel=c,progress=callback)
    assert not (p/'cancel.mp4').exists() and not list(p.glob('.vnvoice-compose-*'))

def test_all_chapters_are_protected(chapters):
    p=chapters; import os
    second=p/'copy.flac'; shutil.copyfile(p/'2.flac',second)
    def progress(a,b,s):
        if a>=70:
            st=second.stat(); os.utime(second,ns=(st.st_atime_ns,st.st_mtime_ns+1000000000))
    with pytest.raises(RuntimeError,match='đã thay đổi'): compose_long_video([p/'v.mp4'],[p/'1.wav',second],p/'changed.mp4',OPT,progress=progress)
    assert not (p/'changed.mp4').exists()

def test_disk_preflight(chapters,monkeypatch):
    p=chapters
    import vnvoice.long_video_composer as m
    from types import SimpleNamespace
    monkeypatch.setattr(m.shutil,'disk_usage',lambda _:SimpleNamespace(free=0))
    with pytest.raises(RuntimeError,match='Không đủ dung lượng'): compose_long_video([p/'v.mp4'],[p/'1.wav',p/'2.flac'],p/'disk.mp4',OPT)
    assert not (p/'disk.mp4').exists() and not list(p.glob('.vnvoice-compose-*'))
