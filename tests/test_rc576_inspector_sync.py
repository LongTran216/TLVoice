import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

SOURCE=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')

def method(name):
    fn=next(n for n in ast.walk(ast.parse(SOURCE)) if isinstance(n,ast.FunctionDef) and n.name==name)
    scope={'parse_time':int,'Qt':NS(UserRole=0),'QMediaPlayer':NS(PlayingState=1)}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'main','exec'),scope)
    return scope[name]

def control(text, plain=False):
    c=Mock(); c.text.return_value=text; c.toPlainText.return_value=text; c.blockSignals.return_value=False
    return c

def test_original_unchanged_not_rewritten():
    obj=NS(_video_original_text=control(''),_video_original_label=Mock(),_video_current_label=control('Nội dung phụ đề'))
    method('_video_refresh_original_text')(obj,-1)
    obj._video_original_text.setPlainText.assert_not_called()
    obj._video_current_label.setText.assert_not_called()

def test_original_clears_stale_text():
    obj=NS(_video_original_text=control('old'),_video_original_label=Mock(),_video_current_label=control('Bản dịch'))
    method('_video_refresh_original_text')(obj,-1)
    obj._video_original_text.setPlainText.assert_called_once_with('')
    obj._video_current_label.setText.assert_called_once_with('Nội dung phụ đề')

def fixture(changed):
    items=[control(x) for x in ('0','1000','hello','10,20','role')]
    table=NS(item=lambda row,col:items[col]); start=control('0'); end=control('1000'); caption=control('old' if changed else 'hello')
    x=Mock(); x.value.return_value=0 if changed else 10; x.blockSignals.return_value=True
    y=Mock(); y.value.return_value=0 if changed else 20; y.blockSignals.return_value=False
    return NS(_video_selected_row=lambda:0,video_cues=table,video_start=start,video_end=end,video_caption_edit=caption,video_x=x,video_y=y,video_player=NS(position=lambda:0,playbackState=lambda:1),_video_refresh_original_text=Mock(),_video_refresh_caption_at=Mock())

def test_same_selection_does_not_reset_editor():
    obj=fixture(False); method('_video_select_cue')(obj)
    obj.video_caption_edit.setPlainText.assert_not_called(); obj.video_x.setValue.assert_not_called(); obj.video_y.setValue.assert_not_called()
    obj._video_refresh_caption_at.assert_called_once_with(0)

def test_changed_selection_restores_signal_state():
    obj=fixture(True); method('_video_select_cue')(obj)
    obj.video_caption_edit.setPlainText.assert_called_once_with('hello')
    obj.video_x.setValue.assert_called_once_with(10); obj.video_y.setValue.assert_called_once_with(20)
    assert [c.args for c in obj.video_x.blockSignals.call_args_list]==[(True,),(True,)]
    assert [c.args for c in obj.video_y.blockSignals.call_args_list]==[(True,),(False,)]
    obj._video_refresh_caption_at.assert_called_once_with(0)
