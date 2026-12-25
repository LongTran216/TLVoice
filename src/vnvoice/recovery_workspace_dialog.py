"""RC662 recovery workspace: selection, audition and transparent decoder budgets."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                               QComboBox, QGridLayout, QCheckBox, QListWidget, QListWidgetItem, QAbstractItemView)
from .recovery_workspace import priority_indices
from .recovery_policy import TOTAL_LIMITS, POLICIES


def _time(ms):
    seconds, milli = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02}.{milli:03}'


class RecoveryWorkspaceDialog(QDialog):
    def __init__(self, parent, rows, listen, *, music=False):
        super().__init__(parent)
        self.rows=rows; self.music=music
        self.setWindowTitle('Phục hồi lời thoại')
        screen=parent.screen().availableGeometry()
        self.resize(min(660,int(screen.width()*.92)),min(540,int(screen.height()*.88)))
        root=QVBoxLayout(self); root.setContentsMargins(10,10,10,10); root.setSpacing(6)
        hint=QLabel('Chọn vùng cần xử lý. Vùng sát biên có thể lệch timecode hoặc thiếu từ.' if not music else 'Nghe đối chiếu để phân biệt lời hát, nhạc nền và nhiễu.')
        hint.setWordWrap(True); root.addWidget(hint)
        self.summary=QLabel(); self.summary.setWordWrap(True); root.addWidget(self.summary)
        self.listing=QListWidget(); self.listing.setSelectionMode(QAbstractItemView.SingleSelection); self.listing.setWordWrap(True)
        root.addWidget(self.listing,1)
        for a,b,kind in rows:
            tag='Âm thanh ứng viên' if music else 'Sát biên · xem timecode' if kind=='edge' else 'Nghi thiếu lời'
            item=QListWidgetItem(f'{_time(a)} – {_time(b)}  |  {(b-a)/1000:.2f}s  |  {tag}')
            item.setFlags(item.flags()|Qt.ItemIsUserCheckable); item.setCheckState(Qt.Unchecked); self.listing.addItem(item)
        bar=QGridLayout(); bar.setSpacing(5)
        for i,(text,fn) in enumerate((
            ('Ưu tiên',lambda: self.choose(priority_indices(rows))),
            ('Chọn tất cả',lambda: self.choose(set(range(len(rows))))),
            ('Bỏ chọn',lambda: self.choose(set())),
        )):
            button=QPushButton(text); button.clicked.connect(lambda checked=False,f=fn:f())
            bar.addWidget(button,0,i)
        self.listen_button=QPushButton('Nghe vùng')
        self.listen_button.clicked.connect(lambda: listen(*rows[self.listing.currentRow()][:2]) if 0<=self.listing.currentRow()<len(rows) else None)
        self.listing.currentRowChanged.connect(lambda row: self.listen_button.setEnabled(0<=row<len(rows)))
        self.listen_button.setEnabled(False)
        bar.addWidget(self.listen_button,0,3)
        if not music:
            missing=QPushButton('Chỉ chọn vùng nghi thiếu')
            missing.setToolTip('Chọn tất cả vùng Nghi thiếu lời; bỏ chọn vùng Sát biên.')
            missing.clicked.connect(lambda: self.choose({i for i,row in enumerate(rows) if row[2]=='isolated'}))
            bar.addWidget(missing,1,0,1,4)
        root.addLayout(bar)
        self.mode=QComboBox()
        for label,key in [('Nhanh','fast'),('Cân bằng','balanced'),('Chuyên sâu','deep')]: self.mode.addItem(label,key)
        self.mode.setToolTip('Nhanh: một lượt theo cụm. Cân bằng: cụm + ngữ cảnh thật. Chuyên sâu: đối chứng thêm khi cần.')
        self.mode.setCurrentIndex(1 if music else 2)
        mode_bar=QHBoxLayout(); mode_bar.addWidget(QLabel("Chế độ")); mode_bar.addWidget(self.mode,1); root.addLayout(mode_bar)
        self.process_all=QCheckBox('Xử lý hết vùng đã chọn theo từng nhóm')
        self.process_all.setChecked(not music)
        self.process_all.setVisible(not music)
        root.addWidget(self.process_all)
        self.process_all.toggled.connect(self.refresh)
        self.budget=QLabel(); self.budget.setWordWrap(True); root.addWidget(self.budget)
        footer=QHBoxLayout(); cancel=QPushButton('Đóng'); cancel.clicked.connect(self.reject); footer.addWidget(cancel)
        self.start=QPushButton('Nhận dạng vùng đã chọn'); self.start.clicked.connect(self.accept); footer.insertStretch(0,1); footer.addWidget(self.start); root.addLayout(footer)
        for button in self.findChildren(QPushButton):
            button.setStyleSheet('QPushButton { padding: 4px 9px; min-height: 0px; min-width: 0px; margin: 0px; }')
        self.listing.itemChanged.connect(self.refresh); self.mode.currentIndexChanged.connect(self.refresh)
        self.choose(priority_indices(rows)); self.listing.setCurrentRow(0 if rows else -1)
    def indices(self):
        return {i for i in range(self.listing.count()) if self.listing.item(i).checkState()==Qt.Checked}
    def choose(self, indices):
        old=self.listing.blockSignals(True)
        try:
            for i in range(self.listing.count()): self.listing.item(i).setCheckState(Qt.Checked if i in indices else Qt.Unchecked)
        finally: self.listing.blockSignals(old)
        self.refresh()
    def refresh(self,*_):
        indices=self.indices(); ms=sum(self.rows[i][1]-self.rows[i][0] for i in indices)
        self.summary.setText(f'Đã chọn {len(indices)}/{len(self.rows)} vùng · {ms/1000:.2f}s đích · còn {len(self.rows)-len(indices)} vùng chưa chọn')
        mode=self.mode.currentData()
        calls,seconds=(POLICIES[mode].calls,POLICIES[mode].seconds) if self.music else TOTAL_LIMITS[mode]
        if self.process_all.isChecked() and not self.music:
            from .selected_gap_recovery import selected_batches
            from .dialogue_recovery import split_ranges
            groups=len(list(selected_batches(list(split_ranges([self.rows[i][:2] for i in sorted(indices)],minimum=100))))) if indices else 0
            self.budget.setText(f'{groups} nhóm · tối đa {calls} ASR / {seconds}s âm thanh mỗi nhóm. Chuyên sâu dùng ngữ cảnh thật; vùng chưa có lời vẫn giữ lại.')
        else:
            self.budget.setText(f'Tối đa {calls} lượt ASR / {seconds}s âm thanh (gồm ngữ cảnh). Vùng vượt giới hạn được giữ lại.')
        self.start.setEnabled(bool(indices))
    def selection(self):
        return [self.rows[i][:2] for i in sorted(self.indices())],self.mode.currentData()

    def exhaustive(self):
        return not self.music and self.process_all.isChecked()
