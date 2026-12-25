from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import ast

SRC=Path(__file__).resolve().parents[1]/'src/vnvoice/long_video_workspace.py'


def method(name, **ns):
    cls=next(n for n in ast.parse(SRC.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='LongVideoWorkspace')
    exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name], type_ignores=[]), str(SRC), 'exec'), ns)
    return ns[name]


def test_preview_toolbar_strings_present():
    code=SRC.read_text()
    assert "self.preview_play=media_icon('play'" in code
    assert "self.preview_mute=media_icon('volume'" in code
    assert "self.preview_full=media_icon('fullscreen'" in code
    assert 'preview_transport_style' in code
    assert 'preview_modes' not in code and 'preview_more' not in code
    assert 'preview_restart' not in code and 'preview_stop' not in code


def test_update_preview_actions_labels_change_by_mode():
    update=method('update_preview_actions')
    obj=SimpleNamespace(preview_mode=Mock(),preview_hint=Mock(),sample_button=Mock(),clips=Mock(),audio=Mock(),_preview_path='',sample_is_current=lambda:False,sync_transport=Mock(),apply_monitor_audio=Mock())
    obj.clips.count.return_value=2
    obj.audio.count.return_value=5
    for mode, expected in ((0,'Nhấp đúp vào video để xem trước.'),(1,'Nhấp đúp vào audio để nghe thử.'),(2,'Nhấp đúp vào video để xem trước.')):
        obj.preview_mode.currentIndex.return_value=mode
        update(obj)
        obj.preview_hint.setText.assert_called_with(expected)


def test_open_clip_and_audio_auto_select_first_item():
    open_clip=method('open_clip', Qt=SimpleNamespace(UserRole=0))
    listen_audio=method('listen_audio', Qt=SimpleNamespace(UserRole=0))

    class Item:
        def __init__(self, value):
            self._value=value
        def data(self, role):
            return self._value

    clip_state={'first': True}
    clips=SimpleNamespace(count=lambda: 1, setCurrentRow=Mock())
    def current_clip():
        if clip_state['first']:
            clip_state['first']=False
            return None
        return Item('video.mp4')
    clips.currentItem=current_clip
    obj=SimpleNamespace(clips=clips, preview_mode=Mock(), start_preview=Mock())
    open_clip(obj)
    clips.setCurrentRow.assert_called_once_with(0)
    obj.preview_mode.setCurrentIndex.assert_called_once_with(0)
    obj.start_preview.assert_called_once_with('video.mp4', muted=True)

    audio_state={'first': True}
    audio=SimpleNamespace(count=lambda: 1, setCurrentRow=Mock())
    def current_audio():
        if audio_state['first']:
            audio_state['first']=False
            return None
        return Item('chapter.mp3')
    audio.currentItem=current_audio
    obj=SimpleNamespace(audio=audio, preview_mode=Mock(), start_preview=Mock())
    listen_audio(obj)
    audio.setCurrentRow.assert_called_once_with(0)
    obj.preview_mode.setCurrentIndex.assert_called_once_with(1)
    obj.start_preview.assert_called_once_with('chapter.mp3')
