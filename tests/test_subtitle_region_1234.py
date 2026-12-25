import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPixmap
from PySide6.QtCore import QPoint
from vnvoice.subtitle_region_widget import SubtitleRegionWidget


def test_letterbox_native_coordinates():
    app = QApplication.instance() or QApplication([])
    widget = SubtitleRegionWidget()
    widget.resize(600, 400)
    widget.setFrame(QPixmap(1920,1080))
    rect = widget._image_rect()
    assert rect.width() == 600
    assert rect.height() == 338
    assert widget._to_native(QPoint(rect.x(),rect.y())) == (0,0)
    right,bottom = widget._to_native(QPoint(rect.right(),rect.bottom()))
    assert 1910 <= right < 1920 and 1070 <= bottom < 1080
    widget.setRegion(720,960,480,75)
    assert widget._selection == (720,960,480,75)
