"""Standalone responsive visual inspector window; worker keeps Qt event loop responsive."""
from __future__ import annotations
import sys
from pathlib import Path
from PySide6.QtCore import QObject, QThread, Signal, Qt
from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QLineEdit,QFileDialog,QSpinBox,QCheckBox,QTextEdit,QLabel,QScrollArea,QGridLayout,QMessageBox,QComboBox,QProgressBar
from PySide6.QtGui import QPixmap
from .visual_inspector import inspect_visual, ocr_diagnostics

class Worker(QObject):
    finished=Signal(object);failed=Signal(str);progressed=Signal(int,int,float)
    def __init__(self,path,count,ocr,lang):super().__init__();self.path=path;self.count=count;self.ocr=ocr;self.lang=lang
    def run(self):
        try:self.finished.emit(inspect_visual(self.path,samples=self.count,ocr=self.ocr,ocr_lang=self.lang,progress_callback=lambda i,n,t:self.progressed.emit(i,n,t)))
        except Exception as exc:self.failed.emit(str(exc))

class VisualInspector(QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle('VNVoice · Smart Visual Inspector 12.3.10');self.resize(1050,720);self.setMinimumSize(720,480)
        root=QVBoxLayout(self);top=QHBoxLayout();self.path=QLineEdit();self.path.setPlaceholderText('Chọn tệp video để kiểm tra phụ đề cứng');top.addWidget(self.path,1)
        browse=QPushButton('Chọn video');browse.clicked.connect(self.choose);top.addWidget(browse)
        self.count=QSpinBox();self.count.setRange(1,30);self.count.setValue(6);top.addWidget(QLabel('Khung hình'));top.addWidget(self.count)
        self.ocr=QCheckBox('OCR (Tesseract)');top.addWidget(self.ocr);self.lang=QComboBox();self.lang.addItems(['chi_sim+eng','chi_tra+eng','vie+eng','eng','chi_sim+chi_tra+vie+eng']);self.lang.setToolTip('Ngôn ngữ nhận dạng OCR');top.addWidget(self.lang)
        self.go=QPushButton('Phân tích');self.go.clicked.connect(self.start);top.addWidget(self.go);root.addLayout(top)
        self.engine=QLabel();root.addWidget(self.engine);self.refresh_engine()
        self.progress=QProgressBar();self.progress.setRange(0,1);self.progress.setValue(0);self.progress.setFormat('Sẵn sàng');root.addWidget(self.progress)
        self.status=QLabel('Chưa phân tích · Chỉ đọc, không thay đổi video');root.addWidget(self.status)
        scroll=QScrollArea();scroll.setWidgetResizable(True);self.gallery=QWidget();self.grid=QGridLayout(self.gallery);scroll.setWidget(self.gallery);root.addWidget(scroll,1)
        self.log=QTextEdit();self.log.setReadOnly(True);self.log.setMaximumHeight(110);root.addWidget(self.log)
        self.thread=None;self.worker=None
    def refresh_engine(self):
        state=ocr_diagnostics()
        langs=', '.join(state['languages']) or 'chưa có'
        self.engine.setText(f"OCR: {'Sẵn sàng' if state['ready'] else 'Chưa sẵn sàng'} | Tesseract: {state['tesseract_path'] or 'không tìm thấy'} | Ngôn ngữ: {langs}")
        self.engine.setWordWrap(True)

    def choose(self):
        name,_=QFileDialog.getOpenFileName(self,'Chọn video','','Video (*.mp4 *.mkv *.mov *.avi *.webm);;All files (*)')
        if name:self.path.setText(name)
    def start(self):
        path=self.path.text().strip()
        if not Path(path).is_file():QMessageBox.warning(self,'Đường dẫn','Không tìm thấy tệp video.');return
        self.refresh_engine();self.progress.setRange(0,self.count.value());self.progress.setValue(0);self.progress.setFormat('Đang phân tích: %v/%m khung hình');self.go.setEnabled(False);self.status.setText('Đang trích xuất khung hình...');self.thread=QThread(self);self.worker=Worker(path,self.count.value(),self.ocr.isChecked(),self.lang.currentText());self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run);self.worker.finished.connect(self.show_result);self.worker.failed.connect(self.show_error);self.worker.progressed.connect(self.update_progress)
        self.worker.finished.connect(self.thread.quit);self.worker.failed.connect(self.thread.quit)
        self.thread.finished.connect(self.worker.deleteLater);self.thread.finished.connect(self.thread.deleteLater);self.thread.finished.connect(self.reset_worker);self.thread.start()
    def update_progress(self,i,n,t):
        self.progress.setValue(i)
        self.status.setText(f'Đang xử lý khung hình {i}/{n} tại {t:.1f} giây')
    def reset_worker(self):
        self.thread=None;self.worker=None;self.go.setEnabled(True)
        self.progress.setFormat('Đã kết thúc: %v/%m khung hình')
    def show_error(self,error):self.status.setText('Không thể phân tích');self.log.setPlainText(error);self.progress.setFormat('Phân tích thất bại: %v/%m khung hình')
    def show_result(self,report):
        while self.grid.count():
            item=self.grid.takeAt(0)
            if item.widget():item.widget().deleteLater()
        for i,frame in enumerate(report['frames']):
            panel=QWidget();layout=QVBoxLayout(panel);layout.addWidget(QLabel(f"{frame['time_seconds']:.2f}s · {frame['status']}"))
            if frame['status']=='ok':
                picture=QLabel();picture.setAlignment(Qt.AlignCenter);picture.setPixmap(QPixmap(frame['image']).scaled(430,250,Qt.KeepAspectRatio,Qt.SmoothTransformation));layout.addWidget(picture)
                if 'ocr_text' in frame:layout.addWidget(QLabel(('OCR: '+frame['ocr_text'][:150]) or 'OCR: không phát hiện chữ'))
            else:layout.addWidget(QLabel(frame.get('error','Lỗi')))
            self.grid.addWidget(panel,i//2,i%2)
        self.status.setText('Hoàn tất · Phụ đề cứng: chưa xác định (cần kiểm tra ảnh)')
        self.log.setPlainText(f"Cảnh báo: {'; '.join(report.get('warnings', [])) or 'Không có'}\nOCR hoạt động: {report.get('ocr_enabled',False)}\nBáo cáo: {report['report_path']}\nKhung hình thành công: {sum(f['status']=='ok' for f in report['frames'])}/{len(report['frames'])}\nKhông kết luận có phụ đề cứng chỉ từ metadata/OCR.")

def main():
    app=QApplication.instance() or QApplication(sys.argv);win=VisualInspector();win.show();return app.exec()
if __name__=='__main__':raise SystemExit(main())
