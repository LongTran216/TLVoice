import ast
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock
from vnvoice.review_workspace import ReviewRow, summary

SOURCE=Path(__file__).parents[1]/'src/vnvoice/review_workspace_dialog.py'
def method(name, **env):
    node=next(n for n in ast.walk(ast.parse(SOURCE.read_text())) if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(SOURCE),'exec'),env)
    return env[name]

def test_hidden_row_cannot_be_auditioned():
    player=Mock(); table=Mock(); table.currentRow.return_value=0; table.isRowHidden.return_value=True
    ui=S(table=table,rows=[ReviewRow(0,100,'a','b')],player=player,audio_status=Mock())
    method('listen')(ui)
    player.listen.assert_not_called()

def test_filter_empty_stops_audio_and_clears_focus():
    table=Mock(); table.isRowHidden.return_value=True
    ui=S(table=table,rows=[ReviewRow(0,100,'a','b')],filter=S(currentData=lambda:'__warning__'),player=Mock(),audio_status=Mock(),refresh=Mock())
    method('filter_rows')(ui)
    table.setRowHidden.assert_called_once_with(0,True)
    table.setCurrentCell.assert_called_once_with(-1,-1)
    ui.player.finish.assert_called_once(); ui.refresh.assert_called_once()

def test_hidden_selected_count_is_visible_and_apply_retained():
    table=Mock(); table.currentRow.return_value=0; table.isRowHidden.return_value=True
    ui=S(table=table,rows=[ReviewRow(0,100,'a','b')],selected=lambda:[0],listen_button=Mock(),info=Mock(),apply=Mock(),apply_label='Áp dụng',alternatives={})
    method('refresh',summary=summary)(ui)
    assert '1 đã chọn đang ẩn' in ui.info.setText.call_args.args[0]
    ui.listen_button.setEnabled.assert_called_once_with(False)
    ui.apply.setEnabled.assert_called_once_with(True)

def test_filter_visible_sets_focus():
    table=Mock(); table.isRowHidden.side_effect=lambda i:i==0
    ui=S(table=table,rows=[ReviewRow(0,100,'a','b'),ReviewRow(100,200,'a','b','risk')],filter=S(currentData=lambda:'__warning__'),player=Mock(),audio_status=Mock(),refresh=Mock())
    method('filter_rows')(ui)
    table.setCurrentCell.assert_called_once_with(1,0); table.selectRow.assert_called_once_with(1)
