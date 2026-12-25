import math
import shutil
import struct
import subprocess
from dataclasses import replace
import pytest
from vnvoice import long_video_composer as c


def ff(*args):
    return subprocess.run(['ffmpeg','-v','error','-y',*map(str,args)],check=True,timeout=40,stdout=subprocess.PIPE).stdout


def amplitude(samples, start, end, freq):
    segment=samples[round(start*48000):round(end*48000)]
    return 2*abs(sum(x*complex(math.cos(2*math.pi*freq*i/48000),math.sin(2*math.pi*freq*i/48000)) for i,x in enumerate(segment)))/len(segment)


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_mix_loop_duck_fade_and_preview(tmp_path):
    v=tmp_path/'v.mp4'; a=tmp_path/'voice.wav'; m=tmp_path/'music.wav'
    ff('-f','lavfi','-i','color=blue:size=320x180:rate=15','-t','1','-c:v','libx264',v)
    ff('-f','lavfi','-i','aevalsrc=0.5*sin(2*PI*400*t)*between(t\\,0.8\\,2.2):s=48000:d=4',a)
    ff('-f','lavfi','-i','aevalsrc=0.4*sin(2*PI*1000*t):s=48000:d=0.5',m)
    o=c.ComposeOptions(width=640,height=360,fps=15,music_path=str(m),music_volume=.5,music_fade=.5)
    def render(opt,name,**kw):
        r=c.compose_long_video([v],a,tmp_path/name,opt,**kw)
        data=ff('-i',r['path'],'-map','0:a:0','-ac','1','-ar','48000','-f','f32le','pipe:1')
        return r,struct.unpack('<%df'%(len(data)//4),data)
    r,d=render(o,'duck.mp4'); _,u=render(replace(o,music_duck=False),'plain.mp4')
    assert r['music_mixed'] and r['duration']==pytest.approx(4,abs=.04)
    active=amplitude(d,1.2,1.8,1000); plain=amplitude(u,1.2,1.8,1000); silent=amplitude(d,3.2,3.45,1000)
    assert active<plain*.5 and silent>plain*.7
    assert amplitude(d,1.2,1.8,400)>.4
    assert amplitude(d,.03,.13,1000)<silent*.4
    assert amplitude(d,3.85,3.95,1000)<silent*.4
    assert max(map(abs,d))<1.05
    print(f'background active={active:.5f}, no duck={plain:.5f}, silent={silent:.5f}, attenuation={20*math.log10(active/plain):.2f} dB')
    p,_=render(o,'preview.mp4',preview_seconds=1.5)
    assert p['preview'] and p['duration']==pytest.approx(1.5,abs=.04)
    r=c.compose_long_video([v],[a,a],tmp_path/'chapters.mp4',replace(o,mono=False),preview_seconds=4.5)
    assert r['duration']==pytest.approx(4.5,abs=.04)


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_rf64_real(tmp_path):
    p=tmp_path/'rf.wav'
    ff('-f','lavfi','-i','sine=sample_rate=48000','-t','0.5','-ac','2','-c:a','pcm_s16le','-rf64','always',p)
    assert c._chapter_wav_frames(p,2)==24000
    assert c._chapter_wav_frames(p,1)==0
    with p.open('r+b') as f: f.truncate(p.stat().st_size-10)
    assert c._chapter_wav_frames(p,2)==0


def test_rf64_large_sparse(tmp_path):
    p=tmp_path/'large.wav'; frames=2**30+100; data=frames*4; size=80+data
    header=struct.pack('<4sI4s4sIQQQI4sIHHIIHH4sI',b'RF64',0xffffffff,b'WAVE',b'ds64',28,size-8,data,frames,0,b'fmt ',16,1,2,48000,192000,4,16,b'data',0xffffffff)
    assert len(header)==80
    with p.open('wb') as f: f.write(header); f.truncate(size)
    assert c._chapter_wav_frames(p,2)==frames
    p.unlink()


@pytest.mark.parametrize('kw',[{'music_volume':1.1},{'music_fade':-1},{'music_duck':1}])
def test_invalid_options(kw):
    with pytest.raises(ValueError): c.ComposeOptions(**kw).validate()
