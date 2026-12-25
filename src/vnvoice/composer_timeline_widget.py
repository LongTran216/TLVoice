"""Compact read-only source timeline with click-to-open source blocks."""
from pathlib import Path
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QColor, QPixmap
from PySide6.QtWidgets import QWidget
from .composer_timeline import boundaries, seek_target, cursor, TimelineViewport, visible_indices, visible_waveform_buckets, cursor_repaint_regions
from .composer_overview import duration_text
from .composer_detail_store import DetailStore


class ComposerTimeline(QWidget):
    openSource=Signal(int,int)
    seekSource=Signal(int,int,int)
    def __init__(self,parent=None):
        super().__init__(parent); self.tracks=[]; self.active=None; self.visuals={}; self.details=DetailStore(); self.viewport=TimelineViewport(); self.follow=False
        self.setFixedHeight(66); self.setAccessibleName('Timeline nguồn và chương audio'); self.hide()
        self.setToolTip('Một chu kỳ video và toàn bộ chương audio; không phải timeline MP4 cuối. Nhấp để tua · Ctrl+cuộn để zoom · Cuộn để dịch ngang.')

    def clear(self):
        self.tracks=[]; self.active=None; self.visuals={}; self.details.clear(); self.viewport.reset(); self.hide()

    def load(self,info,paths):
        self.clear()
        try:
            tracks=[(boundaries(info[key]),tuple(str(p) for p in paths[i])) for i,key in enumerate(('video_details','audio_details'))]
            if any(len(e)<2 or len(e)!=len(p)+1 for e,p in tracks): return
        except (ValueError,TypeError,KeyError,OverflowError): return
        self.tracks=tracks; self.visual_paths=[[str(Path(path).resolve()) for path in paths] for _,paths in tracks]; self.show(); self.update()

    def set_visuals(self,visuals):
        self.visuals={}
        for (mode,path),data in visuals.items():
            if mode==0:
                pix=QPixmap()
                if pix.loadFromData(data,'JPEG'): self.visuals[(mode,path)]=pix
            else: self.visuals[(mode,path)]=data
        self.update()

    def set_details(self,result):
        for (mode,path,a,b),data in result.items():
            if mode==0:
                pix=QPixmap()
                if not pix.loadFromData(data,'JPEG'): continue
                data=pix
            self.details.put((mode,path,a,b),data)
        self.update()

    def set_position(self,mode,path,ms):
        active=None
        if 0<=mode<len(self.tracks) and path:
            edges,paths=self.tracks[mode]; pos=cursor(edges,paths,path,ms)
            if pos is not None: active=(mode,pos)
        if self.active!=active:
            old=self.active; self.active=active
            total=self.total_duration(); before=self.viewport.window(total)
            if active and self.follow: self.viewport.reveal(total,active[1])
            after=self.viewport.window(total)
            if before != after:
                self.update()
            else:
                for rect in cursor_repaint_regions(old,active,*after,75,max(1,self.width()-80)):
                    self.update(*rect)

    def total_duration(self):
        return max((e[-1] for e,_ in self.tracks),default=0)

    def zoom_by(self,factor,anchor=.5):
        self.viewport.scale(self.total_duration(),factor,anchor); self.update()

    def reset_zoom(self):
        self.viewport.reset(); self.update()

    def set_follow(self,enabled):
        self.follow=bool(enabled)
        if self.follow and self.active: self.viewport.reveal(self.total_duration(),self.active[1]); self.update()

    def wheelEvent(self,event):
        if not self.tracks: event.ignore(); return
        delta=event.angleDelta(); ticks=(delta.y() or delta.x())/120
        if not ticks: event.ignore(); return
        if event.modifiers() & Qt.ControlModifier:
            self.zoom_by(1.25**max(-8,min(8,ticks)),(event.position().x()-75)/max(1,self.width()-80))
        elif self.viewport.zoom>1:
            self.viewport.scroll(self.total_duration(),-ticks*.15); self.update()
        else: event.ignore(); return
        event.accept()

    def paintEvent(self,event):
        if not self.tracks: return
        p=QPainter(self); left=75; width=max(1,self.width()-left-5); total=self.total_duration(); start,span=self.viewport.window(total)
        dirty=event.rect(); lo=max(left,dirty.left()-2); hi=min(left+width,dirty.right()+2)
        for i,(edges,paths) in enumerate(self.tracks):
            y=5+30*i
            if dirty.bottom()<y or dirty.top()>=y+24: continue
            p.setPen(self.palette().text().color()); p.drawText(QRectF(0,y,73,24),Qt.AlignVCenter,('Video' if i==0 else 'Audio'))
            p.fillRect(QRectF(left,y,width,24),self.palette().alternateBase().color())
            p.save(); p.setClipRect(QRectF(left,y,width,24))
            if hi < lo:
                p.restore(); continue
            visible_start=start+(lo-left)*span/width; visible_end=start+(hi-left)*span/width
            for j in visible_indices(edges,visible_start-.001,visible_end+.001):
                a,b=edges[j:j+2]
                x=left+width*(a-start)/span; w=width*(b-a)/span
                p.fillRect(QRectF(x,y,max(0,w-.5),24),QColor('#615486' if i==0 else '#31746f').lighter(112 if j%2 else 100))
                visual=self.visuals.get((i,self.visual_paths[i][j]))
                if visual is not None and w>8:
                    if i==0:
                        tw=min(w-1,visual.width()*24/max(1,visual.height()))
                        p.drawPixmap(QRectF(x,y,tw,24),visual,QRectF(visual.rect()))
                    else:
                        p.setPen(QColor('#b0e7dd'))
                        for xx,peak in visible_waveform_buckets(visual,x,w-1,lo,hi, bucket_width=w):
                            amp=peak*10
                            p.drawLine(QRectF(xx,y+12-amp,0,2*amp).topLeft(),QRectF(xx,y+12-amp,0,2*amp).bottomLeft())
                details=self.details.ranges(i,self.visual_paths[i][j],(start-a)*1000,(start+span-a)*1000)
                for da,db,data in details:
                    dx=left+width*(a+da/1000-start)/span; dw=width*(db-da)/1000/span
                    if dw>1:
                        p.fillRect(QRectF(dx,y,dw,24),QColor('#615486' if i==0 else '#31746f'))
                        if i==0:
                            tw=min(dw,data.width()*24/max(1,data.height()))
                            p.drawPixmap(QRectF(dx+(dw-tw)/2,y,tw,24),data,QRectF(data.rect()))
                        else:
                            p.setPen(QColor('#b0e7dd'))
                            for xx,peak in visible_waveform_buckets(data,dx,dw,lo,hi):
                                amp=peak*10
                                p.drawLine(QRectF(xx,y+12-amp,0,2*amp).topLeft(),QRectF(xx,y+12-amp,0,2*amp).bottomLeft())
                if w>45 and visual is None and not details:
                   p.setPen(QColor('#ffffff')); p.drawText(QRectF(x+2,y,w-4,24),Qt.AlignCenter,str(j+1))
            if self.active and self.active[0]==i:
                x=left+width*(self.active[1]-start)/span; p.fillRect(QRectF(x,y,2,24),QColor('#ffffff'))
            p.restore()
        p.end()

    def mousePressEvent(self,event):
        if event.button()!=Qt.LeftButton or not self.tracks: return
        x,y=event.position().x(),event.position().y(); width=self.width()-80
        i=int((y-5)//30)
        if width<=0 or x<75 or x>=75+width or i not in (0,1) or not 0<=y-5-30*i<24: return
        start,span=self.viewport.window(self.total_duration()); target=seek_target(self.tracks[i][0],start+(x-75)*span/width)
        if target is not None: self.seekSource.emit(i,*target)
