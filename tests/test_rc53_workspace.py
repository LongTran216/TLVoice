import pytest


def test_guide_search_and_timeline_drag(monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    pytest.importorskip('PySide6')
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from vnvoice.user_guide import UserGuide, TOPICS
    from vnvoice.pro_timeline import TimelineCanvas

    app = QApplication.instance() or QApplication([])
    guide = UserGuide()
    assert guide.topics.count() == len(TOPICS)
    guide.search.setText('nhieu vung')
    assert 'khung vàng' in guide.article.toPlainText()
    guide.search.setText('zznonexistent')
    assert guide.topics.count() == 0 and 'Không tìm' in guide.article.toPlainText()
    guide.search.clear()
    assert guide.topics.count() == len(TOPICS)

    canvas = TimelineCanvas()
    canvas.resize(900, canvas.height())
    canvas.duration = 8000
    canvas.cues = [(0, 1000, 3000, 'Câu thử', '')]
    canvas.show()
    app.processEvents()
    previews, edits = [], []
    canvas.drag_preview.connect(lambda *args: previews.append(args))
    canvas.edit.connect(lambda *args: edits.append(args))
    y = canvas.subtitle_band() + 8
    middle = QPoint(round(canvas.x(2000)), y)
    moved = QPoint(round(canvas.x(2500)), y)
    QTest.mousePress(canvas, Qt.LeftButton, pos=middle)
    QTest.mouseMove(canvas, moved)
    QTest.qWait(90)
    assert previews and previews[-1] == (0, 1500, 3500, 1500)
    assert not edits
    QTest.keyClick(canvas, Qt.Key_Escape)
    QTest.mouseRelease(canvas, Qt.LeftButton, pos=moved)
    assert not edits and canvas.drag is None
    edge = QPoint(int(canvas.x(3000))-1, y)
    final = QPoint(int(canvas.x(3500))-1, y)
    QTest.mousePress(canvas, Qt.LeftButton, pos=edge)
    QTest.mouseMove(canvas, final)
    QTest.qWait(90)
    assert previews[-1] == (0, 1000, 3500, 3499)
    QTest.mouseRelease(canvas, Qt.LeftButton, pos=final)
    assert edits == [(0, 1000, 3500)]
    canvas.close()
