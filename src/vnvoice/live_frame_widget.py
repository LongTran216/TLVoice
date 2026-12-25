"""Single Qt multimedia surface with a clipped, resizable output canvas."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPen
from PySide6.QtWidgets import QGraphicsView,QGraphicsScene,QGraphicsRectItem,QGraphicsItem,QFrame,QApplication
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from .live_frame import apply_surface

class LiveFrameView(QGraphicsView):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.canvas=QGraphicsScene(self); self.setScene(self.canvas)
        self.clip=QGraphicsRectItem(); self.clip.setPen(QPen(Qt.NoPen)); self.clip.setFlag(QGraphicsItem.ItemClipsChildrenToShape,True)
        self.canvas.addItem(self.clip)
        self.video_item=QGraphicsVideoItem(self.clip)
        from .live_frame_blur import BlurBackdrop
        self._blur_backdrop = BlurBackdrop(self.video_item, self.clip)
        self.source=(1920,1080); self.target=None; self.fit='contain'
        self.setFrameShape(QFrame.NoFrame); self.setStyleSheet('background: black; border: none;')
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setAlignment(Qt.AlignCenter)
        self.on_play_pause=None; self.on_fullscreen_toggle=None
        self._suppress_release=False
        self._click_timer=QTimer(self); self._click_timer.setSingleShot(True)
        self._click_timer.setInterval(QApplication.doubleClickInterval())
        self._click_timer.timeout.connect(self._play_pause)
        self.video_item.nativeSizeChanged.connect(self.native_changed)
        self.set_output_frame(None,'contain')
    def native_changed(self,size):
        if size.width()>0 and size.height()>0 and self.source!=(size.width(),size.height()):
            self.source=(size.width(),size.height()); self.set_output_frame(self.target,self.fit)
    def set_output_frame(self,target,fit):
        self.target=target; self.fit=fit
        width,height=apply_surface(self.video_item,self.clip,self.source,target or self.source,fit if target else 'contain')
        self._blur_backdrop.configure(target,fit,width,height)
        self.canvas.setSceneRect(0,0,width,height); self.fitInView(self.canvas.sceneRect(),Qt.KeepAspectRatio)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'canvas'): self.fitInView(self.canvas.sceneRect(),Qt.KeepAspectRatio)

    def _play_pause(self):
        if self.isVisible() and callable(self.on_play_pause): self.on_play_pause()

    def cancel_click(self):
        self._click_timer.stop(); self._suppress_release=False

    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton: self._suppress_release=False
        super().mousePressEvent(event)

    def mouseReleaseEvent(self,event):
        if event.button()==Qt.LeftButton and callable(self.on_play_pause):
            if not self._suppress_release: self._click_timer.start()
            self._suppress_release=False; event.accept(); return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.LeftButton and callable(self.on_fullscreen_toggle):
            self._click_timer.stop(); self._suppress_release=True
            self.on_fullscreen_toggle(); event.accept(); return
        super().mouseDoubleClickEvent(event)
