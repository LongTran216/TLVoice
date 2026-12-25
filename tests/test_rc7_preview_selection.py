import ast
from pathlib import Path
from unittest.mock import Mock
from types import SimpleNamespace
from vnvoice.video_tools import parse_time

TREE=ast.parse((Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8'))
def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    module=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
    ns={'parse_time':parse_time};exec(compile(module,'main.py','exec'),ns);return ns[name]

def test_playback_does_not_change_editor_selection():
    self=SimpleNamespace(video_player=Mock(),video_seek=Mock(),video_clock=Mock(),video_cues=Mock(),_video_refresh_caption_at=Mock())
    self.video_player.duration.return_value=5000
    self._video_project_duration=lambda:method('_video_project_duration')(self)
    method('_video_update_position')(self,1200)
    self.video_cues.selectRow.assert_not_called()
    self._video_refresh_caption_at.assert_called_once_with(1200)

def test_overlay_uses_active_row_not_selected():
    items=[['00:00:00,000','00:00:01,000','first'],['00:00:01,000','00:00:02,000','second']]
    table=Mock();table.rowCount.return_value=2;table.item.side_effect=lambda r,c:SimpleNamespace(text=lambda:items[r][c])
    self=SimpleNamespace(video_cues=table,_video_draw_caption=Mock())
    f=method('_video_refresh_caption_at');f(self,1000)
    assert self._video_active_caption_row==1
    self._video_draw_caption.assert_called_once_with('second',row=1)
    f(self,2000)
    assert self._video_active_caption_row==-1
    self._video_draw_caption.assert_called_with('')

def test_drag_cannot_change_other_selected_row():
    self=SimpleNamespace(video_x=Mock(),video_y=Mock(),video_cues=Mock(),video_player=Mock(),_video_active_caption_row=1,_video_refresh_caption_at=Mock(),_video_apply_position=Mock())
    self._video_selected_row=Mock(return_value=0)
    method('_video_overlay_moved')(self,50,100)
    self.video_x.setValue.assert_not_called()
    self._video_apply_position.assert_not_called()
