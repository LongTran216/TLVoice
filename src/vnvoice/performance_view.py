"""On-demand execution evidence, kept outside the main window module."""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QPushButton, QTableWidget,
                               QTableWidgetItem, QHeaderView, QAbstractItemView)
from .quality_center import recent
from .stage_report import stage_text

class PerformanceView(QWidget):
    def __init__(self, root):
        super().__init__()
        self.root = root
        layout = QVBoxLayout(self)
        note = QLabel('Đo thời gian thực và RAM lấy mẫu của VNVoice cùng tiến trình con. Không phải RAM riêng của model; có thể bỏ sót đỉnh ngắn. So sánh cùng nguồn và cấu hình.')
        note.setWordWrap(True)
        layout.addWidget(note)
        self.status = QLabel('Chưa tải báo cáo')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        button = QPushButton('Đọc báo cáo hiệu năng')
        button.clicked.connect(self.refresh)
        layout.addWidget(button)
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(['Phiên bản', 'Tác vụ', 'Trạng thái', 'Tổng (s)', 'Chờ (s)', 'Xử lý (s)', 'RAM cây (GiB)', 'RAM trống thấp nhất (GiB)'])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        self.stage_table = QTableWidget(0, 4)
        self.stage_table.setHorizontalHeaderLabels(['Phiên bản', 'Tác vụ', 'Nguồn', 'Công đoạn AI'])
        self.stage_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.stage_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(QLabel('Chi tiết công đoạn AI (thời gian bao gồm bước con, không cộng các dòng)'))
        layout.addWidget(self.stage_table, 1)

    def refresh(self):
        rows = recent(self.root, limit=100, scope_prefix='execution only')
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            m = row['metrics'] if isinstance(row['metrics'], dict) else {}
            def fmt(key, divisor=1):
                v = m.get(key)
                return f'{v/divisor:.2f}' if isinstance(v, (int, float)) else '—'
            vals = [row.get('version','—'), row['task'], row['status'], fmt('elapsed_seconds'), fmt('admission_wait_seconds'), fmt('work_seconds'), fmt('sampled_peak_tree_rss_bytes',2**30), fmt('sampled_min_available_ram_bytes',2**30)]
            for j, value in enumerate(vals):
                item = QTableWidgetItem(str(value)); item.setToolTip(str(value)); self.table.setItem(i,j,item)
        self.status.setText(f'{len(rows)} báo cáo thực thi gần nhất (tối đa 100). Dấu —: chưa có số liệu.')

        stages = recent(self.root, limit=50, scope_prefix='execution stages;')
        self.stage_table.setRowCount(len(stages))
        for i, row in enumerate(stages):
            values = (row.get('version', '—'), row.get('task', '—'), row.get('source_name', '—'), stage_text(row.get('metrics')))
            for j, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setToolTip(str(value))
                self.stage_table.setItem(i, j, item)
        self.stage_table.resizeRowsToContents()
