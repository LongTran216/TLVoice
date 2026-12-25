from dataclasses import replace
import shutil, subprocess, time
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg unavailable')
def test_repeated_guard_reuses_measurement(tmp_path,monkeypatch):
    src=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc=size=640x360:rate=15','-t','2','-c:v','libx264','-threads','2',str(src)],check=True,timeout=20)
    o=c.ComposeOptions(width=640,height=360,fps=30,crf=22)
    alt=replace(o,fps=15,crf=26)
    original=c._run; calls=[]
    def counted(args,*a,**kw):
        calls.append(args); return original(args,*a,**kw)
    monkeypatch.setattr(c,'_run',counted)
    (tmp_path/'reference-cache').mkdir()
    start=time.monotonic(); a=c._sample_fps_window(src,0,2,o,alt,tmp_path,None); first=time.monotonic()-start
    n=len(calls); calls.clear()
    start=time.monotonic(); b=c._sample_fps_window(src,0,2,o,alt,tmp_path,None); second=time.monotonic()-start
    assert a==b and n==5 and not calls
    print(f'FFmpeg calls {n}->0; seconds {first:.3f}->{second:.3f}; {a}')
    c._sample_fps_window(src,0,2,o,replace(alt,crf=27),tmp_path,None)
    assert len(calls)==2

@pytest.mark.parametrize('change',[{'crf':26},{'preset':'fast'},{'codec':'hevc'},{'fps':15}])
def test_measurement_keys(tmp_path,monkeypatch,change):
    cache=tmp_path/'reference-cache';cache.mkdir();ref=cache/'ref.mkv';ref.write_bytes(b'abc')
    calls=[]
    def run(args,*a): calls.append(args);c.Path(args[-1]).write_bytes(b'encoded')
    monkeypatch.setattr(c,'_run',run);monkeypatch.setattr(c,'_ssim',lambda *a:.99)
    o=c.ComposeOptions(); path=tmp_path/'out.mp4'
    assert c._measure_sample(ref,path,o,tmp_path,None)==(7,.99)
    path.unlink()
    assert c._measure_sample(ref,path,o,tmp_path,None)==(7,.99)
    assert len(calls)==1
    c._measure_sample(ref,path,replace(o,**change),tmp_path,None)
    assert len(calls)==2
    ref.write_bytes(b'changed')
    c._measure_sample(ref,path,o,tmp_path,None)
    assert len(calls)==3

def test_invalid_score_not_cached(tmp_path,monkeypatch):
    cache=tmp_path/'reference-cache';cache.mkdir();ref=cache/'ref.mkv';ref.write_bytes(b'abc')
    def run(args,*a): c.Path(args[-1]).write_bytes(b'encoded')
    monkeypatch.setattr(c,'_run',run);monkeypatch.setattr(c,'_ssim',lambda *a:float('nan'))
    c._measure_sample(ref,tmp_path/'out.mp4',c.ComposeOptions(),tmp_path,None)
    assert not list(cache.glob('measure-*'))

def test_protocol_bitrate_and_cancel(tmp_path,monkeypatch):
    from threading import Event
    cache=tmp_path/'reference-cache';cache.mkdir();ref=cache/'ref.mkv';ref.write_bytes(b'abc')
    calls=[]
    def run(args,*a): calls.append(args);c.Path(args[-1]).write_bytes(b'encoded')
    monkeypatch.setattr(c,'_run',run);monkeypatch.setattr(c,'_ssim',lambda *a:.99)
    monkeypatch.setattr(c,'_fps_quality',lambda *a:.98)
    monkeypatch.setattr(c,'_probe',lambda *a:{})
    monkeypatch.setattr(c,'_duration',lambda *a:1.)
    o=c.ComposeOptions();path=tmp_path/'out.mp4'
    assert c._measure_sample(ref,path,o,tmp_path,None)==(7,.99)
    assert c._measure_sample(ref,path,o,tmp_path,None,cadence=24,frames=24)==(7,.98)
    assert c._measure_sample(ref,path,o,tmp_path,None,cadence=24,frames=24,kbps=100)==(7,.98)
    assert len(calls)==3
    event=Event();event.set()
    with pytest.raises(InterruptedError): c._measure_sample(ref,path,o,tmp_path,event)
    assert len(calls)==3
