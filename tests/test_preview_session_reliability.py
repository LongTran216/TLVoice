"""Execute the actual controller methods with minimal fake Qt interfaces (no GUI dependency)."""
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

SOURCE = Path(__file__).parents[1] / 'src/vnvoice/main.py'
TREE = ast.parse(SOURCE.read_text(encoding='utf-8'))

class URL:
    def __init__(self, path=''): self.path = path
    @classmethod
    def fromLocalFile(cls, path): return cls(path)
    def toLocalFile(self): return self.path
    def isEmpty(self): return not self.path

class Player:
    InvalidMedia=1; EndOfMedia=2; PlayingState=3; LoadedMedia=4; BufferedMedia=5
    def __init__(self): self.url=URL(); self.status=0; self.duration_ms=0; self.pos=0; self.playing=False; self.sources=[]
    def source(self): return self.url
    def mediaStatus(self): return self.status
    def setSource(self,url): self.url=url;self.sources.append(url.path);self.status=0
    def stop(self): self.playing=False
    def pause(self): self.playing=False
    def play(self): self.playing=True
    def playbackState(self): return self.PlayingState if self.playing else 0
    def duration(self): return self.duration_ms
    def isSeekable(self): return self.duration_ms > 0
    def position(self): return self.pos
    def setPosition(self,p): self.pos=p

class Field:
    def __init__(self,text=''): self.value=text
    def text(self): return self.value
    def setText(self,v): self.value=v
    def clear(self): self.value=''

names=['_video_reset_session','_video_open_preview','_video_toggle_play','_video_seek_to','_video_duration_ready','_video_apply_pending_seek','_video_project_duration','_video_detach_proxy','_video_switch_proxy']
methods=[n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name in names]
node=ast.ClassDef(name='Controller',bases=[],keywords=[],body=methods,decorator_list=[])
mod=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
ns={'Path':Path,'QUrl':URL,'QMediaPlayer':Player,'QMessageBox':SimpleNamespace(Yes=1,No=0,question=lambda *a:1,warning=lambda *a:None)}
exec(compile(mod,str(SOURCE),'exec'),ns)
Controller=ns['Controller']

def controller(path):
    c=Controller();c.video_source=Field(str(path));c.video_player=Player();c.video_cues=Mock();c.video_cues.rowCount.return_value=0
    c.video_status=Field();c.video_preview_state=Field();c.video_ai_status=Field();c.video_voice_bindings=object()
    c._video_refresh_speaker_voices=Mock();c._video_draw_caption=Mock();c._video_update_position=Mock();c.video_seek=Mock()
    for name in ('video_srt','video_caption_edit','video_start','video_end','video_clock','video_narration'): setattr(c,name,Field())
    return c

def test_open_video_runs_real_reset(tmp_path):
    path=tmp_path/'视频.mp4';path.touch();c=controller(path)
    assert c._video_open_preview() is True
    assert c.video_player.source().toLocalFile()==str(path.resolve())
    assert c._video_loaded_path==str(path.resolve())
    c._video_refresh_speaker_voices.assert_called_once()
    c.video_cues.setRowCount.assert_called_once_with(0)
    c._video_toggle_play();assert c.video_player.playing

def test_reload_same_source_preserves_cues(tmp_path):
    p=tmp_path/'v.mp4';p.touch();c=controller(p);c._video_open_preview();c.video_cues.setRowCount.reset_mock()
    c.video_cues.rowCount.return_value=7
    c.video_player.status=Player.InvalidMedia
    assert c._video_open_preview()
    assert c.video_player.sources[-2:]==['',str(p.resolve())]
    assert c._video_open_preview(force=True)
    c.video_cues.setRowCount.assert_not_called()

def test_source_path_not_attached_is_repaired(tmp_path):
    p=tmp_path/'v.mp4';p.touch();c=controller(p);c._video_loaded_path=str(p.resolve());c.video_cues.rowCount.return_value=5
    c._video_toggle_play();assert c.video_player.playing and c.video_player.url.path==str(p.resolve())
    c.video_cues.setRowCount.assert_not_called()

def test_seek_deferred_until_duration(tmp_path):
    p=tmp_path/'v.mp4';p.touch();c=controller(p);c._video_open_preview();c._video_seek_to(900)
    assert c.video_player.pos==0
    c.video_player.duration_ms=500;c._video_duration_ready(500)
    assert c.video_player.pos==500 and c._video_pending_seek is None

def test_missing_source_does_not_clear_or_play(tmp_path):
    c=controller(tmp_path/'missing.mp4');c._video_toggle_play()
    assert not c.video_player.playing and not c.video_player.sources
    c.video_cues.setRowCount.assert_not_called()

def test_hybrid_path_and_cc_guards():
    src=SOURCE.read_text(encoding='utf-8')
    from vnvoice.fusion_review import preferred_srt_path
    from pathlib import Path
    target=Path('sample.review.json')
    assert preferred_srt_path(target, {}).name=='sample.review.display.srt'
    assert preferred_srt_path(target, {'matches':[], 'fusion_preference':'visual'}).name=='sample.review.display.srt'
    assert preferred_srt_path(target, {'matches':[], 'fusion_preference':'speech'}).name=='sample.review.speech.srt'
    # RC30 removed Hybrid GUI; retain library path tests and preview guards.
    assert 'preferred_srt_path(target, result)' not in src
    assert 'not self.video_cc_button.isChecked()' in src
    assert 'self._video_show_editor()' in src


def test_proxy_switch_keeps_source_and_original_duration(tmp_path):
    from vnvoice.proxy_session import ProxySession
    from vnvoice.media_integrity import source_signature
    p=tmp_path/'v.mp4';p.write_bytes(b'original');q=tmp_path/'proxy.mp4';q.write_bytes(b'proxy')
    c=controller(p);c._video_open_preview();c.video_cues.setRowCount.reset_mock()
    c.video_proxy_button=Field();c.video_player.duration_ms=2000;c.video_player.pos=800
    c._video_proxy_session=ProxySession(str(p.resolve()),str(q.resolve()),source_signature(p),source_signature(q),2000,1280,720)
    assert c._video_switch_proxy(True)
    assert c._video_loaded_path==str(p.resolve()) and c.video_source.text()==str(p)
    assert c.video_player.url.path==str(q.resolve())
    c.video_player.duration_ms=2020;c._video_duration_ready(2020)
    assert c.video_player.pos==800 and c._video_project_duration()==2000
    c._video_toggle_play();assert c.video_player.playing and c.video_player.url.path==str(q.resolve())
    c.video_cues.setRowCount.assert_not_called()
    assert c._video_switch_proxy(False)
    c.video_player.duration_ms=2000;c._video_duration_ready(2000)
    assert c.video_player.url.path==str(p.resolve()) and c.video_player.pos==800
    assert not c._video_proxy_active


def test_proxy_changed_is_not_attached(tmp_path):
    from vnvoice.proxy_session import ProxySession
    from vnvoice.media_integrity import source_signature
    p=tmp_path/'v.mp4';p.write_bytes(b'original');q=tmp_path/'proxy.mp4';q.write_bytes(b'proxy')
    c=controller(p);c._video_open_preview();c.video_proxy_button=Field()
    c._video_proxy_session=ProxySession(str(p.resolve()),str(q.resolve()),source_signature(p),source_signature(q),2000,1280,720)
    q.write_bytes(b'modified')
    assert not c._video_switch_proxy(True)
    assert c._video_proxy_session is None and c.video_player.url.path==str(p.resolve())


def test_invalid_active_proxy_preserves_seek(tmp_path):
    from vnvoice.proxy_session import ProxySession
    from vnvoice.media_integrity import source_signature
    p=tmp_path/'v.mp4';p.write_bytes(b'original');q=tmp_path/'proxy.mp4';q.write_bytes(b'proxy')
    c=controller(p);c._video_open_preview();c.video_proxy_button=Field()
    c.video_player.duration_ms=2000;c.video_player.pos=800
    c._video_proxy_session=ProxySession(str(p.resolve()),str(q.resolve()),source_signature(p),source_signature(q),2000,1280,720)
    assert c._video_switch_proxy(True)
    c._video_duration_ready(2000)
    c.video_player.pos=1200
    q.write_bytes(b'changed')
    assert c._video_open_preview()
    assert not c._video_proxy_active and c.video_player.url.path==str(p.resolve())
    assert c._video_pending_seek==1200
    c._video_duration_ready(2000)
    assert c.video_player.pos==1200
