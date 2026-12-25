"""Selective subtitle timing review with an independent source-audio player."""

from PySide6.QtCore import Qt
from .cue_audition import CueAudition
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout,
)
from .video_tools import srt_time
from .cue_alignment import validate_selection


class AlignmentReview(QDialog):
    def __init__(self, parent, source, cues, proposals, linked=False, timing_metrics=None):
        super().__init__(parent)
        self.cues = cues
        self.proposals = proposals
        self.setWindowTitle('Kiểm tra và căn chỉnh phụ đề')
        screen = self.screen().availableGeometry()
        self.resize(min(980, int(screen.width() * .92)), min(620, int(screen.height() * .88)))
        layout = QVBoxLayout(self)
        reason = 'Đối chiếu nguyên ngữ đã liên kết' if linked else 'Đối chiếu lời nhận dạng'
        metrics=timing_metrics or {}
        mode=metrics.get('mode')
        summary=(f"Lệch chung: {metrics['estimated_offset_ms']:+d} ms" if mode=='global_offset' else
                 f"Độ trôi: {metrics['drift_ms_per_min']:+d} ms/phút" if mode=='global_drift' else 'Căn chỉnh từng câu')
        near_rows=set(metrics.get('near_rows',()))
        guided_rows=set(metrics.get('guided_rows',()))
        boundary_rows=set(metrics.get('boundary_rows',()))
        note=QLabel(f'{len(proposals)} đề xuất · {summary}\n{reason}. Khớp gần đúng: {len(near_rows)} (cần nghe lại). Dựa theo mốc lệch: {len(guided_rows)}. Mở rộng biên VAD: {len(boundary_rows)} (nghe lại).'); note.setWordWrap(True); layout.addWidget(note)
        self.table = QTableWidget(len(proposals), 6)
        self.table.setHorizontalHeaderLabels(['Chọn', 'Câu', 'Nội dung', 'Hiện tại', 'Đề xuất', 'Lệch đầu / cuối'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        layout.addWidget(self.table)
        for row, p in enumerate(proposals):
            cue = cues[p.row]
            check = QTableWidgetItem()
            check.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
            check.setCheckState(Qt.Unchecked)
            self.table.setItem(row, 0, check)
            values = (str(p.row + 1), ('≈ Biên VAD, nghe lại: ' if p.row in boundary_rows else '≈ Theo mốc lệch, nghe lại: ' if p.row in guided_rows else '≈ Cần nghe lại: ' if p.row in near_rows else '') + cue.text,
                      f'{srt_time(cue.start_ms)} → {srt_time(cue.end_ms)}',
                      f'{srt_time(p.start_ms)} → {srt_time(p.end_ms)}',
                      f'{p.start_ms-cue.start_ms:+d} / {p.end_ms-cue.end_ms:+d} ms')
            for col, value in enumerate(values, 1):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.table.setItem(row, col, item)
        self.table.resizeColumnsToContents()
        self.table.setColumnWidth(2, 180)
        self.table.selectRow(0)
        self.info = QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.count_info = QLabel()
        self.count_info.setWordWrap(True)
        layout.addWidget(self.count_info)
        actions = QHBoxLayout()
        layout.addLayout(actions)
        self.player = CueAudition(self, source)
        self.player.errorOccurred.connect(lambda *_: self.info.setText(self.player.errorString()))
        selection = QHBoxLayout()
        layout.addLayout(selection)
        for label, handler, bar in [('Nghe mốc cũ', lambda: self.listen(False), actions),
                               ('Nghe đề xuất', lambda: self.listen(True), actions),
                               ('Dừng nghe', self.player.finish, actions), ('Chọn tất cả', lambda: self.select_all(True), selection),
                               ('Bỏ chọn', lambda: self.select_all(False), selection)]:
            button = QPushButton(label)
            button.clicked.connect(handler)
            bar.addWidget(button)
        self.apply = QPushButton('Áp dụng')
        self.apply.setEnabled(False)
        self.apply.clicked.connect(self.accept)
        selection.addWidget(self.apply)
        self.table.itemChanged.connect(self.update_count)
        self.update_count()
        if metrics.get('algorithm') == 'bounded_near_group':
            exact = [p for p in proposals if p.row not in near_rows]
            try:
                validate_selection(cues, exact)
            except ValueError:
                pass
            else:
                self.table.blockSignals(True)
                try:
                    for row,p in enumerate(proposals):
                        if p.row not in near_rows:
                            self.table.item(row,0).setCheckState(Qt.Checked)
                finally:
                    self.table.blockSignals(False)
                self.update_count()

    def selected(self):
        return [p for i, p in enumerate(self.proposals)
                if self.table.item(i, 0).checkState() == Qt.Checked]

    def update_count(self, *_):
        selected = self.selected()
        count = len(selected)
        self.count_info.setText(f'Đã chọn {count}/{len(self.proposals)} đề xuất timecode')
        self.apply.setText(f'Áp dụng ({count})')
        self.apply.setToolTip('')
        try:
            validate_selection(self.cues, selected)
        except ValueError as exc:
            self.apply.setEnabled(False)
            self.apply.setToolTip(str(exc))
            self.info.setText('Chọn đủ các câu liên quan để tránh chồng lấn.')
        else:
            self.apply.setEnabled(bool(count))
            if self.info.text()=='Chọn đủ các câu liên quan để tránh chồng lấn.': self.info.clear()

    def select_all(self, checked):
        self.table.blockSignals(True)
        try:
            for row in range(self.table.rowCount()):
                self.table.item(row, 0).setCheckState(Qt.Checked if checked else Qt.Unchecked)
        finally:
            self.table.blockSignals(False)
        self.update_count()

    def listen(self, proposed):
        row = self.table.currentRow()
        if row < 0:
            return
        p = self.proposals[row]
        cue = p if proposed else self.cues[p.row]
        self.info.setText(f'Nghe câu {p.row + 1} · {srt_time(cue.start_ms)} → {srt_time(cue.end_ms)}')
        self.player.listen(cue.start_ms, cue.end_ms)
