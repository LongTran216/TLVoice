import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src/vnvoice/main.py"
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))

def method(name):
    return next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name == name)

def test_track_context_hides_style_only_on_transition():
    m=method("_video_inspect_track")
    guard=next(n for n in ast.walk(m) if isinstance(n,ast.If) and "self._video_context_kind != track" in ast.unparse(n.test))
    assert "setTabVisible(1, False)" in ast.unparse(guard)
    assert "setCurrentIndex(0)" in ast.unparse(guard)

def test_explicit_style_and_cue_selection_restore_tab():
    for name in ("_open_video_options","_video_select_cue"):
        assert "setTabVisible(1, True)" in ast.unparse(method(name))
    assert "setTabText(0, 'Nội dung')" in ast.unparse(method("_video_select_cue"))

def test_gap_navigation_compact():
    assert "gap_nav.addWidget(_CompactCommandBar(*gap_buttons))" in SOURCE.read_text(encoding="utf-8")
