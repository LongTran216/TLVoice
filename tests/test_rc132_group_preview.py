from types import SimpleNamespace
from unittest.mock import Mock
import ast
from pathlib import Path
from vnvoice.video_tools import parse_time

ROOT = Path(__file__).parents[1]/'src/vnvoice'
def method(file, name):
    tree=ast.parse((ROOT/file).read_text(encoding='utf-8'))
    node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name)
    ns={'parse_time':parse_time}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),file,'exec'),ns)
    return ns[name]

def test_group_preview_caption_uses_temporary_intervals():
    items=[['00:00:01,000','00:00:02,000','first'],['00:00:03,000','00:00:04,000','second']]
    table=Mock();table.rowCount.return_value=2;table.item.side_effect=lambda r,c:SimpleNamespace(text=lambda:items[r][c])
    canvas=SimpleNamespace(drag=None,group_drag=({0,1},[(1000,2000),(3000,4000)],1000,500,1000))
    obj=SimpleNamespace(video_cues=table,pro_timeline=SimpleNamespace(canvas=canvas),_video_draw_caption=Mock(),_indexed_caption_row=Mock(return_value=-1))
    refresh=method('main.py','_video_refresh_caption_at')
    refresh(obj,2100);obj._video_draw_caption.assert_called_with('first',row=0)
    refresh(obj,4100);obj._video_draw_caption.assert_called_with('second',row=1)
    refresh(obj,1500);obj._video_draw_caption.assert_called_with('first',row=0)
    refresh(obj,2500);obj._video_draw_caption.assert_called_with('')
    obj._indexed_caption_row.assert_not_called()
    canvas.group_drag=None;refresh(obj,4100);obj._indexed_caption_row.assert_called_once_with(4100)
    obj._video_draw_caption.assert_called_with('')
    assert items[0][0]=='00:00:01,000'

def test_group_preview_emits_dragged_anchor_not_table_selection():
    canvas=SimpleNamespace(group_drag=({0,1},[(1000,2000),(3000,4000)],3000,500,3000),drag=None,selected=1,cues=[(0,1000,2000,'first',''),(1,3000,4000,'second','')],drag_preview=Mock())
    from vnvoice.timeline_math import CueViewportIndex
    canvas.cue_index = lambda: CueViewportIndex(canvas.cues)
    method('pro_timeline.py','preview_drag')(canvas)
    canvas.drag_preview.emit.assert_called_once_with(1,3500,4500,3500)

def test_finished_refreshes_committed_caption():
    obj=SimpleNamespace(_video_selected_row=Mock(return_value=1),pro_timeline=Mock(),video_cues=Mock(),video_player=Mock(),_video_refresh_caption_at=Mock())
    obj.video_player.position.return_value=1250
    method('main.py','_timeline_drag_finished')(obj)
    obj._video_refresh_caption_at.assert_called_once_with(1250)

def test_group_keyboard_uses_atomic_group_signal():
    from vnvoice.timeline_math import group_drag_delta
    Qt=SimpleNamespace(Key_Escape=0,Key_Left=1,Key_Right=2,ShiftModifier=4)
    fn=method('pro_timeline.py','keyPressEvent')
    fn.__globals__.update(Qt=Qt,group_drag_delta=group_drag_delta)
    canvas=SimpleNamespace(group_drag=None,drag=None,locked=False,SUBTITLE_TRACK_INDEX=2,hidden_tracks=set(),selected=0,group_rows={0,1},cues=[(0,100,200,'a',''),(1,400,600,'b','')],duration=1000,group_edit=Mock(),edit=Mock())
    event=SimpleNamespace(key=lambda:Qt.Key_Right,modifiers=lambda:0)
    fn(canvas,event);canvas.group_edit.emit.assert_called_once_with((0,1),100);canvas.edit.emit.assert_not_called()
