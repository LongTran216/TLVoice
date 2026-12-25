from decimal import Decimal as D
from threading import Event
import pytest
from vnvoice import video_proxy as vp


def test_packet_gate_detects_internal_drift(monkeypatch):
    a=[D('0'),D('.040'),D('.080'),D('.120')]
    b=[D('0'),D('.045'),D('.075'),D('.120')]
    monkeypatch.setattr(vp,'_packet_timestamps',lambda path, **kw:a if path=='a' else b)
    assert not vp.packet_timing_compatible('a','b',4)
    b[:]=a
    assert vp.packet_timing_compatible('a','b',4)
    assert not vp.packet_timing_compatible('a','b',5)


def test_packet_gate_cancel_propagates():
    token=Event();token.set()
    with pytest.raises(InterruptedError): vp.packet_timing_compatible('a','b',4,cancel=token)


def test_packet_gate_failure_is_standalone_only(monkeypatch):
    def fail(*args,**kwargs): raise ValueError('bad timestamps')
    monkeypatch.setattr(vp,'_packet_timestamps',fail)
    assert not vp.packet_timing_compatible('a','b',4)


def test_partial_disk_thumbnail_cache_is_rebuilt(tmp_path, monkeypatch):
    import json
    from vnvoice import preview_cache as pc
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE',raising=False)
    p=tmp_path/'source';p.write_bytes(b'video'); calls=[]
    @pc.persistent_preview('thumbs')
    def extract(*args):
        calls.append(1);return [(100,b'\xff\xd8a'),(200,b'\xff\xd8b')]
    assert len(extract(p,1,0,300,2))==2
    target=next((tmp_path/'cache').glob('*.json'))
    target.write_text(json.dumps(json.loads(target.read_text())[:1]))
    assert len(extract(p,1,0,300,2))==2 and len(calls)==2
    assert len(extract(p,1,0,300,2))==2 and len(calls)==2


def test_real_packet_timing_mismatch(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):pytest.skip('FFmpeg unavailable')
    a=tmp_path/'a.mp4';b=tmp_path/'b.mp4'
    for p, filter_ in [(a,'null'),(b,"setpts=PTS+if(eq(N\\,2)\\,0.5/TB\\,0)")]:
        # use monotonic timestamp offset on second half instead of changing frame count
        if p==b: filter_='setpts=PTS+gte(N\\,2)*0.5/TB'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x90:rate=4','-frames:v','4','-vf',filter_,'-fps_mode','passthrough','-c:v','mpeg4',str(p)],check=True)
    assert vp.packet_timing_compatible(a,a,4)
    assert not vp.packet_timing_compatible(a,b,4)
