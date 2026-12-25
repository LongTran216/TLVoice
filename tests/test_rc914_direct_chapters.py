import wave
import shutil
import subprocess
import pytest
from vnvoice import long_video_composer as c


def wav(p, rate=48000, channels=1, frames=48000):
    with wave.open(str(p),'wb') as f:
        f.setparams((channels,2,rate,frames,'NONE','not compressed'))
        f.writeframes(b'\0\0'*channels*frames)
    return p


def test_strict_pcm(tmp_path):
    p=wav(tmp_path/'good.wav')
    assert c._direct_chapter_frames(p,1,1)==48000
    assert not c._direct_chapter_frames(p,2,1)
    assert not c._direct_chapter_frames(p,1,1,.5)
    assert not c._direct_chapter_frames(p,1,1.1)
    assert not c._direct_chapter_frames(wav(tmp_path/'rate.wav',rate=44100),1,48000/44100)
    p.write_bytes(p.read_bytes()[:-2])
    assert not c._direct_chapter_frames(p,1,1)


def test_manifest_quotes(tmp_path):
    assert "'\\''" in c._chapter_manifest_line(tmp_path/"a ' b.wav")
    with pytest.raises(ValueError): c._chapter_manifest_line(tmp_path/'a\nfile bad.wav')


@pytest.fixture
def inputs(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg missing')
    v=tmp_path/'v.mp4'; a=tmp_path/"chương ' 1.wav"; b=tmp_path/'b.wav'; d=tmp_path/'d.wav'
    for args in [['-f','lavfi','-i','color=blue:size=320x180:rate=15','-t','1','-c:v','libx264',str(v)], *[['-f','lavfi','-i',f'sine=frequency={freq}:sample_rate={rate}','-t','1',str(p)] for p,freq,rate in [(a,400,48000),(b,800,48000),(d,600,44100)]]]:
        subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=20)
    return v,a,b,d


def test_real_mixed_and_preview(inputs,tmp_path,monkeypatch):
    v,a,b,d=inputs; opt=c.ComposeOptions(width=640,height=360,fps=15,preset='fast')
    calls=[]; original=c._run
    def run(args,*rest,**kwargs):
        if 'pcm_s16le' in args: calls.append(args)
        return original(args,*rest,**kwargs)
    monkeypatch.setattr(c,'_run',run)
    result=c.compose_long_video([v],[a,b,d],tmp_path/'out.mp4',opt)
    assert result['direct_chapters']==2 and result['direct_pcm_bytes']==192000
    assert len(calls)==1 and result['duration']==pytest.approx(3,abs=.025)
    calls.clear()
    result=c.compose_long_video([v],[a,b],tmp_path/'preview.mp4',opt,preview_seconds=1.25)
    assert result['direct_chapters']==1 and len(calls)==1
    assert result['duration']==pytest.approx(1.25,abs=.025)


def test_output_equivalence(inputs,tmp_path,monkeypatch):
    v,a,b,d=inputs; opt=c.ComposeOptions(width=640,height=360,fps=15,preset='fast')
    fast=c.compose_long_video([v],[a,b],tmp_path/'fast.mp4',opt)
    monkeypatch.setattr(c,'_direct_chapter_frames',lambda *args:0)
    slow=c.compose_long_video([v],[a,b],tmp_path/'slow.mp4',opt)
    def decoded(r):
        return subprocess.check_output(['ffmpeg','-v','error','-i',r['path'],'-map','0:a:0','-f','s16le','-'])
    assert fast['direct_chapters']==2 and slow['direct_chapters']==0
    assert decoded(fast)==decoded(slow)


def test_direct_disk_budget_and_source_change(inputs,tmp_path,monkeypatch):
    import os
    v,a,b,d=inputs; opt=c.ComposeOptions(width=640,height=360,fps=15,preset='fast')
    needs=[]; original=c.resources.require_space
    def require(folder,needed=0):
        needs.append(needed)
        return original(folder,needed)
    monkeypatch.setattr(c.resources,'require_space',require)
    result=c.compose_long_video([v],[a,b],tmp_path/'budget.mp4',opt)
    assert result['direct_chapters']==2 and needs[1]==256
    def progress(p,total,stage):
        if stage.startswith('Dùng trực tiếp audio 1/'):
            st=b.stat(); os.utime(b,ns=(st.st_atime_ns,st.st_mtime_ns+1000000000))
    with pytest.raises(RuntimeError,match='đã thay đổi'):
        c.compose_long_video([v],[a,b],tmp_path/'changed.mp4',opt,progress=progress)
    assert not (tmp_path/'changed.mp4').exists()
