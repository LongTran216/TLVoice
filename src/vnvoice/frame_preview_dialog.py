"""One decoded frame, no encoder, no secondary player or continuous timer."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QTextDocument, QTextOption, QTextCursor, QTextCharFormat
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QWidget, QCheckBox, QComboBox, QPushButton, QHBoxLayout, QSpinBox
from .frame_preview_geometry import preview_geometry, caption_guide, project_caption_position, stored_caption_position, preview_target, caption_preview_scale, decoded_display_size, blur_thumbnail_size
from .output_frame import FRAME_FIT_CHOICES


class FrameCanvas(QWidget):
    def __init__(self, image, target, fit, guide, caption=None, source_size=None):
        super().__init__(); self.image=image; self.source_size=source_size or (image.width(),image.height()); self.target=target; self.fit=fit; self.guide=guide
        self.caption=caption; self.dragging=False; self.caption_changed=False; self.on_move=None; self.safe=True; self.on_resize=None; self.resizing=False; self.handle=None; self.resize_origin=None
        self.setMinimumSize(200, 220)
    def frame_rect(self):
        w,h=self.target; scale=min(self.width()/w,self.height()/h)
        return QRectF((self.width()-w*scale)/2,(self.height()-h*scale)/2,w*scale,h*scale)
    def move_caption(self,event):
        frame=self.frame_rect(); pos=event.position()
        self.caption['position']=stored_caption_position((pos.x()-frame.x())/frame.width(),(pos.y()-frame.y())/frame.height())
        self.caption_changed=True; self.update()
        if self.on_move: self.on_move()
    def resize_caption(self,event):
        from .frame_preview_geometry import resized_caption_font
        start_y, start_size, height = self.resize_origin
        self.caption['style']['font_size']=resized_caption_font(start_size,event.position().y()-start_y,height)
        self.update()
        if self.on_resize: self.on_resize()
    def mousePressEvent(self,event):
        if self.caption and event.button()==Qt.LeftButton and self.handle is not None and self.handle.contains(event.position()):
            self.resizing=True; frame=self.frame_rect(); scale=caption_preview_scale(frame.width(),frame.height(),portrait_output=self.safe and self.target[1]>self.target[0]); self.resize_origin=(event.position().y(),self.caption['style']['font_size'],scale*1080); return
        if self.caption and event.button()==Qt.LeftButton and self.frame_rect().contains(event.position()):
            self.dragging=True; self.move_caption(event)
    def mouseMoveEvent(self,event):
        if self.resizing: self.resize_caption(event)
        elif self.dragging: self.move_caption(event)
    def mouseReleaseEvent(self,event):
        if self.resizing: self.resize_caption(event); self.resizing=False
        elif self.dragging: self.move_caption(event); self.dragging=False
    def paintEvent(self, event):
        p=QPainter(self); p.fillRect(self.rect(), QColor('#171a20'))
        w,h=self.target; frame=self.frame_rect()
        def rect(r, base):
            x,y,w,h=r; return QRectF(base.x()+x*base.width(),base.y()+y*base.height(),w*base.width(),h*base.height())
        source=QRectF(self.image.rect()); dims=self.source_size
        p.fillRect(frame, QColor('black')); p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.fit=='blur':
            crop,_=preview_geometry(dims,self.target,'cover')
            # Low resolution approximation, not the exact FFmpeg blur kernel.
            tiny=self.image.copy(rect(crop,source).toAlignedRect()).scaled(*blur_thumbnail_size(self.target),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
            p.drawImage(frame,tiny)
        crop,dest=preview_geometry(dims,self.target,self.fit)
        p.drawImage(rect(dest,frame),self.image,rect(crop,source))
        if self.guide and self.safe and h>w:
            pen=QPen(QColor('#67e8a5'),1.5,Qt.DashLine); p.setPen(pen); p.drawRect(rect(caption_guide(self.caption['style'].get('portrait_safe_preset','social') if self.caption else 'social'),frame))
        if self.caption:
            style=self.caption['style']; text=self.caption['text'] if h>w and self.safe else self.caption.get('landscape_text',self.caption['text'])
            source_text=text
            size=style.get('font_size',54)
            if h>w and self.safe:
                from .portrait_caption import portrait_fit
                text,size,_=portrait_fit(text,style,self.caption['duration'])
            nx,ny=project_caption_position(*self.caption['position'],self.target,source_text,style,self.caption['duration'],safe=self.safe)
            # Use the same logical font scale and precomputed line breaks as
            # the live overlay; do not introduce a second word-wrap policy.
            portrait=bool(self.safe and h>w)
            scale=caption_preview_scale(frame.width(),frame.height(),portrait_output=portrait)
            font=QFont(style.get('font_name','Arial')); font.setPixelSize(max(1,round(size*scale))); font.setBold(False)
            doc=QTextDocument(); doc.setDocumentMargin(0); doc.setDefaultFont(font)
            option=QTextOption(); option.setAlignment(Qt.AlignHCenter); option.setWrapMode(QTextOption.NoWrap)
            doc.setDefaultTextOption(option); doc.setPlainText(text)
            cursor=QTextCursor(doc); cursor.select(QTextCursor.Document)
            fmt=QTextCharFormat(); fmt.setForeground(QColor(style.get('color','#ffffff')))
            if style.get('outline',3)>0:
                pen=QPen(QColor(style.get('outline_color','#000000'))); pen.setWidthF(style.get('outline',3)*scale); pen.setJoinStyle(Qt.RoundJoin); fmt.setTextOutline(pen)
            cursor.mergeCharFormat(fmt); doc.adjustSize(); doc.setTextWidth(max(1.,doc.idealWidth()))
            measured=doc.size()
            bounds=QRectF(frame.x()+nx*frame.width()-measured.width()/2,frame.y()+ny*frame.height()-measured.height()/2,measured.width(),measured.height())
            self.handle=QRectF(bounds.center().x()-7,min(frame.bottom()-14,bounds.bottom()),14,14)
            p.save(); p.setClipRect(frame); p.translate(bounds.topLeft()); doc.drawContents(p); p.restore()
            p.save(); p.setClipRect(frame); p.setPen(QPen(QColor('#c4b5fd'),1,Qt.DashLine)); p.drawRect(bounds.intersected(frame)); p.fillRect(self.handle,QColor('#c4b5fd')); p.restore()
        p.end()


def show_frame_preview(parent, player, target, fit_combo, guide=False, size_combo=None, caption=None, on_position=None, scopes=None, on_applied=None):
    sink=player.videoSink() if player is not None else None
    frame=sink.videoFrame() if sink is not None else None
    image=frame.toImage() if frame is not None and frame.isValid() else None
    if image is None or image.isNull():
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.information(parent,'Bố cục khung hình','Hãy phát video nguồn và tạm dừng tại khung cần xem.'); return
    player.pause()
    source=decoded_display_size(image, player.videoOutput())
    target=preview_target(target,source)
    image=image.scaled(960,960,Qt.KeepAspectRatio,Qt.SmoothTransformation)
    dlg=QDialog(parent); dlg.setWindowTitle('Xem bố cục khung hình'); dlg.resize(520,640)
    layout=QVBoxLayout(dlg); note=QLabel('Ảnh tĩnh từ Preview hiện tại · Không mã hóa. Nền mờ và vùng chữ chỉ minh họa.'); note.setWordWrap(True); layout.addWidget(note)
    canvas=FrameCanvas(image,target,fit_combo.currentData(),guide,caption,source_size=source); layout.addWidget(canvas,1)
    sizes=QComboBox()
    if size_combo is not None:
        for i in range(size_combo.count()):
            value=size_combo.itemData(i)
            sizes.addItem(size_combo.itemText(i),value)
        sizes.setCurrentIndex(size_combo.currentIndex()); layout.addWidget(sizes)
    if caption:
        note.setText('Kéo chữ hoặc nhập X/Y (tọa độ chuẩn 1920 × 1080). Chọn phạm vi áp dụng; vùng an toàn có thể giới hạn vị trí xuất.')
        coords=QHBoxLayout(); layout.addLayout(coords)
        xspin=QSpinBox(); xspin.setRange(0,1920); yspin=QSpinBox(); yspin.setRange(0,1080)
        for label,spin,value in [('X',xspin,caption['position'][0]),('Y',yspin,caption['position'][1])]:
            coords.addWidget(QLabel(label)); spin.setValue(value); coords.addWidget(spin)
        reset=QPushButton('Đặt lại'); coords.addWidget(reset)
        original=tuple(caption['position'])
        def refresh_coords():
            for spin,value in zip((xspin,yspin),canvas.caption['position']):
                old=spin.blockSignals(True); spin.setValue(value); spin.blockSignals(old)
        canvas.on_move=refresh_coords
        def edit_coords():
            canvas.caption['position']=(xspin.value(),yspin.value()); canvas.caption_changed=True; canvas.update()
        xspin.valueChanged.connect(edit_coords); yspin.valueChanged.connect(edit_coords)
        def reset_coords():
            canvas.caption['position']=original; canvas.caption_changed=False; refresh_coords(); canvas.update()
        reset.clicked.connect(reset_coords)
        scope=QComboBox()
        for key,label,count in (scopes or [('current','Câu hiện tại',1)]):
            if count: scope.addItem(f'{label} · {count} câu',key)
        layout.addWidget(scope)
        original_size=caption['style']['font_size']
        fontrow=QHBoxLayout(); layout.addLayout(fontrow)
        fontrow.addWidget(QLabel('Cỡ chữ chung (toàn bộ)'))
        fontspin=QSpinBox(); fontspin.setRange(16,120); fontspin.setValue(original_size); fontrow.addWidget(fontspin)
        fitnote=QLabel(); fitnote.setWordWrap(True); layout.addWidget(fitnote)
        def update_fit_note():
            from .portrait_caption import portrait_fit
            _, effective, overflow=portrait_fit(canvas.caption['text'],canvas.caption['style'],canvas.caption['duration']) if canvas.safe and canvas.target[1]>canvas.target[0] else ('',fontspin.value(),False)
            fitnote.setText(f'Cỡ hiển thị: {effective}' + (' · Vượt vùng an toàn, nên chia câu.' if overflow else ''))
        def edit_size():
            canvas.caption['style']['font_size']=fontspin.value(); canvas.update(); update_fit_note()
        def sync_size():
            old=fontspin.blockSignals(True); fontspin.setValue(canvas.caption['style']['font_size']); fontspin.blockSignals(old); update_fit_note()
        canvas.on_resize=sync_size; fontspin.valueChanged.connect(edit_size); update_fit_note()
        reset.clicked.connect(lambda: fontspin.setValue(original_size))
    combo=QComboBox()
    for label,value in FRAME_FIT_CHOICES: combo.addItem(label,value)
    combo.setCurrentIndex(combo.findData(fit_combo.currentData())); layout.addWidget(combo)
    def change(): canvas.fit=combo.currentData() if canvas.safe else 'contain'; canvas.update()
    combo.currentIndexChanged.connect(change)
    check=QCheckBox('Hiện vùng an toàn phụ đề'); check.setChecked(guide); check.setVisible(target[1]>target[0]); layout.addWidget(check)
    def toggle(value): canvas.guide=value; canvas.update()
    check.toggled.connect(toggle)
    def resize_frame():
        value=sizes.currentData(); canvas.target=preview_target(value,source)
        canvas.safe=value is not None; combo.setEnabled(canvas.safe)
        canvas.fit=combo.currentData() if canvas.safe else 'contain'
        check.setVisible(canvas.safe and canvas.target[1]>canvas.target[0]); canvas.update()
        if caption: update_fit_note()
    sizes.currentIndexChanged.connect(resize_frame)
    if size_combo is not None: resize_frame()
    apply=QPushButton('Áp dụng bố cục'); layout.addWidget(apply)
    def save():
        if caption and on_position and (canvas.caption_changed or fontspin.value()!=original_size):
            if on_position(*canvas.caption['position'],scope.currentData() if canvas.caption_changed else None,fontspin.value() if fontspin.value()!=original_size else None) is False: return
        if on_applied is None:
            if size_combo is not None: size_combo.setCurrentIndex(sizes.currentIndex())
            fit_combo.setCurrentIndex(fit_combo.findData(combo.currentData()))
        else:
            # Apply the complete framing state before notifying either preview.
            controls = [fit_combo] + ([size_combo] if size_combo is not None else [])
            old = [control.blockSignals(True) for control in controls]
            try:
                if size_combo is not None: size_combo.setCurrentIndex(sizes.currentIndex())
                fit_combo.setCurrentIndex(fit_combo.findData(combo.currentData()))
            finally:
                for control, blocked in zip(controls, old): control.blockSignals(blocked)
            on_applied()
        dlg.accept()
    apply.clicked.connect(save); dlg.exec()
