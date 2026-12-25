"""Filter, audition or forward selected cue IDs to the bounded ASR review."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QGridLayout,QLabel,QComboBox,
    QPushButton,QListWidget,QListWidgetItem,QAbstractItemView)


class RiskDialog(QDialog):
    def __init__(self,parent,cues,rows,listen,can_verify,verify_reason=None):
        super().__init__(parent)
        self.setWindowTitle('Đối chiếu lời thoại')
        screen=parent.screen().availableGeometry()
        self.resize(min(740,int(screen.width()*.90)),min(495,int(screen.height()*.84)))
        self.request=None
        protected_ids={i for i,_,_,protected in rows if protected}
        layout=QVBoxLayout(self)
        label=QLabel('Gợi ý nghe lại, chưa kết luận sai. Câu khóa và karaoke chỉ được nghe.'); label.setWordWrap(True)
        layout.addWidget(label)
        category=QComboBox()
        category.addItems(['Tất cả']+sorted({r[1] for r in rows}))
        layout.addWidget(category)
        listing=QListWidget()
        listing.setUniformItemSizes(True)
        listing.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(listing)
        count=QLabel()
        layout.addWidget(count)
        bar=QGridLayout()
        layout.addLayout(bar)
        def button(title,fn):
            btn=QPushButton(title)
            btn.clicked.connect(lambda checked=False: fn())
            row,col=divmod(bar.count(),3)
            bar.addWidget(btn,row,col)
            return btn
        def current():
            item=listing.currentItem()
            return item.data(Qt.UserRole) if item is not None else None
        def selected():
            return {x.data(Qt.UserRole) for x in listing.selectedItems()}
        def choose(mode):
            ids=selected()-protected_ids if mode=='verify' else {current()}
            if ids and None not in ids:
                self.request=mode,ids
                self.accept()
        def play():
            i=current()
            if i is not None and 0<=cues[i].start_ms<cues[i].end_ms:
                listen(cues[i])
        button('Chọn toàn bộ',listing.selectAll)
        button('Bỏ chọn',listing.clearSelection)
        button('Nghe gốc',play)
        button('Đi tới câu',lambda:choose('jump'))
        verify=button('Kiểm chứng đã chọn',lambda:choose('verify'))
        verify.setEnabled(can_verify)
        if not can_verify:
            reason=verify_reason or 'Cần nguyên ngữ, Whisper và ngôn ngữ nguồn cụ thể, ngoài phiên duyệt tập trung.'
            verify.setToolTip(reason)
            note=QLabel(reason); note.setWordWrap(True); layout.addWidget(note)
        button('Đóng',self.reject)
        def refresh():
            ids=selected()
            eligible=ids-protected_ids
            count.setText(f'{listing.count()} cảnh báo · đã chọn {len(ids)} câu · {len(eligible)} có thể kiểm chứng')
            verify.setEnabled(can_verify and bool(eligible))
        def fill(*_):
            listing.blockSignals(True)
            try:
                listing.clear()
                for i,group,msg,protected in rows:
                    if category.currentIndex() and group!=category.currentText(): continue
                    marker=' · Chỉ nghe' if protected else ''
                    snippet=' '.join(cues[i].text[:70].split())
                    item=QListWidgetItem(f'{i+1} · {group}{marker} · {msg}   |   {snippet}')
                    item.setData(Qt.UserRole,i)
                    listing.addItem(item)
                if listing.count(): listing.setCurrentRow(0)
            finally:
                listing.blockSignals(False)
            refresh()
        listing.itemSelectionChanged.connect(refresh)
        listing.itemDoubleClicked.connect(lambda *_:play())
        category.currentIndexChanged.connect(fill)
        fill()
