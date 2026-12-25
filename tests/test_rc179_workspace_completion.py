import json
from pathlib import Path
import pytest
from vnvoice.audiobook_timeline import load_timeline, locate, clock
from vnvoice.proxy_session import ProxySession
from vnvoice.media_integrity import source_signature
from vnvoice.video_proxy import timeline_compatible


def manifest(tmp_path):
    for name in ['a.wav','c.mp3']: (tmp_path/name).write_bytes(b'audio')
    data={'status':'completed','chapter_timeline':[
        dict(index=1,title='Một',file='a.wav',start_ms=0,end_ms=1000),
        dict(index=3,title='Ba',file='c.mp3',start_ms=1000,end_ms=2500)]}
    p=tmp_path/'audiobook.json';p.write_text(json.dumps(data));return p,data


def test_timeline_seek_and_selected_chapters(tmp_path):
    p,_=manifest(tmp_path); rows=load_timeline(p)
    assert [x.index for x in rows]==[1,3]
    assert locate(rows,-1)==(0,0)
    assert locate(rows,999)==(0,999)
    assert locate(rows,1000)==(1,0)
    assert locate(rows,9000)==(1,1499)
    assert clock(3661000)=='01:01:01'


@pytest.mark.parametrize('change',[{'start_ms':1001},{'end_ms':999},{'index':1},{'file':'../other.wav'},{'file':'C:\\a.wav'},{'file':'other.txt'},{'index':True}])
def test_timeline_reject_invalid(tmp_path,change):
    p,data=manifest(tmp_path);data['chapter_timeline'][1].update(change);p.write_text(json.dumps(data))
    with pytest.raises((ValueError,OSError)):load_timeline(p)


def test_timeline_reject_incomplete_and_missing(tmp_path):
    p,data=manifest(tmp_path); data['status']='running';p.write_text(json.dumps(data))
    with pytest.raises(ValueError):load_timeline(p)
    data['status']='completed';p.write_text(json.dumps(data));(tmp_path/'a.wav').unlink()
    with pytest.raises(OSError):load_timeline(p)


def test_timeline_reject_external_symlink(tmp_path):
    folder=tmp_path/'book';folder.mkdir();p,data=manifest(folder)
    outside=tmp_path/'other.wav';outside.write_bytes(b'x');(folder/'a.wav').unlink()
    try:(folder/'a.wav').symlink_to(outside)
    except OSError:pytest.skip('symlink not supported')
    with pytest.raises(ValueError):load_timeline(p)


def test_proxy_session_validates_source_and_proxy(tmp_path):
    a=tmp_path/'a.mp4';b=tmp_path/'b.mp4';a.write_bytes(b'a');b.write_bytes(b'b')
    report=dict(source=str(a),path=str(b),duration=2.0,source_signature=source_signature(a),proxy_signature=source_signature(b),timeline_compatible=True,source_width=1280,source_height=720)
    session=ProxySession.from_report(report,a,2000)
    assert session.valid(a) and not session.valid(b)
    with pytest.raises(ValueError):ProxySession.from_report(report,a,2100)
    with pytest.raises(ValueError):ProxySession.from_report(dict(report,timeline_compatible=False),a,2000)
    b.write_bytes(b'changed');assert not session.valid(a)
    with pytest.raises(ValueError):ProxySession.from_report(report,a,2000)


def test_proxy_timing_gate():
    meta=dict(start_time='0.000',avg_frame_rate='24/1',r_frame_rate='24/1',nb_frames='48',sample_aspect_ratio='1:1')
    a=dict(width=1280,height=720,duration=2,video_timing=meta)
    b=dict(width=960,height=540,duration=2,video_timing=meta)
    assert timeline_compatible(a,b)
    for change in [{'sample_aspect_ratio':'2:1'},{'nb_frames':'47'},{'start_time':'0.1'},{'r_frame_rate':'25/1'},{'side_data_list':[{'rotation':90}]},{'avg_frame_rate':'0/0'}]:
        assert not timeline_compatible(a,dict(b,video_timing=dict(meta,**change)))
    assert not timeline_compatible(a,dict(b,width=540,height=960))
    assert not timeline_compatible(a,dict(b,duration=2.1))


def test_proxy_audio_timing_gate():
    meta=dict(start_time='0',avg_frame_rate='24/1',r_frame_rate='24/1',nb_frames='48',sample_aspect_ratio='1:1')
    a=dict(width=1280,height=720,duration=2,video_timing=meta,audio_timing=[dict(start_time='0',duration='2')])
    b=dict(width=960,height=540,duration=2.02,video_timing=meta,audio_timing=[dict(start_time='0',duration='2.02')])
    assert timeline_compatible(a,b)
    assert not timeline_compatible(a,dict(b,audio_timing=[dict(start_time='0.03',duration='2')]))
    assert not timeline_compatible(a,dict(b,audio_timing=[]))


def test_real_proxy_timeline_metadata(tmp_path):
    import shutil,subprocess
    from vnvoice.video_proxy import create_preview_proxy
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    a=tmp_path/'source.mp4'; b=tmp_path/'proxy.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=1280x720:rate=24','-f','lavfi','-i','sine=frequency=440','-t','2','-c:v','mpeg4','-c:a','aac',str(a)],check=True)
    stamp=source_signature(a)
    report=create_preview_proxy(a,b)
    assert report['timeline_compatible'] and source_signature(a)==stamp
    assert ProxySession.from_report(report,a,2000).valid(a)
