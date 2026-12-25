"""Low-resolution blur approximation using the existing multimedia sink.
No second decoder; frame conversion is throttled and disabled for other fits.
"""
from time import monotonic
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPixmap, QTransform
from PySide6.QtWidgets import QGraphicsPixmapItem
from .frame_preview_geometry import preview_geometry, decoded_display_size, blur_thumbnail_size


class BlurBackdrop:
    def __init__(self, video, clip):
        self.video = video
        self.sink = video.videoSink()
        self.item = QGraphicsPixmapItem(clip)
        self.item.setZValue(-1)
        self.item.setTransformationMode(Qt.SmoothTransformation)
        self.item.hide()
        self.target = None
        self.last = 0.
        self.sink.videoFrameChanged.connect(self.update)

    def clear(self):
        self.item.setPixmap(QPixmap())
        self.item.hide()
        self.last = 0.

    def configure(self, target, fit, width, height):
        self.target = target if fit == 'blur' else None
        self.width, self.height = width, height
        self.clear()
        if self.target:
            self.update(self.sink.videoFrame())

    def update(self, frame):
        if not self.target: return
        if not frame.isValid():
            self.clear(); return
        now = monotonic()
        if now-self.last < .12: return
        self.last = now
        image = frame.toImage()
        if image.isNull(): return
        crop, _ = preview_geometry(decoded_display_size(image, self.video), self.target,'cover')
        x,y,w,h = crop
        rect = QRectF(x*image.width(),y*image.height(),w*image.width(),h*image.height()).toAlignedRect()
        tiny = image.copy(rect).scaled(*blur_thumbnail_size(self.target),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
        self.item.setPixmap(QPixmap.fromImage(tiny))
        self.item.setTransform(QTransform.fromScale(self.width/tiny.width(), self.height/tiny.height()))
        self.item.show()
