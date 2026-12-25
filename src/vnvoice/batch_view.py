"""Batch inspection and explicit resume via the existing queue."""
from pathlib import Path
from collections import Counter
from .batch_production import inspect_batch

STATES = {'queued':'Đang chờ', 'running':'Đang chạy / gián đoạn', 'completed':'Hoàn tất',
          'failed':'Lỗi', 'paused':'Tạm dừng', 'needs_review':'Cần kiểm tra lại'}


def show_batch(parent, path, resume=None):
    from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPushButton, QTableWidget,
        QTableWidgetItem, QHeaderView, QAbstractItemView, QPlainTextEdit, QHBoxLayout)
    dialog = QDialog(parent)
    dialog.setWindowTitle('Chi tiết hàng đợi')
    dialog.resize(850, 500)
    layout = QVBoxLayout(dialog)
    summary = QLabel(); summary.setWordWrap(True); layout.addWidget(summary)
    table = QTableWidget(0, 4)
    table.setHorizontalHeaderLabels(['Video', 'Trạng thái', 'Nội dung', 'Đầu ra'])
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setAlternatingRowColors(True)
    table.verticalHeader().hide()
    table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
    table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
    table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
    table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
    layout.addWidget(table, 1)
    details = QPlainTextEdit(); details.setReadOnly(True); details.setMaximumHeight(120)
    details.setPlaceholderText('Chọn video để xem đường dẫn và lỗi chi tiết')
    layout.addWidget(details)
    row = QHBoxLayout(); refresh = QPushButton('Làm mới'); close = QPushButton('Đóng')
    row.addWidget(refresh); row.addStretch(1); row.addWidget(close); layout.addLayout(row)
    continue_button = QPushButton('Tiếp tục hàng đợi'); continue_button.setVisible(resume is not None)
    row.insertWidget(1, continue_button); continue_button.setEnabled(False)
    records = []
    quality_labels = {'review': 'Cần duyệt', 'no_warnings': 'Không có cảnh báo', 'unknown': 'Chưa xác minh'}
    def resume_now():
        if resume is not None and continue_button.isEnabled():
            dialog.accept(); resume(str(path))
    continue_button.clicked.connect(resume_now)
    def selected():
        i = table.currentRow()
        details.setPlainText('\n'.join([records[i]['source'], records[i]['output'], records[i]['error'], f"Checkpoint: {records[i]['checkpoint_origin'] or '—'} · Chạy: {records[i]['executed']} · Tái dùng: {records[i]['reused']}", f"Cảnh báo nội dung: {records[i]['warnings'] if records[i]['warnings'] is not None else '—'}", 'Kiểm chứng nội dung không đồng nghĩa xác minh ngữ nghĩa.']) if 0 <= i < len(records) else '')
    def reload():
        try:
            new = inspect_batch(path)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            records.clear(); table.setRowCount(0); details.clear(); continue_button.setEnabled(False)
            summary.setText(f'Không đọc được hàng đợi: {exc}'); return
        records[:] = new
        table.setRowCount(len(records))
        for i, item in enumerate(records):
            for j, value in enumerate((Path(item['source']).name, STATES.get(item['state'], item['state']), quality_labels[item['quality']] if item['state']=='completed' else '—', Path(item['output']).name)):
                cell = QTableWidgetItem(value); cell.setToolTip(value); table.setItem(i,j,cell)
        counts = Counter(r['state'] for r in records)
        summary.setText(f'{len(records)} video\n' + ' · '.join(f'{label}: {counts[key]}' for key,label in STATES.items() if counts[key]))
        review = sum(r['quality']=='review' for r in records)
        summary.setText(summary.text() + f' · Nội dung cần duyệt: {review}')
        continue_button.setEnabled(any(r['state'] in ('queued','paused','running','failed','needs_review') for r in records))
        summary.setToolTip(str(path))
        selected()
    refresh.clicked.connect(reload); close.clicked.connect(dialog.accept)
    table.itemSelectionChanged.connect(selected)
    reload(); dialog.exec()
