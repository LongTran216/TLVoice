from pathlib import Path
import ast
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from vnvoice.completion_pipeline import CompletionPipeline

SRC=Path(__file__).resolve().parents[1]/'src/vnvoice/long_video_workspace.py'

def test_panel_visibility_and_scroll_wiring():
    code=SRC.read_text(); ast.parse(code)
    assert 'split.addWidget(source_scroll)' in code
    assert 'source_scroll.setWidget(source)' in code
    assert 'split.addWidget(settings_scroll)' in code and 'root.addWidget(export)' in code
    assert 'panel_toggles' not in code
    assert 'split.setStretchFactor(1,1)' in code

def test_advanced_options_and_preview_layout():
    code=SRC.read_text()
    for name in ('smart_compression','adaptive_fps'):
        assert f'form.addRow(self.{name})' in code
        assert f'basic.addRow(self.{name})' not in code
    assert 'row.addWidget(self.preview_time)' in code
    assert "layout_row.addStretch(1); button('Bố cục'" in code

def test_mode_reset_discards_stale_external_path():
    tree=ast.parse(SRC.read_text()); cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='LongVideoWorkspace')
    ns={}; exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='reset_preview_source'],type_ignores=[]),str(SRC),'exec'),ns)
    obj=SimpleNamespace(stop_preview=Mock(),_preview_path='old.mp4'); ns['reset_preview_source'](obj,1)
    obj.stop_preview.assert_called_once(); assert obj._preview_path==''

@pytest.mark.parametrize('before,after,changed,reason',[(10,10,False,'no_progress'),(10,0,False,'no_eligible_cues'),(10,3,True,'snapshot_changed'),(10,-1,False,'invalid_counts'),(10,3,False,'')])
def test_convergence_reason(before,after,changed,reason):
    run=CompletionPipeline(); assert run.continue_content(before,after,changed=changed)==(reason==''); assert run.content_stop_reason==reason

def test_batch_limit_reason():
    run=CompletionPipeline(); assert run.continue_content(10,9); assert run.continue_content(9,8); assert not run.continue_content(8,7); assert run.content_stop_reason=='batch_limit'
