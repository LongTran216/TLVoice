import shutil, subprocess, struct
from dataclasses import replace
import pytest
from vnvoice import long_video_composer as c

pytestmark=pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')

def ff(*args):
    return subprocess.run(['ffmpeg','-v','error','-y',*map(str,args)],check=True,timeout=30,stdout=subprocess.PIPE).stdout

def test_loudness_cache(tmp_path,monkeypatch):
    p=tmp_path/'a.wav'; ff('-f','lavfi','-i','sine=frequency=400:sample_rate=48000:duration=1.5',p)
    o=c.ComposeOptions(); root=tmp_path/'cache'
    first=c._loudness_gain(p,o,tmp_path,None,cache_root=root)
    original=c._run; calls=[]
    def count(*a,**kw):
        calls.append(1); return original(*a,**kw)
    monkeypatch.setattr(c,'_run',count)
    again=c._loudness_gain(p,replace(o,loudness_target=-21),tmp_path,None,cache_root=root)
    assert again['cache_hit'] and not calls and again['lufs']==first['lufs']
    assert again['gain_db']==pytest.approx(first['gain_db']-2)
    next(iter(root.glob('*.json'))).write_text('corrupt')
    assert not c._loudness_gain(p,o,tmp_path,None,cache_root=root)['cache_hit']
    assert len(calls)==1
    ff('-f','lavfi','-i','sine=frequency=800:sample_rate=48000:duration=1.5',p)
    assert not c._loudness_gain(p,o,tmp_path,None,cache_root=root)['cache_hit']
    assert len(calls)==2

def test_crossfade_real(tmp_path):
    p=tmp_path/'music.wav'
    ff('-f','lavfi','-i','aevalsrc=0.1+0.3*t:s=48000:d=1',p)
    o=c.ComposeOptions(music_crossfade=.2)
    result,mode=c._music_cycle(p,1,o,3,tmp_path,None)
    assert mode=='crossfade' and c._chapter_wav_frames(result,1)==38400
    def samples(path):
        data=ff('-i',path,'-f','f32le','pipe:1'); return struct.unpack('<%df'%(len(data)//4),data)
    old=samples(p); new=samples(result)
    jump_old=abs(old[-1]-old[0]); jump_new=abs(new[-1]-new[0]); print('loop jump',jump_old,jump_new)
    assert jump_new<jump_old*.02
    assert c._music_cycle(p,1,o,.5,tmp_path,None)==(p,'not_needed')

def test_preview_full_mastering_and_fade(tmp_path):
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'; m=tmp_path/'m.wav'
    ff('-f','lavfi','-i','color=blue:size=320x180:rate=15','-t','1','-c:v','libx264',v)
    ff('-f','lavfi','-i','aevalsrc=0.05*sin(2*PI*400*t)*(1+2*gte(t\\,1)):s=48000:d=2',a)
    ff('-f','lavfi','-i','sine=frequency=1000:sample_rate=48000:duration=0.5',m)
    o=c.ComposeOptions(width=640,height=360,fps=15,normalize_chapters=True,music_path=str(m),music_crossfade=.05,music_fade=.5)
    full=c.compose_long_video([v],a,tmp_path/'full.mp4',o)
    preview=c.compose_long_video([v],a,tmp_path/'preview.mp4',o,preview_seconds=.8)
    assert full['music_cycle']==preview['music_cycle']=='crossfade'
    assert preview['mastering'][0]['cache_hit'] and full['mastering'][0]['gain_db']==preview['mastering'][0]['gain_db']
    assert preview['duration']==pytest.approx(.8,abs=.05)
    assert 'st=1.500000000' in c._mix_args(o,m,.8,2)[1][1]
