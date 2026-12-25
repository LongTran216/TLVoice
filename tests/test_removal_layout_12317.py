from pathlib import Path

def test_compact_workspace_layout():
    source = (Path(__file__).resolve().parents[1] / "src/vnvoice/main.py").read_text(encoding="utf-8")
    tab = source.split("    def _subtitle_removal_tab(self):", 1)[1].split("    def _subtitle_format_time", 1)[0]
    assert "root.addWidget(main, 1)" in tab
    assert "main.setMaximumHeight(565)" not in tab
    assert "ins.addStretch(1)" in tab
    assert "pv.addStretch(1)" in tab
    assert "main.setChildrenCollapsible(False)" in tab
