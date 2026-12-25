import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from vnvoice.production_caption import vertical_plan

SOURCE=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()

def test_compact_position_controls():
    assert 'anchor_grid' not in SOURCE and 'video_position_anchor' not in SOURCE
    assert "QPushButton('Áp dụng X/Y')" in SOURCE
    assert "QPushButton('Đưa vào vùng an toàn')" in SOURCE
    assert 'self._video_apply_position(safe_only=True)' in SOURCE
    assert 'fields.addWidget(position_toggle); fields.addWidget(position_panel)' in SOURCE

def test_manual_position_does_not_load_qt_metrics():
    node=next(n for n in ast.walk(ast.parse(SOURCE)) if isinstance(n,ast.FunctionDef) and n.name=='_video_apply_position')
    node.decorator_list=[]
    ns={'__name__':'vnvoice.main','__package__':'vnvoice'}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'main.py','exec'),ns)
    item=Mock(); item.text.return_value='321,456'
    cues=Mock(); cues.rowCount.return_value=1; cues.currentRow.return_value=0; cues.item.return_value=item
    x,y=Mock(),Mock(); x.value.return_value=321; y.value.return_value=456
    obj=SimpleNamespace(_video_selected_row=Mock(return_value=0),video_cues=cues,video_x=x,video_y=y,_video_update_style_preview=Mock(),video_status=Mock())
    ns['_video_apply_position'](obj,scope_override='current')
    item.setText.assert_called_once_with('321,456')

def test_fit_counts_unicode_only_once(monkeypatch):
    import unicodedata
    original=unicodedata.category
    calls=[]
    def category(ch):
        calls.append(ch); return original(ch)
    monkeypatch.setattr(unicodedata,'category',category)
    policy=dict(vertical_unit='word',vertical_max_columns=1,vertical_auto_fit=True,vertical_height_percent=30)
    p=vertical_plan(' '.join(['Công']*40),policy,{'font_size':120})
    assert p.font_size<120 and len(p.columns[0].splitlines())==40
    assert len(calls)<=320
