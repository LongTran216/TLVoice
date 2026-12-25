"""Editable subtitle mask in source-pixel coordinates, with letterbox-aware mapping."""
from PySide6.QtCore import Qt, QRect, Signal
from PySide6.QtGui import QPainter, QPen, QColor, QPixmap
from PySide6.QtWidgets import QWidget, QSizePolicy

class SubtitleRegionWidget(QWidget):
    regionSelected = Signal(int,int,int,int)
    def __init__(self,parent=None):
        super().__init__(parent)
        self._region_editing=True
        self._image=QPixmap(); self._other_regions=[]; self._selection=None; self._origin=None; self._action=None
        self.setMinimumHeight(180); self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setToolTip('Kéo bên trong để di chuyển; kéo góc/cạnh để đổi kích thước; phím mũi tên để dịch 1 px (Shift: 10 px)')
    def setRegionEditingEnabled(self, enabled):
        self._region_editing=bool(enabled)
        self._origin=None;self._action=None
        self.update()
    def hasHeightForWidth(self):
        return False

    def heightForWidth(self, width):
        if not self._image.isNull() and self._image.width() > 0:
            return max(1, round(width * self._image.height() / self._image.width()))
        return max(1, round(width * 9 / 16))

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(800, 450)

    def setFrame(self,pixmap):
        self._image=pixmap; self._selection=None; self.updateGeometry(); self.update()
    def setOtherRegions(self, rows):
        self._other_regions=list(rows);self.update()
    def _image_rect(self):
        if self._image.isNull():return QRect()
        scale=min(self.width()/self._image.width(),self.height()/self._image.height())
        w=max(1,round(self._image.width()*scale));h=max(1,round(self._image.height()*scale))
        return QRect((self.width()-w)//2,(self.height()-h)//2,w,h)
    def _to_native(self,point):
        r=self._image_rect()
        if r.isNull():return None
        return (max(0,min(self._image.width(),round((point.x()-r.x())*self._image.width()/r.width()))),
                max(0,min(self._image.height(),round((point.y()-r.y())*self._image.height()/r.height()))))
    def setRegion(self,x,y,w,h):
        if self._image.isNull():self._selection=(x,y,w,h)
        else:self._selection=self._clamp(x,y,w,h)
        self.update()
    def _clamp(self,x,y,w,h):
        iw,ih=self._image.width(),self._image.height()
        x=max(0,min(int(x),iw-2));y=max(0,min(int(y),ih-2))
        return x,y,max(2,min(int(w),iw-x)),max(2,min(int(h),ih-y))
    def _hit(self,p):
        if not self._selection:return 'new'
        x,y,w,h=self._selection
        r=self._image_rect();tol=max(4,round(9*self._image.width()/max(1,r.width())))
        if not (x-tol<=p[0]<=x+w+tol and y-tol<=p[1]<=y+h+tol):return 'new'
        left=abs(p[0]-x)<=tol;right=abs(p[0]-(x+w))<=tol
        top=abs(p[1]-y)<=tol;bottom=abs(p[1]-(y+h))<=tol
        if left and top:return 'nw'
        if right and top:return 'ne'
        if left and bottom:return 'sw'
        if right and bottom:return 'se'
        if left:return 'w'
        if right:return 'e'
        if top:return 'n'
        if bottom:return 's'
        return 'move'
    def mousePressEvent(self,event):
        if not self._region_editing or event.button()!=Qt.LeftButton or not self._image_rect().contains(event.position().toPoint()):return
        self.setFocus();self._origin=self._to_native(event.position().toPoint());self._start=self._selection
        self._action=self._hit(self._origin)
    def mouseMoveEvent(self,event):
        if not self._region_editing or self._origin is None:return
        p=self._to_native(event.position().toPoint());ox,oy=self._origin;dx=p[0]-ox;dy=p[1]-oy
        if self._action=='new' or self._start is None:
            x,y=min(ox,p[0]),min(oy,p[1]);w,h=abs(dx),abs(dy)
        else:
            x,y,w,h=self._start;a=self._action
            if a=='move':
                x=max(0,min(x+dx,self._image.width()-w));y=max(0,min(y+dy,self._image.height()-h))
            else:
                l,t,r,b=x,y,x+w,y+h
                if 'w' in a:l=min(r-2,max(0,l+dx))
                if 'e' in a:r=max(l+2,min(self._image.width(),r+dx))
                if 'n' in a:t=min(b-2,max(0,t+dy))
                if 's' in a:b=max(t+2,min(self._image.height(),b+dy))
                x,y,w,h=l,t,r-l,b-t
        if w>=2 and h>=2:self._selection=self._clamp(x,y,w,h);self.update()
    def mouseReleaseEvent(self,event):
        if not self._region_editing or self._origin is None:return
        self.mouseMoveEvent(event);self._origin=None;self._action=None
        self._emit()
    def keyPressEvent(self,event):
        if not self._region_editing or not self._selection or self._image.isNull():return super().keyPressEvent(event)
        d=10 if event.modifiers() & Qt.ShiftModifier else 1
        dx={Qt.Key_Left:-d,Qt.Key_Right:d}.get(event.key(),0)
        dy={Qt.Key_Up:-d,Qt.Key_Down:d}.get(event.key(),0)
        if not dx and not dy:return super().keyPressEvent(event)
        x,y,w,h=self._selection
        self._selection=(max(0,min(x+dx,self._image.width()-w)),max(0,min(y+dy,self._image.height()-h)),w,h)
        self.update();self._emit()
    def _emit(self):
        if self._selection:self.regionSelected.emit(*self._selection)
    def paintEvent(self,event):
        painter=QPainter(self);painter.fillRect(self.rect(),QColor('#101827'))
        r=self._image_rect()
        if r.isNull():
            painter.setPen(QColor('#cbd5e1'));painter.drawText(self.rect(),Qt.AlignCenter,'Chọn video để xem trước · Kéo Timeline để chuyển khung hình');return
        painter.drawPixmap(r,self._image)
        if not self._region_editing:return
        for number,(x,y,w,h) in self._other_regions:
            box=QRect(r.x()+round(x*r.width()/self._image.width()),r.y()+round(y*r.height()/self._image.height()),max(1,round(w*r.width()/self._image.width())),max(1,round(h*r.height()/self._image.height())))
            painter.setPen(QPen(QColor('#38bdf8'),2));painter.drawRect(box);painter.drawText(box.adjusted(4,2,0,0),Qt.AlignTop|Qt.AlignLeft,str(number))
        if not self._selection:return
        x,y,w,h=self._selection
        rx=r.x()+round(x*r.width()/self._image.width());ry=r.y()+round(y*r.height()/self._image.height())
        rw=max(1,round(w*r.width()/self._image.width()));rh=max(1,round(h*r.height()/self._image.height()))
        painter.fillRect(QRect(rx,ry,rw,rh),QColor(245,158,11,45))
        painter.setPen(QPen(QColor('#fbbf24'),2));painter.drawRect(QRect(rx,ry,rw,rh))
        painter.setBrush(QColor('#fbbf24'))
        for px in (rx,rx+rw//2,rx+rw):
            for py in (ry,ry+rh//2,ry+rh):
                if px==rx+rw//2 and py==ry+rh//2:continue
                painter.drawRect(QRect(px-4,py-4,8,8))
