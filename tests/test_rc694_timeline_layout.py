from pathlib import Path
import ast
ROOT = Path(__file__).parents[1] / "src/vnvoice"
T = (ROOT / "pro_timeline.py").read_text(encoding="utf-8")
M = (ROOT / "main.py").read_text(encoding="utf-8")
def test_separate_transport():
    assert "self.command_bar = bar" in T
    assert "transport.addWidget(b)" in T
    assert "transport.addWidget(tracks)" in T
    assert "layout.addLayout(bar)\n        layout.addLayout(transport)" in T
    assert "timeline_tools.insertWidget(0, commands)" in M
    assert "timeline_tools.insertWidget(1, recovery_button)" in M
def test_selection_scroll_separated():
    assert "info.addWidget(self.selection_info, 1)" in T
    assert "layout.addWidget(self.scroll)" in T
    assert "info.addWidget(self.scroll" not in T
def test_panel_header_not_stretched():
    assert "self.timeline_toggle.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)" in M
    assert "panel_bar.insertWidget(0, self.timeline_toggle)" in M
    assert "panel_bar.addStretch(1)" in M
def test_syntax():
    ast.parse(T)
    ast.parse(M)
