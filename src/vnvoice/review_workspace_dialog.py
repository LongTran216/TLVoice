"""Reusable review workspace for content edits and recovered speech."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QPushButton,
    QComboBox,QTableWidget,QTableWidgetItem,QAbstractItemView,QHeaderView,QPlainTextEdit,QDialogButtonBox)
from .cue_audition import CueAudition
from .video_tools import srt_time
from .review_workspace import selection,summary,preferred_selection

class SubtitleReviewWorkspace(QDialog):
    def __init__(self,parent,source,rows,*,title,apply_label,report='',validator=None,priorities=None,alternatives=None,alternative_validator=None):
        super().__init__(parent)
        self.rows=tuple(rows)
        self.listen_only={i for i,r in enumerate(self.rows) if r.kind=='listen'}
        self.alternatives=dict(alternatives or {})
        self.alternative_validator=alternative_validator
        self.validator=validator
        self.priorities=priorities or {}
        self.setWindowTitle(title)
        screen=self.screen().availableGeometry()
        self.resize(min(980,int(screen.width()*.92)),min(650,int(screen.height()*.88)))
        layout=QVBoxLayout(self); layout.setContentsMargins(10,10,10,10); layout.setSpacing(6)
        note=QLabel('Nghe nguồn và kiểm tra các câu có cảnh báo trước khi áp dụng.'); note.setWordWrap(True); layout.addWidget(note)
        self.filter=None
        if rows:
            filters=QComboBox(); self.filter=filters
            filters.addItem('Tất cả','')
            if any(r.kind for r in rows):
                for label,key in [('Thiếu lời','addition'),('Nội dung','content'),('Timecode','timing')]: filters.addItem(label,key)
            if self.listen_only: filters.addItem('Chỉ nghe đối chiếu','listen')
            filters.addItem('Có cảnh báo','__warning__')
            filters.addItem('Nhóm xung đột','__conflict__')
            layout.addWidget(filters)
        self.table=QTableWidget(len(rows),6 if self.alternatives else 5)
        self.table.setHorizontalHeaderLabels(['Chọn','Timecode','Hiện tại','Đề xuất','Cảnh báo'] + (['Dùng câu thay thế'] if self.alternatives else []))
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.setWordWrap(True)
        header=self.table.horizontalHeader()
        header.setSectionResizeMode(0,QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1,QHeaderView.Interactive)
        header.setSectionResizeMode(2,QHeaderView.Stretch)
        header.setSectionResizeMode(3,QHeaderView.Stretch)
        header.setSectionResizeMode(4,QHeaderView.Interactive)
        self.table.setColumnWidth(1,175); self.table.setColumnWidth(4,150)
        if self.alternatives:
            header.setSectionResizeMode(5,QHeaderView.Stretch)
        for i,r in enumerate(rows):
            item=QTableWidgetItem(); item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable|Qt.ItemIsUserCheckable); item.setCheckState(Qt.Unchecked); self.table.setItem(i,0,item)
            if i in self.listen_only:
                item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable)
                item.setData(Qt.CheckStateRole,None)
                item.setText('Nghe')
            for j,v in enumerate((f'{srt_time(r.start_ms)}\n{srt_time(r.end_ms)}',r.before,r.after,({'addition':'Thiếu lời · ','content':'Nội dung · ','timing':'Timecode · '}.get(r.kind,''))+(r.warning or 'Không có cảnh báo đã phát hiện')),1):
                item=QTableWidgetItem(v); item.setToolTip(v); self.table.setItem(i,j,item)
            if i in self.alternatives:
                alt=QTableWidgetItem(self.alternatives[i]); alt.setToolTip(self.alternatives[i]); alt.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable|Qt.ItemIsUserCheckable); alt.setCheckState(Qt.Unchecked); self.table.setItem(i,5,alt)
            self.table.setRowHeight(i,52)
        layout.addWidget(self.table,1)
        if self.filter is not None: self.filter.currentIndexChanged.connect(self.filter_rows)
        if report:
            toggle=QPushButton('Chi tiết xử lý'); toggle.setCheckable(True); layout.addWidget(toggle)
            view=QPlainTextEdit(); view.setReadOnly(True); view.setPlainText(report.strip()); view.setMaximumHeight(110); view.hide(); layout.addWidget(view); toggle.toggled.connect(view.setVisible)
        self.info=QLabel(); self.info.setWordWrap(True); layout.addWidget(self.info)
        self.audio_status=QLabel(); self.audio_status.setWordWrap(True); layout.addWidget(self.audio_status)
        self.player=CueAudition(self,source)
        self.player.errorOccurred.connect(lambda *_:self.audio_status.setText(self.player.errorString()))
        actions=QGridLayout(); actions.setSpacing(5); layout.addLayout(actions)
        choices=[('Chọn toàn bộ',lambda:self.choose('all')),
                 ('Bỏ chọn toàn bộ',lambda:self.choose('none')),
                 ('Chọn tổ hợp ưu tiên',self.choose_preferred) if validator is not None else
                 ('Chọn câu ít nghi vấn',lambda:self.choose('safe')),
                 ('Chọn dòng đang hiện',self.choose_visible)]
        if validator is not None: choices.append(('Kiểm tra xung đột',self.check_selection))
        for i,(label,fn) in enumerate(choices):
            b=QPushButton(label); b.clicked.connect(fn); actions.addWidget(b,i//2,i%2)
        audio=QHBoxLayout(); layout.addLayout(audio)
        self.listen_button=QPushButton('Nghe nguồn'); self.listen_button.clicked.connect(self.listen); audio.addWidget(self.listen_button)
        stop=QPushButton('Dừng nghe'); stop.clicked.connect(self.player.finish); audio.addWidget(stop)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); layout.addWidget(buttons)
        self.apply=buttons.button(QDialogButtonBox.Ok); self.apply_label=apply_label
        buttons.button(QDialogButtonBox.Cancel).setText('Đóng'); buttons.accepted.connect(self.accept_checked); buttons.rejected.connect(self.reject)
        for button in self.findChildren(QPushButton):
            button.setStyleSheet('QPushButton { padding: 4px 9px; min-height: 0px; min-width: 0px; margin: 0px; }')
        if self.listen_only:
            note.setText('Dòng “Nghe” chưa đủ bằng chứng. Chọn dòng để nghe nguồn. Chọn toàn bộ chỉ áp dụng cho đề xuất sửa.')
            if len(self.listen_only)==len(rows):
                for j in range(actions.count()):
                    actions.itemAt(j).widget().hide()
                self.apply.hide()
        self.table.currentCellChanged.connect(self.refresh)
        self.table.itemChanged.connect(self.refresh)
        if rows: self.table.selectRow(0)
        self.refresh()

    def selected(self):
        return [i for i in range(len(self.rows)) if i not in self.listen_only and self.table.item(i,0).checkState()==Qt.Checked]

    def selected_alternatives(self):
        return [i for i in self.selected() if i in self.alternatives and self.table.item(i,5).checkState()==Qt.Checked]

    def refresh(self,*_):
        picks=self.selected()
        count,risk,total=summary(self.rows,picks)
        hidden=sum(self.table.isRowHidden(i) for i in picks)
        current=self.table.currentRow()
        self.listen_button.setEnabled(0<=current<len(self.rows) and not self.table.isRowHidden(current))
        self.info.setText(f'Đã chọn {count}/{len(self.rows)} câu · {risk} cảnh báo trong lựa chọn · {total} câu cần nghe' + (f' · {hidden} đã chọn đang ẩn' if hidden else ''))
        if self.alternatives: self.info.setText(self.info.text()+f' · {len(self.selected_alternatives())} dùng câu thay thế')
        self.apply.setText(f'{self.apply_label} ({count})'); self.apply.setEnabled(bool(count))

    def choose(self,mode):
        picks=selection(self.rows,mode); old=self.table.blockSignals(True)
        try:
            for i in range(len(self.rows)):
                if i not in self.listen_only:self.table.item(i,0).setCheckState(Qt.Checked if i in picks else Qt.Unchecked)
        finally: self.table.blockSignals(old)
        self.refresh()

    def listen(self):
        i=self.table.currentRow()
        if 0<=i<len(self.rows) and not self.table.isRowHidden(i):
            r=self.rows[i]; self.audio_status.setText(f'Nghe nguồn · {srt_time(r.start_ms)} – {srt_time(r.end_ms)}'); self.player.listen(r.start_ms,r.end_ms)

    def filter_rows(self,*_):
        kind=self.filter.currentData()
        for i,r in enumerate(self.rows):
            if kind=='__warning__': hidden=not bool(r.warning)
            elif kind=='__conflict__': hidden='Nhóm xung đột' not in r.warning and 'Chồng timecode' not in r.warning
            else: hidden=bool(kind and kind!=r.kind)
            self.table.setRowHidden(i,hidden)
        self.player.finish()
        self.audio_status.clear()
        for i,r in enumerate(self.rows):
            if not self.table.isRowHidden(i):
                self.table.setCurrentCell(i,0); self.table.selectRow(i); break
        else:
            self.table.clearSelection(); self.table.setCurrentCell(-1,-1)
        self.refresh()

    def check_selection(self):
        if self.validator is None: return True
        try:
            if self.alternative_validator is not None: self.alternative_validator(self.selected(),self.selected_alternatives())
            else: self.validator(self.selected())
        except (ValueError,TypeError,IndexError) as exc:
            self.audio_status.setText(str(exc)); return False
        self.audio_status.setText('Không phát hiện xung đột trong lựa chọn. Vẫn cần nghe đối chiếu.')
        return True

    def accept_checked(self):
        if self.selected() and self.check_selection(): self.accept()

    def choose_visible(self):
        old=self.table.blockSignals(True)
        try:
            for i in range(len(self.rows)):
                if i not in self.listen_only and not self.table.isRowHidden(i): self.table.item(i,0).setCheckState(Qt.Checked)
        finally: self.table.blockSignals(old)
        self.refresh()

    def choose_preferred(self):
        picks,limited=preferred_selection(self.rows,self.validator,self.priorities)
        old=self.table.blockSignals(True)
        try:
            for i in range(len(self.rows)):
                self.table.item(i,0).setCheckState(Qt.Checked if i in picks else Qt.Unchecked)
        finally:
            self.table.blockSignals(old)
        self.refresh()
        self.audio_status.setText(f'Đã chọn {len(picks)} đề xuất ít nghi vấn, qua kiểm tra giao dịch. Không phải xác nhận nội dung chính xác.'
                                  + (' Đã đạt giới hạn kiểm tra; cần duyệt phần còn lại.' if limited else ''))
