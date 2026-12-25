"""Overnight batch export queue dialog backed by ResumeLedger atomic checkpoints."""
from __future__ import annotations

import json
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable, Dict, List

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from .long_video_composer import ComposeOptions, compose_long_video
from .smart_runtime import ResumeLedger

logger = logging.getLogger(__name__)


def _default_queue_path() -> Path:
    return Path.home() / '.vnvoice' / 'batch_queue.json'


def load_batch_jobs(path: Path | None = None) -> List[Dict[str, Any]]:
    p = path or _default_queue_path()
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding='utf-8'))
        jobs = data.get('jobs') if isinstance(data, dict) else data
        return [j for j in (jobs or []) if isinstance(j, dict)]
    except (OSError, json.JSONDecodeError, TypeError) as exc:
        logger.debug('Could not load batch queue: %s', exc)
        return []


def save_batch_jobs(jobs: List[Dict[str, Any]], path: Path | None = None) -> Path:
    p = path or _default_queue_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps({'schema': 1, 'jobs': jobs}, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(p)
    return p


class BatchQueueDialog(QDialog):
    """Manage and execute multiple offline video compose jobs sequentially with resume support."""

    def __init__(self, workspace, parent=None):
        super().__init__(parent or workspace)
        self.workspace = workspace
        self.setWindowTitle('Hàng đợi xuất hàng loạt · ResumeLedger')
        self.resize(780, 440)
        self.queue_path = _default_queue_path()
        self.ledger = ResumeLedger(self.queue_path.parent / 'batch_resume_ledger.json', job_id='batch_queue')
        self.jobs: List[Dict[str, Any]] = load_batch_jobs(self.queue_path)
        self._running = False

        root = QVBoxLayout(self)
        root.setSpacing(8)
        self.info_label = QLabel(
            'Lưu nhiều dự án ghép video & âm thanh để chạy nối tiếp qua đêm. '
            'Các mục đã hoàn thành trong ResumeLedger sẽ tự bỏ qua khi chạy lại.'
        )
        self.info_label.setWordWrap(True)
        root.addWidget(self.info_label)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(['Tên đầu ra', 'Nguồn hình', 'Audio chương', 'Trạng thái'])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        root.addWidget(self.table, 1)

        row_top = QHBoxLayout()
        btn_add = QPushButton('Thêm cấu hình hiện tại')
        btn_del = QPushButton('Xóa mục chọn')
        btn_reset = QPushButton('Đặt lại trạng thái')
        btn_load = QPushButton('Nạp JSON…')
        btn_save = QPushButton('Lưu JSON…')
        btn_add.clicked.connect(self.add_current_job)
        btn_del.clicked.connect(self.remove_selected)
        btn_reset.clicked.connect(self.reset_statuses)
        btn_load.clicked.connect(self.import_json)
        btn_save.clicked.connect(self.export_json)
        for b in (btn_add, btn_del, btn_reset, btn_load, btn_save):
            row_top.addWidget(b)
        root.addLayout(row_top)

        row_bot = QHBoxLayout()
        self.status_label = QLabel('Sẵn sàng.')
        self.status_label.setWordWrap(True)
        self.btn_run = QPushButton('Chạy tất cả (chưa xong)')
        self.btn_run.clicked.connect(self.run_pending)
        btn_close = QPushButton('Đóng')
        btn_close.clicked.connect(self.accept)
        row_bot.addWidget(self.status_label, 1)
        row_bot.addWidget(self.btn_run)
        row_bot.addWidget(btn_close)
        root.addLayout(row_bot)

        self.refresh_table()

    def _job_key(self, job: Dict[str, Any]) -> str:
        return f"{job.get('output', '')}|{len(job.get('videos') or [])}|{len(job.get('audio') or [])}"

    def refresh_table(self) -> None:
        self.table.setRowCount(len(self.jobs))
        for r, job in enumerate(self.jobs):
            key = self._job_key(job)
            out_path = str(job.get('output') or '')
            if self.ledger.is_done(key, out_path if out_path else None):
                st = 'Xong'
            elif key in self.ledger.failed:
                st = f"Lỗi: {self.ledger.failed[key][:40]}"
            else:
                st = 'Chờ'
            self.table.setItem(r, 0, QTableWidgetItem(Path(out_path).name if out_path else '(chưa đặt tên)'))
            self.table.setItem(r, 1, QTableWidgetItem(f"{len(job.get('videos') or [])} nguồn"))
            self.table.setItem(r, 2, QTableWidgetItem(f"{len(job.get('audio') or [])} chương"))
            self.table.setItem(r, 3, QTableWidgetItem(st))

    def add_current_job(self) -> None:
        try:
            videos, audio, opts = self.workspace.inputs()
        except ValueError as exc:
            QMessageBox.warning(self, 'Hàng đợi', str(exc))
            return
        out = self.workspace.output.text().strip()
        if not out:
            default_name = str(Path(audio[0]).with_suffix('.mp4'))
            out, _ = QFileDialog.getSaveFileName(self, 'Chọn tên file xuất cho mục hàng đợi', default_name, 'MP4 (*.mp4)')
            if not out:
                return
        self.jobs.append({
            'videos': [str(v) for v in videos],
            'audio': [str(a) for a in audio],
            'output': str(out),
            'options': asdict(opts),
        })
        save_batch_jobs(self.jobs, self.queue_path)
        self.refresh_table()
        self.status_label.setText(f'Đã thêm: {Path(out).name} ({len(self.jobs)} mục).')

    def remove_selected(self) -> None:
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()}, reverse=True)
        for r in rows:
            if 0 <= r < len(self.jobs):
                self.jobs.pop(r)
        save_batch_jobs(self.jobs, self.queue_path)
        self.refresh_table()

    def reset_statuses(self) -> None:
        self.ledger.completed.clear()
        self.ledger.failed.clear()
        self.ledger.save()
        self.refresh_table()
        self.status_label.setText('Đã đặt lại trạng thái ResumeLedger.')

    def import_json(self) -> None:
        p, _ = QFileDialog.getOpenFileName(self, 'Nạp hàng đợi JSON', '', 'JSON (*.json)')
        if not p:
            return
        self.jobs = load_batch_jobs(Path(p))
        save_batch_jobs(self.jobs, self.queue_path)
        self.refresh_table()
        self.status_label.setText(f'Đã nạp {len(self.jobs)} mục từ {Path(p).name}.')

    def export_json(self) -> None:
        p, _ = QFileDialog.getSaveFileName(self, 'Lưu hàng đợi JSON', 'vnvoice_batch.json', 'JSON (*.json)')
        if not p:
            return
        save_batch_jobs(self.jobs, Path(p))
        self.status_label.setText(f'Đã lưu {len(self.jobs)} mục → {Path(p).name}.')

    def run_pending(self) -> None:
        if self._running:
            return
        pending = [j for j in self.jobs if not self.ledger.is_done(self._job_key(j), j.get('output'))]
        if not pending:
            QMessageBox.information(self, 'Hàng đợi', 'Tất cả mục đều đã hoàn thành.')
            return
        owner = self.workspace.owner
        if not hasattr(owner, 'enqueue'):
            QMessageBox.warning(self, 'Hàng đợi', 'Không tìm thấy hàng đợi tác vụ của ứng dụng.')
            return
        self._running = True
        self.btn_run.setEnabled(False)
        self._run_next(list(pending), 0)

    def _run_next(self, remaining: List[Dict[str, Any]], done_count: int) -> None:
        if not remaining:
            self._running = False
            self.btn_run.setEnabled(True)
            self.refresh_table()
            self.status_label.setText(f'Hoàn tất hàng đợi ({done_count} tác vụ).')
            return
        job = remaining[0]
        rest = remaining[1:]
        key = self._job_key(job)
        out_path = str(job['output'])
        self.status_label.setText(f'Đang xuất ({done_count + 1}/{done_count + len(remaining)}): {Path(out_path).name}…')
        try:
            opts = ComposeOptions(**(job.get('options') or {}))
            opts.validate()
        except (TypeError, ValueError) as exc:
            self.ledger.mark_failed(key, str(exc))
            self.refresh_table()
            self._run_next(rest, done_count)
            return

        def _on_ok(res):
            final_out = str((res or {}).get('path') or out_path)
            self.ledger.mark_done(key, final_out, {'size_bytes': (res or {}).get('size_bytes', 0)})
            self.refresh_table()
            self._run_next(rest, done_count + 1)

        def _on_err(msg):
            self.ledger.mark_failed(key, str(msg))
            self.refresh_table()
            self._run_next(rest, done_count)

        try:
            owner = self.workspace.owner
            owner.enqueue(
                compose_long_video,
                tuple(job['videos']),
                tuple(job['audio']),
                out_path,
                opts,
                cancel=getattr(owner, 'cancel_event', None),
                success=_on_ok,
                on_error=_on_err,
            )
        except Exception as exc:
            self.ledger.mark_failed(key, str(exc))
            self.refresh_table()
            self._run_next(rest, done_count)
