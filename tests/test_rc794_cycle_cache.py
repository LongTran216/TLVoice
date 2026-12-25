import shutil
import subprocess
from dataclasses import replace
import pytest
from vnvoice import long_video_composer as c
from vnvoice import composer_cycle_cache as cache


def test_corrupt_cache(tmp_path):
    source=tmp_path/'source'; source.write_bytes(b'abc')
    root=tmp_path/'cache'; target=tmp_path/'target'
    cache.store(root,'key',source,lambda:None)
    assert cache.restore(root,'key',target,lambda:None)
    (root/'key.mp4').write_bytes(b'bad')
    assert not cache.restore(root,'key',target,lambda:None)
    assert not target.exists()


def test_real_reuse(tmp_path,monkeypatch):
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'
    for args in [ ['-f','lavfi','-i','testsrc2=size=320x180:rate=15','-t','1','-c:v','libx264',str(v)], ['-f','lavfi','-i','sine=frequency=400','-t','3',str(a)]]:
        subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=20)
    o=c.ComposeOptions(width=640,height=360,fps=15)
    calls=[]; original=c._run
    def run(args,*rest,**kw):
        calls.append(args); return original(args,*rest,**kw)
    monkeypatch.setattr(c,'_run',run)
    first=c.compose_long_video([v],a,tmp_path/'one.mp4',o)
    n=len(calls); calls.clear()
    second=c.compose_long_video([v],a,tmp_path/'two.mp4',replace(o,volume=.5))
    assert first['cycle_cache_hits']==0 and second['cycle_cache_hits']==1
    assert n==2 and len(calls)==1
    assert second['duration']==pytest.approx(3,abs=.05)
    third=c.compose_long_video([v],a,tmp_path/'three.mp4',replace(o,crf=26))
    assert third['cycle_cache_hits']==0
