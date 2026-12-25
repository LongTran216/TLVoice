import shutil
import subprocess
from pathlib import Path

import pytest
from vnvoice import long_video_composer as c


def test_direct_concat_and_workspace(tmp_path, monkeypatch):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'; b=tmp_path/'b.wav'
    for args in [ ['-f','lavfi','-i','color=blue:size=320x180:rate=15','-t','1','-c:v','libx264',str(v)], *[['-f','lavfi','-i',f'sine=frequency={freq}:sample_rate=48000','-t','1.001',str(p)] for p,freq in [(a,400),(b,800)]] ]:
        subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=20)
    opt=c.ComposeOptions(width=640,height=360,fps=15,mono=False)
    info=c.inspect_composition([v],[a,b],opt)
    assert info['pcm_temp_mb']==pytest.approx((info['audio_seconds']*192000+256)/1e6)
    original=c._run; seen=[]
    def run(args,work,*rest,**kw):
        if '-c:a' in args and args[args.index('-c:a')+1]=='aac':
            files=list(work.glob('chapter-*.wav'))
            assert len(files)==2
            assert not list(work.glob('*.pcm'))
            assert any('narration.ffconcat' in x for x in args)
            seen.append(sum(p.stat().st_size for p in files))
        return original(args,work,*rest,**kw)
    monkeypatch.setattr(c,'_run',run)
    result=c.compose_long_video([v],[a,b],tmp_path/'out.mp4',opt)
    assert result['duration']==pytest.approx(2.002,abs=.025)
    assert len(seen)==1 and seen[0] < 2.01*192000+512
    assert not list(tmp_path.glob('.vnvoice-compose-*'))
    print('normalized WAV workspace bytes:',seen[0])


def test_audio_cache_shared_limit(tmp_path, monkeypatch):
    from vnvoice import composer_cycle_cache as cache
    monkeypatch.setattr(cache,'LIMIT',100)
    p=tmp_path/'src'; p.write_bytes(b'a'*60)
    root=tmp_path/'cache'
    cache.store(root,'a'*64,p,lambda:None,suffix='.pcm')
    cache.store(root,'b'*64,p,lambda:None,suffix='.wav')
    assert not list(root.glob('*.pcm'))
    assert sum(x.stat().st_size for x in root.glob('*.wav'))==60
