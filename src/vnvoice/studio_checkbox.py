"""Shared native checkable button; no MainWindow dependency."""
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPainter, QPen, QPalette
from PySide6.QtWidgets import QToolButton, QSizePolicy

class StudioCheckBox(QToolButton):
    """Checkable compact control independent of QCheckBox::indicator/QSS conflicts."""
    def __init__(self, text='', parent=None):
        super().__init__(parent)
        self._label = text
        self.setAccessibleName(text)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.setObjectName("studioCustomCheck")
        self.setStyleSheet("QToolButton#studioCustomCheck { border: 0; background: transparent; padding: 0; min-width: 0; min-height: 0; }")
        self.setMinimumHeight(28)
        self.toggled.connect(lambda _: self.update())
        self.setToolTip(text)

    def sizeHint(self):
        fm = self.fontMetrics()
        return QSize(min(660, max(46, fm.horizontalAdvance(self._label)+34)), max(29, fm.height()+8))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        checked = self.isChecked()
        enabled = self.isEnabled()
        y = (self.height()-18)//2
        palette = self.palette()
        painter.setPen(QPen(palette.color(QPalette.Highlight if checked else QPalette.Mid), 1.6))
        painter.setBrush(palette.color(QPalette.Highlight if checked else QPalette.Base) if enabled else palette.color(QPalette.Mid))
        painter.drawRoundedRect(2, y, 18, 18, 4, 4)
        if checked:
            painter.setPen(QPen(palette.color(QPalette.HighlightedText), 2.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawLine(6, y+9, 10, y+13)
            painter.drawLine(10, y+13, 17, y+5)
        painter.setPen(palette.color(QPalette.Active if enabled else QPalette.Disabled, QPalette.WindowText))
        painter.drawText(self.rect().adjusted(28,0,-3,0), Qt.AlignVCenter|Qt.AlignLeft,
                         self.fontMetrics().elidedText(self._label, Qt.ElideRight, max(0,self.width()-32)))
        if self.hasFocus():
            painter.setPen(QPen(palette.color(QPalette.Highlight),1,Qt.DotLine))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(self.rect().adjusted(0,1,-1,-2),5,5)
        painter.end()
