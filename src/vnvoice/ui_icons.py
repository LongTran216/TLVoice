"""Shared vector icons for the studio workspace."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QPainter, QPen, QColor, QPolygonF, QIcon

def studio_preview_icon(name, color="#effffc"):
    """Draw consistent vector-style media glyphs; independent of platform QStyle."""
    from PySide6.QtCore import QPointF
    pix = QPixmap(32, 32)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(color), 2.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(QColor(color))
    if name == 'play':
        painter.drawPolygon(QPolygonF([QPointF(11, 7), QPointF(25, 16), QPointF(11, 25)]))
    elif name == 'pause':
        painter.drawRoundedRect(10, 8, 4, 16, 1, 1)
        painter.drawRoundedRect(19, 8, 4, 16, 1, 1)
    elif name in ('volume', 'muted'):
        painter.drawPolygon(QPolygonF([QPointF(7, 13), QPointF(12, 13), QPointF(19, 7), QPointF(19, 25), QPointF(12, 19), QPointF(7, 19)]))
        painter.setBrush(Qt.NoBrush)
        if name == 'muted':
            painter.drawLine(23, 11, 29, 21)
            painter.drawLine(29, 11, 23, 21)
        else:
            painter.drawArc(17, 8, 13, 16, -65*16, 130*16)
    elif name == 'exit_fullscreen':
        painter.setBrush(Qt.NoBrush)
        for a,b,c,d in [(7,13,13,13),(13,13,13,7),(19,7,19,13),(19,13,25,13), (7,19,13,19),(13,19,13,25),(19,25,19,19),(19,19,25,19)]:
            painter.drawLine(a,b,c,d)
    elif name == 'fullscreen':
        painter.setBrush(Qt.NoBrush)
        for a,b,c,d in [(7,13,7,7),(7,7,13,7),(19,7,25,7),(25,7,25,13),
                        (7,19,7,25),(7,25,13,25),(19,25,25,25),(25,19,25,25)]:
            painter.drawLine(a,b,c,d)
    painter.end()
    return QIcon(pix)

def studio_nav_icon(name, color="#A8E9F4", selected_color="#ffffff"):
    """High contrast vector navigation icon drawn with native Qt primitives."""
    from PySide6.QtCore import QRectF, QPointF
    px = QPixmap(48, 48); px.fill(Qt.transparent)
    painter = QPainter(px); painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(color), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(Qt.NoBrush)
    if name == 'mic':
        painter.drawRoundedRect(QRectF(19, 7, 10, 22), 5, 5)
        painter.drawArc(QRectF(13, 13, 22, 23), 180*16, 180*16)
        painter.drawLine(24, 36, 24, 42); painter.drawLine(17, 42, 31, 42)
    elif name == 'library':
        for x,y in [(8,10),(18,7),(29,12)]: painter.drawRoundedRect(QRectF(x,y,9,28),2,2)
    elif name == 'video':
        painter.drawRoundedRect(QRectF(6, 11, 35, 28), 4, 4)
        painter.drawLine(6, 20, 41, 20)
        painter.drawPolygon(QPolygonF([QPointF(20,24),QPointF(20,34),QPointF(29,29)]))
    elif name == 'captions':
        painter.drawRoundedRect(QRectF(5,10,38,28),4,4)
        painter.drawLine(11,25,21,25); painter.drawLine(25,25,36,25)
        painter.drawLine(11,32,36,32)
    elif name == 'book':
        painter.drawLine(24,12,24,40)
        painter.drawRoundedRect(QRectF(5,9,19,30),3,3)
        painter.drawRoundedRect(QRectF(24,9,19,30),3,3)
    elif name == 'dialogue':
        painter.drawRoundedRect(QRectF(5,7,38,26),6,6)
        painter.drawLine(14,33,12,41); painter.drawLine(12,41,24,33)
        painter.drawLine(13,19,35,19); painter.drawLine(13,26,29,26)
    elif name == 'audio':
        for x,h in [(9,12),(17,24),(25,34),(33,20),(41,10)]:
            painter.drawLine(x,24-h//2,x,24+h//2)
    elif name == 'settings':
        painter.drawEllipse(QRectF(11,11,26,26)); painter.drawEllipse(QRectF(19,19,10,10))
        for x,y,xx,yy in [(24,4,24,10),(24,38,24,44),(4,24,10,24),(38,24,44,24)]: painter.drawLine(x,y,xx,yy)
    else:
        painter.drawRoundedRect(QRectF(8,7,32,34),4,4)
        for y in (16,24,32): painter.drawLine(14,y,34,y)
    painter.end()
    icon = QIcon(px)
    selected = QPixmap(px)
    tint = QPainter(selected)
    tint.setCompositionMode(QPainter.CompositionMode_SourceIn)
    tint.fillRect(selected.rect(), QColor(selected_color))
    tint.end()
    icon.addPixmap(selected, QIcon.Selected)
    return icon

