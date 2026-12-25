from pathlib import Path
import ast
M = (Path(__file__).parents[1] / "src/vnvoice/main.py").read_text(encoding="utf-8")

def test_all_inspector_scrolls_allow_overflow():
    for name in ("cue_scroll", "subtitle_scroll", "self._video_track_fields"):
        assert f"{name}.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)" in M
    for name in ("fields", "subtitle_layout", "track_fields"):
        assert f"{name}.setSizeConstraint(QLayout.SetMinimumSize)" in M

def test_narrow_inspector():
    assert "subtitle_scroll.setMinimumHeight(0)" in M
    assert "inspector_box.setMinimumWidth(240)" in M
    for name in ("video_start", "video_end"):
        assert f"self.{name}.setMinimumWidth(0)" in M
        assert f"self.{name}.setMaximumWidth(170)" not in M

def test_volume_action_initialized_before_first_refresh():
    start = M.index("def update_preview_volume")
    end = M.index("self._video_gap_asr_btn = QToolButton()", start)
    part = M[start:end]
    assert part.index("self._video_track_action_btn = QToolButton()") < part.index("        update_preview_volume()")

def test_syntax():
    ast.parse(M)
