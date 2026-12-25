import ast
from pathlib import Path
from types import SimpleNamespace
import pytest

MAIN = ((Path(__file__).parents[1] / "src/vnvoice/main.py").read_text(encoding="utf-8") + (Path(__file__).parents[1] / "src/vnvoice/main_widgets.py").read_text(encoding="utf-8"))

def test_status_does_not_compete_with_transport():
    assert "floating.addWidget(self.video_preview_state)" in MAIN
    assert "bar.addWidget(self.video_preview_state" not in MAIN
    for label in ("Phát / Tạm dừng", "Bật / tắt tiếng", "Ẩn / hiện phụ đề", "Toàn màn hình", "Vị trí phát video"):
        assert f"setAccessibleName('{label}')" in MAIN

def test_status_visibility_and_plain_text_without_qt():
    class Label:
        def __init__(self): pass
        def setWordWrap(self, value): self.wrap = value
        def setTextFormat(self, value): self.format = value
        def setMinimumWidth(self, value): pass
        def setSizePolicy(self, *args): pass
        def setText(self, value): self.text = value
        def setToolTip(self, value): self.tip = value
        def setVisible(self, value): self.visible = value
    node = next(n for n in ast.parse(MAIN).body if isinstance(n, ast.ClassDef) and n.name == "_PreviewStatusLabel")
    scope = dict(QLabel=Label, Qt=SimpleNamespace(PlainText=1), QSizePolicy=SimpleNamespace(Ignored=0,Preferred=1))
    exec(compile(ast.Module(body=[node],type_ignores=[]), "status", "exec"), scope)
    label = scope["_PreviewStatusLabel"]("Chưa chọn video")
    assert label.visible and label.wrap and label.format == 1
    label.setText("")
    assert not label.visible and not label.tip
    label.setText("<error> chi tiết")
    assert label.visible and label.text == label.tip == "<error> chi tiết"

def test_actual_qt_status(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QLabel, QSizePolicy
    from PySide6.QtCore import Qt
    app = QApplication.instance() or QApplication([])
    node = next(n for n in ast.parse(MAIN).body if isinstance(n, ast.ClassDef) and n.name == "_PreviewStatusLabel")
    scope = dict(QLabel=QLabel, Qt=Qt, QSizePolicy=QSizePolicy)
    exec(compile(ast.Module(body=[node],type_ignores=[]), "status", "exec"), scope)
    label = scope["_PreviewStatusLabel"]("Lỗi phát video")
    assert not label.isHidden()
    label.setText("")
    assert label.isHidden()
    label.setText("Proxy")
    assert not label.isHidden()
    label.close()
