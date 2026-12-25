from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import ast
SRC=Path(__file__).resolve().parents[1]/'src/vnvoice/long_video_workspace.py'
def method(name,**ns):
    cls=next(n for n in ast.parse(SRC.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='LongVideoWorkspace')
    exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name],type_ignores=[]),str(SRC),'exec'),ns)
    return ns[name]
def test_restore_layout_wiring():
    # RC912 replaces independent panel visibility with an always-visible workspace.
    code=SRC.read_text()
    assert "decode_splitter_sizes('' if os.getenv('VNVOICE_SAFE_START')" in code
    assert 'panel_toggles' not in code
    for key in ('advanced_v2','source_output_preview'):
        assert f"value('composer/layout/{key}',False" in code
        assert f"setValue('composer/layout/{key}',opened)" in code

def test_layout_defaults_do_not_restore_old_expanded_options():
    code=SRC.read_text()
    assert "value('composer/layout/advanced'," not in code
    assert "value('composer/layout/live_frame'," not in code
    assert 'reset_workspace_layout' not in code

def test_invalidate_sample_only():
    for mode in (0,1,2):
        obj=SimpleNamespace(_revision=5,_preview_path='x.mp4',preview_mode=Mock(),reset_preview_source=Mock(),_refresh_pending=True)
        obj.preview_mode.currentIndex.return_value=mode
        method('invalidate_overview')(obj)
        assert obj._revision==6
        assert obj.reset_preview_source.call_count==int(mode==2)

def test_open_final_result_uses_only_final_path(tmp_path):
    p=tmp_path/'a.mp4'; p.touch()
    obj=SimpleNamespace(last_output=str(p),last_preview='different.mp4')
    desktop=Mock(); qurl=Mock(); qurl.fromLocalFile.side_effect=lambda x:x
    method('open_result',Path=Path,QDesktopServices=desktop,QUrl=qurl)(obj)
    desktop.openUrl.assert_called_once_with(str(p))

def test_stop_clears_path():
    obj=SimpleNamespace(_preview_path='old.mp4',_preview_player=None)
    method('stop_preview')(obj)
    assert obj._preview_path==''
