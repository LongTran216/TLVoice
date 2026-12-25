"""Paged audition-only review of all current suspect intervals."""
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QListWidget,QPushButton
from PySide6.QtCore import Qt
from .video_tools import srt_time

class ResidualReviewDialog(QDialog):
    PAGE=200
    def __init__(self,parent,rows,listen):
        super().__init__(parent)
        self.rows=rows;self.page=0;self.listen=listen
        self.setWindowTitle('Nghe vùng cần kiểm tra')
        screen=parent.screen().availableGeometry()
        self.resize(min(640,int(screen.width()*.90)),min(500,int(screen.height()*.85)))
        layout=QVBoxLayout(self)
        hint=QLabel('Nghe âm thanh gốc kèm ngữ cảnh. Vùng nghi thiếu không phải lời thoại đã xác nhận; không tự sửa phụ đề.')
        hint.setTextFormat(Qt.PlainText);hint.setWordWrap(True);layout.addWidget(hint)
        self.summary=QLabel();layout.addWidget(self.summary)
        self.listing=QListWidget();layout.addWidget(self.listing,1)
        bar=QHBoxLayout();layout.addLayout(bar)
        self.prev=QPushButton('Trang trước');self.next=QPushButton('Trang sau');self.play=QPushButton('Nghe vùng')
        close=QPushButton('Đóng')
        for button in (self.prev,self.next,self.play,close):bar.addWidget(button)
        self.prev.clicked.connect(lambda:self.change_page(-1));self.next.clicked.connect(lambda:self.change_page(1))
        self.play.clicked.connect(self.audition);close.clicked.connect(self.reject)
        self.listing.currentRowChanged.connect(lambda i:self.play.setEnabled(i>=0))
        self.listing.itemDoubleClicked.connect(lambda _:self.audition())
        self.refresh()
    def change_page(self,delta):
        self.page=max(0,min(max(0,(len(self.rows)-1)//self.PAGE),self.page+delta));self.refresh()
    def refresh(self):
        start=self.page*self.PAGE;end=min(len(self.rows),start+self.PAGE)
        self.listing.clear()
        for a,b,label in self.rows[start:end]:
            self.listing.addItem(f'{srt_time(a)} – {srt_time(b)} · {b-a} ms · {label}')
        self.summary.setText(f'{start+1 if end else 0}–{end}/{len(self.rows)} vùng')
        self.prev.setEnabled(start>0);self.next.setEnabled(end<len(self.rows));self.play.setEnabled(end>start)
        if end>start:self.listing.setCurrentRow(0)
    def audition(self):
        i=self.listing.currentRow()
        if i>=0:
            a,b,_=self.rows[self.page*self.PAGE+i]
            self.listen(a,b)
