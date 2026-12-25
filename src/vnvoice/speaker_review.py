"""Listen to source cues and confirm casting decisions before dubbing."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout,
                               QLabel, QMessageBox, QTreeWidget, QTreeWidgetItem, QHeaderView, QInputDialog, QPushButton, QVBoxLayout)
from .cue_audition import CueAudition
from .speech_timing import retry_rows
from .video_tools import srt_time


class SpeakerReview(QDialog):
    def __init__(self, parent, source, cues, locked, bindings, voices, evidence, commit=None):
        super().__init__(parent)
        self.setWindowTitle('Duyệt vai và gán giọng')
        self.resize(920, 520)
        self.commit = commit
        self.cues = cues
        self.locked = locked
        self.bindings = bindings
        self.evidence = evidence
        self.uncertain = set(retry_rows([c.speaker for c in cues]))
        self.player = CueAudition(self, source)
        layout = QVBoxLayout(self)
        self.filter = QCheckBox(f'Chỉ hiện câu chưa rõ ({len(self.uncertain)})')
        self.filter.setChecked(bool(self.uncertain))
        layout.addWidget(self.filter)
        self.rows = QTreeWidget()
        self.rows.setHeaderLabels(["Câu", "Timecode", "Vai", "Xác nhận", "Nội dung"])
        self.rows.setRootIsDecorated(False)
        self.rows.header().setSectionResizeMode(4, QHeaderView.Stretch)
        for col in range(4): self.rows.header().setSectionResizeMode(col, QHeaderView.ResizeToContents)
        layout.addWidget(self.rows)
        self.info = QLabel()
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.PlainText)
        layout.addWidget(self.info)
        form = QFormLayout()
        self.role = QComboBox()
        self.role.setEditable(False)
        self.role.setPlaceholderText("Chọn vai")
        self.role.addItems(sorted({c.speaker for c in cues if c.speaker and not retry_rows([c.speaker])} | {'Nam (ước lượng)', 'Nữ (ước lượng)'}))
        role_bar = QHBoxLayout(); role_bar.addWidget(self.role, 1)
        add_role = QPushButton("+ Vai"); add_role.clicked.connect(self.add_role); role_bar.addWidget(add_role)
        form.addRow('Vai của câu', role_bar)
        self.voice = QComboBox()
        self.voice.addItem('Giọng chung / mặc định', '')
        for voice in voices:
            self.voice.addItem(voice['name'], voice['name'])
        form.addRow('Giọng TTS dùng cho cả vai', self.voice)
        layout.addLayout(form)
        self.lock = QCheckBox('Khóa nhãn câu sau khi lưu')
        layout.addWidget(self.lock)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        for label, callback in [('Nghe câu gốc', self.listen), ('Dừng nghe', self.player.finish),
                                ('Lưu & tiếp tục', self.save_current), ('Đóng', self.reject)]:
            button = QPushButton(label)
            button.clicked.connect(callback)
            button.setStyleSheet('QPushButton { padding: 4px 9px; min-height: 0px; min-width: 0px; }')
            buttons.addWidget(button)
        self.rows.currentItemChanged.connect(self.load_row)
        self.rows.itemDoubleClicked.connect(self.listen)
        self.role.currentTextChanged.connect(self.update_voice)
        self.filter.toggled.connect(self.populate)
        self.player.errorOccurred.connect(lambda *_: self.info.setText(self.player.errorString()))
        self.populate()

    def populate(self, *_):
        self.rows.clear()
        for row, cue in enumerate(self.cues):
            if self.filter.isChecked() and row not in self.uncertain:
                continue
            label = cue.speaker or 'Chưa gán'
            state = "Đã khóa" if row in self.locked else ("Đã xác nhận" if self.evidence[row] == "Nhãn do người dùng xác nhận" else "Chưa xác nhận")
            item = QTreeWidgetItem([str(row + 1), srt_time(cue.start_ms), label, state, cue.text])
            item.setData(0, Qt.UserRole, row)
            self.rows.addTopLevelItem(item)
        if self.rows.topLevelItemCount(): self.rows.setCurrentItem(self.rows.topLevelItem(0))

    def update_voice(self, role):
        self.voice.setCurrentIndex(max(0, self.voice.findData(self.bindings.get(role.strip(), ''))))

    def load_row(self, item, *_):
        self.player.finish()
        if item is None:
            return
        row = item.data(0, Qt.UserRole)
        role = self.cues[row].speaker
        if self.role.findText(role) < 0: self.role.setCurrentIndex(-1)
        else: self.role.setCurrentText(role)
        self.update_voice(self.role.currentText())
        self.lock.setChecked(True)
        self.info.setText(self.evidence[row] or 'Chưa có thông tin phân tích cho câu này.')

    def listen(self, *_):
        item = self.rows.currentItem()
        if item is not None:
            cue = self.cues[item.data(0, Qt.UserRole)]
            self.player.listen(cue.start_ms, cue.end_ms)

    def add_role(self, *_):
        name, ok = QInputDialog.getText(self, "Thêm vai", "Tên/mã vai:")
        if ok and name.strip():
            if self.role.findText(name.strip()) < 0: self.role.addItem(name.strip())
            self.role.setCurrentText(name.strip())

    def save_current(self, *_):
        item = self.rows.currentItem()
        if item is None: return
        if not self.role.currentText().strip():
            QMessageBox.information(self, "Lưu vai", "Hãy chọn vai trước khi lưu."); return
        if self.commit is None: return
        row = item.data(0, Qt.UserRole)
        try:
            self.player.finish()
            self.cues, self.locked, self.bindings = self.commit(row, self.role.currentText().strip(), self.voice.currentData(), self.lock.isChecked())
        except Exception as exc:
            QMessageBox.warning(self, 'Lưu vai', str(exc)); return
        self.uncertain = set(retry_rows([c.speaker for c in self.cues]))
        self.evidence[row] = 'Nhãn do người dùng xác nhận'
        self.filter.setText(f'Chỉ hiện câu chưa rõ ({len(self.uncertain)})')
        self.populate()
        for i in range(self.rows.topLevelItemCount()):
            if self.rows.topLevelItem(i).data(0, Qt.UserRole) > row:
                self.rows.setCurrentItem(self.rows.topLevelItem(i)); break
        self.setWindowTitle(f'Duyệt vai và gán giọng · Đã lưu câu {row+1}')
