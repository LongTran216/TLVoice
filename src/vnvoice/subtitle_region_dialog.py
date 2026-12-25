"""Visual selector using the existing letterbox-aware region editor."""
from PySide6.QtCore import Qt, QTimer
from concurrent.futures import ThreadPoolExecutor
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QDoubleSpinBox,QDialogButtonBox,QComboBox,QMessageBox
from .subtitle_region_widget import SubtitleRegionWidget
from .video_ocr import region_preview


def select_region(parent, source, result):
    dialog=QDialog(parent); dialog.setWindowTitle('Chọn vùng phụ đề cứng'); dialog.resize(820,620)
    layout=QVBoxLayout(dialog)
    note=QLabel(f"Gợi ý từ {result['support']} khung hình có chữ khác nhau. Kiểm tra khung vàng." if result['support'] else 'Chưa xác định được vị trí tự động. Kéo khung vàng để chọn vùng chữ.')
    note.setWordWrap(True);layout.addWidget(note)
    canvas=SubtitleRegionWidget(dialog);layout.addWidget(canvas,1)
    coords=QLabel();layout.addWidget(coords)
    current=list(result['fractions']); size=[0,0]
    def update(x,y,w,h):
        current[:]=[x/size[0],y/size[1],w/size[0],h/size[1]]
        coords.setText('Vùng OCR: '+', '.join(f'{v:.3f}' for v in current))
    canvas.regionSelected.connect(update)
    def display(raw):
        pix=QPixmap()
        if not pix.loadFromData(raw): raise ValueError('Không đọc được ảnh xem trước')
        size[:]=[pix.width(),pix.height()];canvas.setFrame(pix)
        apply(current)
    def apply(fractions):
        from .video_ocr import roi_pixels
        box=roi_pixels(*size,fractions);canvas.setRegion(*box);update(*box)
    frame_bytes=[result['frame']]
    display(frame_bytes[0])
    row=QHBoxLayout();layout.addLayout(row)
    preset=QComboBox();preset.addItems(['Vùng hiện tại','Phía dưới','Giữa','Phía trên']);row.addWidget(preset,1)
    def choose(i):
        if i: apply([(.05,.65,.90,.34),(.05,.32,.90,.35),(.05,.03,.90,.30)][i-1])
    preset.currentIndexChanged.connect(choose)
    second=QDoubleSpinBox();second.setRange(0,result['duration']);second.setDecimals(2);second.setSuffix(' s');second.setValue(result['second']);row.addWidget(second)
    seek=QPushButton('Xem mốc');row.addWidget(seek)
    sample=QPushButton("Thử OCR");row.addWidget(sample)
    status=QLabel();status.setWordWrap(True);layout.addWidget(status)
    buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel);buttons.button(QDialogButtonBox.Ok).setText('Áp dụng vùng OCR');buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
    executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='ocr-preview')
    timer=QTimer(dialog);timer.setInterval(80)
    pending=[None,None]
    controls=(seek,sample,preset,second,canvas,buttons.button(QDialogButtonBox.Ok))
    def start(fn,done):
        if pending[0] is not None:return
        for widget in controls: widget.setEnabled(False)
        status.setText('Đang xử lý ảnh xem trước…')
        pending[:]=[executor.submit(fn),done];timer.start()
    def poll():
        future,done=pending
        if future is None or not future.done():return
        timer.stop();pending[:]=[None,None]
        for widget in controls: widget.setEnabled(True)
        try: done(future.result());status.clear()
        except Exception as exc: status.setText(str(exc))
    timer.timeout.connect(poll)
    def load():
        at=second.value()
        def done(raw):
            display(raw);frame_bytes[0]=raw
        start(lambda:region_preview(source,at),done)
    seek.clicked.connect(load)
    def test_sample():
        raw=frame_bytes[0];fractions=tuple(current)
        def compute():
            import io, numpy as np
            from PIL import Image
            from .video_ocr import tesseract_reader, roi_pixels
            with Image.open(io.BytesIO(raw)) as im:
                x,y,w,h=roi_pixels(*im.size,fractions)
                image=np.array(im.crop((x,y,x+w,y+h)).convert("L"))
            return tesseract_reader("chi_sim")(image)
        start(compute,lambda answer:QMessageBox.information(dialog,"OCR mẫu",answer[0] or "Không đọc được chữ tại mốc này."))
    sample.clicked.connect(test_sample)
    try:
        accepted=dialog.exec()==QDialog.Accepted
    finally:
        timer.stop();executor.shutdown(wait=False,cancel_futures=True)
    return tuple(current) if accepted else None
