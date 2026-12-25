import ast
import shutil
import subprocess
import threading
from pathlib import Path
import pytest
from vnvoice.long_video_composer import ComposeOptions, compose_long_video, inspect_composition, _probe

ROOT=Path(__file__).parents[1]

@pytest.fixture(scope='module')
def media(tmp_path_factory):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    p=tmp_path_factory.mktemp('composer')
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','testsrc2=size=320x180:rate=24','-t','1.6','-c:v','libx264',str(p/'a.mp4'))
    ff('-f','lavfi','-i','color=blue:size=180x320:rate=30','-f','lavfi','-i','sine=frequency=300:sample_rate=48000','-t','1.1','-c:v','libx264','-c:a','aac',str(p/'b.mp4'))
    ff('-f','lavfi','-i','sine=frequency=1000:sample_rate=48000','-t','8.345',str(p/'audio.wav'))
    return p

OPT=ComposeOptions(width=640,height=360,fps=15)

def test_navigation_and_queue():
    code=(ROOT/'src/vnvoice/main.py').read_text(encoding='utf8')
    tree=ast.parse(code)
    assert 'Ghép video & audio' in code and 'self._tts_tab' not in code
    assert not any(isinstance(n,ast.Attribute) and n.attr in ('tts_output','tts_text','tts_project') for n in ast.walk(tree))
    assert 'if fn in (compose_long_video, inspect_composition)' in code
    assert 'self._last_audio_output = result' in code
    from vnvoice.workspace_core import rank_workspaces
    assert rank_workspaces([(0,'Ghép video & audio'),(2,'Sách & Tài liệu')],'tts')==[(2,'Sách & Tài liệu')]

@pytest.mark.parametrize('kwargs',[{'fps':0},{'width':333},{'codec':'copy'},{'volume':float('nan')},{'crf':51},{'audio_kbps':1}])
def test_invalid_options(kwargs):
    with pytest.raises(ValueError): ComposeOptions(**kwargs).validate()

def test_inspect(media):
    i=inspect_composition([media/'a.mp4',media/'b.mp4'],media/'audio.wav',OPT)
    assert i['cycles']==4 and i['audio_seconds']==pytest.approx(8.345,abs=.001)

@pytest.mark.parametrize('codec',['h264','hevc'])
def test_real_loop(media,codec):
    if codec=='hevc' and 'libx265' not in subprocess.check_output(['ffmpeg','-encoders'],stderr=subprocess.STDOUT,text=True): pytest.skip('libx265 unavailable')
    opts=ComposeOptions(width=640,height=360,fps=15,codec=codec)
    events=[]
    r=compose_long_video([media/'a.mp4',media/'b.mp4'],media/'audio.wav',media/(codec+'.mp4'),opts,progress=lambda a,b,c:events.append(a))
    assert r['duration']==pytest.approx(8.345,abs=.02)
    assert abs(r['video_duration']-8.345)<=1/15+.01
    assert events[0]==0 and events[-1]==100 and events==sorted(events)
    streams=_probe(r['path'])['streams']; assert len(streams)==2
    assert streams[0]['codec_name']==codec and streams[0]['width']==640 and streams[1]['channels']==1
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',r['path'],'-f','null','-'],check=True,timeout=30)

def test_preview_and_collision(media):
    p=media/'existing.mp4'; p.write_bytes(b'original')
    r=compose_long_video([media/'a.mp4'],media/'audio.wav',p,OPT,preview_seconds=.87)
    assert p.read_bytes()==b'original' and r['path']!=str(p)
    assert r['duration']==pytest.approx(.87,abs=.02)
    assert r['video_duration']==pytest.approx(.87,abs=.08)
    assert r['preview']

def test_loop_off_and_source_protection(media):
    o=ComposeOptions(width=640,height=360,fps=15,loop=False)
    with pytest.raises(ValueError,match='vòng lặp'): compose_long_video([media/'a.mp4'],media/'audio.wav',media/'short.mp4',o)
    r=compose_long_video([media/'a.mp4'],media/'audio.wav',media/'no-loop.mp4',o,preview_seconds=1)
    assert r['duration']==pytest.approx(1,abs=.03)
    with pytest.raises(ValueError,match='khác nguồn'): compose_long_video([media/'a.mp4'],media/'audio.wav',media/'a.mp4',OPT)

def test_cancel_no_partial(media):
    cancel=threading.Event(); target=media/'cancelled.mp4'
    def progress(a,b,c):
        if a>=70: cancel.set()
    with pytest.raises(InterruptedError): compose_long_video([media/'a.mp4'],media/'audio.wav',target,OPT,cancel=cancel,progress=progress)
    assert not target.exists() and not list(media.glob('.vnvoice-compose-*'))

def test_missing_audio_stream(media):
    with pytest.raises(ValueError,match='audio'): inspect_composition([media/'a.mp4'],media/'a.mp4',OPT)


def test_display_aspect_ratio_and_cover(media):
    src=media/'anamorphic.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=white:size=320x180:rate=24','-vf','setsar=2','-t','1','-c:v','libx264',str(src)],check=True,timeout=30)
    for fit in ('contain','cover'):
        o=ComposeOptions(width=640,height=360,fps=15,fit=fit,volume=1.5,mono=False)
        r=compose_long_video([src],media/'audio.wav',media/(fit+'.mp4'),o,preview_seconds=.8)
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',r['path'],'-frames:v','1','-f','rawvideo','-pix_fmt','gray','-'])
        assert len(raw)==640*360 and raw[180*640+320]>200
        assert (raw[10*640+320]<30 if fit=='contain' else raw[10*640+320]>200)
        assert _probe(r['path'])['streams'][1]['channels']==2
        assert r['estimated_full_bytes']>r['size_bytes']


def test_source_change_refuses_publication(media):
    import os
    narration=media/'changing.wav'; shutil.copyfile(media/'audio.wav',narration)
    target=media/'changing.mp4'; changed=False
    def progress(a,b,c):
        nonlocal changed
        if a>=70 and not changed:
            st=narration.stat(); os.utime(narration,ns=(st.st_atime_ns,st.st_mtime_ns+1_000_000_000)); changed=True
    with pytest.raises(RuntimeError,match='đã thay đổi'):
        compose_long_video([media/'a.mp4'],narration,target,OPT,progress=progress)
    assert not target.exists()


def test_stream_duration_preferred_to_container():
    from vnvoice.long_video_composer import _duration
    assert _duration({'streams':[{'codec_type':'video','duration_ts':2000,'time_base':'1/1000'}],'format':{'duration':'10'}},'video')==2
    assert _duration({'streams':[{'codec_type':'audio','tags':{'DURATION':'00:00:01.250000000'}}],'format':{'duration':'10'}},'audio')==1.25
