import sys, csv, threading, json, time, logging, re, os, math
from pathlib import Path
from .tts_stability import apply_low_ram_onnx_env, install_low_ram_onnx_hook, memory_status_gb, recommend_tts_settings, trim_process_memory
apply_low_ram_onnx_env()
if recommend_tts_settings().get('tier') == 'low_ram':
    install_low_ram_onnx_hook(max_intra_threads=2)
from PySide6.QtCore import QPointF, QThread, Qt, Signal, Slot, QTimer, QObject, QEvent, QSettings, QRunnable, QThreadPool
from PySide6.QtGui import QIcon, QPixmap, QPainter, QPen, QColor, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QBoxLayout,
    QTabWidget, QTabBar, QLabel, QPushButton, QTextEdit, QLineEdit, QComboBox, QLayout,
    QFileDialog, QMessageBox, QListWidget, QSplitter, QGroupBox, QProgressBar,
    QFrame, QToolButton, QDoubleSpinBox, QSpinBox, QCheckBox, QInputDialog, QSlider, QPlainTextEdit, QColorDialog, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QStackedWidget, QScrollArea, QSizePolicy, QGraphicsDropShadowEffect, QStyledItemDelegate, QListWidgetItem, QDialog, QDialogButtonBox, QStyle, QFontComboBox, QGraphicsView, QGraphicsScene, QGraphicsTextItem, QGraphicsItem, QGraphicsRectItem, QGraphicsProxyWidget, QGridLayout, QMenu, QTreeWidget, QTreeWidgetItem
)
from .user_guide import UserGuide
from .editor_history import EditorHistory, Snapshot, committed_edit
from .dialogue_model import (CaptionIndex, new_id, normalize_ids, records_from_rows,
                             preserve_translation_link, dubbing_fingerprint)
from .premium_visual import FINISHES, button_finish_style, studio_surface_style, workspace_finish_style
from .studio_palette import studio_palette, shell_colors, preview_transport_style, THEME_NAMES, CUSTOM_FIELDS, palette_values, make_palette, accent_text, import_theme, export_theme
from .workspace_core import preview_height, compact_navigation
from .caption_workspace import caption_color, static_caption_key
from .db import init_db, list_voices, connect
from .config import EXPORT_DIR
from .service import synthesize, register_voice, batch_from_lines, conversation_to_files
from .text_tools import read_document, make_srt
from .audio_tools import concat_audio, normalize_audio
from .worker import TaskWorker
from .paths import output_path, audio_input_path
from .export_names import suggested_path, available_path, publish_subtitles
from .pipeline import synthesize_long, make_audio_srt
from .audio_tools import transcode_audio
from .db import save_project, list_projects, set_voice_tags, list_jobs
from PySide6.QtCore import QUrl, QSizeF, QRectF, QSize
from PySide6.QtGui import QDesktopServices, QPainter, QColor, QPen, QPalette, QFontDatabase, QFont, QTextDocument, QBrush, QTextCursor, QTextCharFormat, QIcon, QPixmap, QPolygonF, QShortcut, QKeySequence, QCursor
from .text_tools import split_chapters, split_text, parse_conversation
from .ocr_tools import ocr_pdf
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget, QGraphicsVideoItem
from .subtitle_ai import (transcribe_video, gemini_translate_cues, check_gemini_connection, split_karaoke_words)
from .dubbing_worker import render_subtitle_dubbing
from .speaker_diarization import diarize_video, assign_speakers
from .speaker_casting import analyze_speakers, suggest_voices, save_casting, load_casting, VoiceProfile
from .subtitle_quality import audit_cues, audit_summary
from .video_tools import Cue, parse_srt, srt_time, parse_time, write_srt, write_ass, read_subtitles, write_subtitles, render_video, ffmpeg_available
from .config import PROJECT_DIR, DATA_DIR
from .preferences import load_preferences, save_preferences, folder_for
from .book_jobs import document_overview, run_audiobook
from .studio_sessions import extract_turns, subtitle_turns, render_session
from .story_workspace_controller import StoryWorkspaceMixin
from .video_recovery_controller import VideoRecoveryMixin
from .story_workspace_state import StoryRequestGate






from .ui_icons import studio_preview_icon, studio_nav_icon

from .studio_checkbox import StudioCheckBox

from .main_widgets import (
    _CloneWorkspace, _recognition_style, _BoundedFontCombo, _RecognitionPair,
    _WorkspaceColumns, _CompactFields, _RecognitionActions, _CompactCommandBar,
    _RemovalPreviewPanel, _RemovalStatusLabel, _PreviewStatusLabel, _FrameSignals,
    _FrameRequest, _configure_ffmpeg_path, _vnvoice_environment_report,
    VideoSubtitleOverlay, VideoOverlayView, SpeakerEditorDelegate, AudioPreview,
    Waveform, SubtitlePositionCanvas,
)

class MainWindow(QMainWindow, StoryWorkspaceMixin, VideoRecoveryMixin):
    # Explicit queued signals ensure all widget updates run on the GUI thread.
    task_result = Signal(object, object)
    task_error = Signal(str)
    progress_signal = Signal(int, int, str)

    def __init__(self):
        super().__init__()
        _configure_ffmpeg_path()
        self.resize(1520, 920)
        self.setMinimumSize(760, 540)
        from . import __version__
        self.setWindowTitle(f"VNVoice Studio {__version__}")
        from .branding import brand_icon
        self.setWindowIcon(brand_icon())
        self._ui_settings = QSettings('VNVoice', 'Studio80')
        # Periodic, atomic session snapshots; separate from AI task checkpoints.
        self._session_snapshot_file = Path.home() / 'VNVoiceStudio' / 'recovery' / 'video_session.json'
        self._session_autosave_timer = QTimer(self)
        self._session_autosave_timer.setInterval(30000)
        self._session_autosave_timer.timeout.connect(self._video_autosave_session)
        # Recovery is explicitly requested, never triggered by a startup timer.
        self.preferences = load_preferences()
        if os.getenv('VNVOICE_SAFE_START') == '1':
            self.preferences = dict(self.preferences, theme='dark', custom_theme={},
                                    font_color='', wallpaper='', window_opacity=100,
                                    panel_opacity=100, button_finish='matte')
        self._saved_voice_dir=self.preferences['voice_dir']
        self._voice_sync_timer = QTimer(self)
        self._voice_sync_timer.setInterval(12000)
        self._voice_sync_timer.timeout.connect(self._auto_sync_voice_library)
        self._voice_scan_signature = None
        from .voice_scan_worker import VoiceScanWorker, library_operation
        self._voice_scan_worker = VoiceScanWorker(library_operation, normalize=tuple)
        self._voice_scan_request = None
        self._voice_scan_next = None
        self._voice_scan_display = None
        self._voice_scan_poll_timer = QTimer(self)
        self._voice_scan_poll_timer.setInterval(250)
        self._voice_scan_poll_timer.timeout.connect(self._poll_voice_library_scan)
        self._document_full_loaded = False
        self._doc_overview = None
        self.thread = None
        self.worker = None
        self._success_callback = None
        self._failure_callback = None
        self._active_task_name = None
        self.cancel_event=threading.Event()
        from .gui_task_queue import GuiAuditQueue
        self.queue=GuiAuditQueue(DATA_DIR)
        self._active_task_ticket=None
        self._queue_active=False
        self.task_result.connect(self._task_done)
        self.task_error.connect(self._task_failed)
        self.progress_signal.connect(self._update_progress)

        shell = QWidget()
        shell.setObjectName("studioShell")
        root = QVBoxLayout(shell)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)
        hero = QFrame()
        hero.setObjectName("hero")
        hero.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        hero.setMinimumHeight(48)
        self._hero = hero
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(10, 5, 10, 5)
        hero_layout.setSpacing(8)
        brand = QVBoxLayout()
        title = QLabel("◉  VNVoice Studio 18.0")
        title.setObjectName("brandTitle")
        title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self._brand_title = title
        subtitle = QLabel("TTS · Clone Voice · Audiobook · Phụ đề · Video · Thư viện")
        subtitle.setObjectName("brandSubtitle")
        self._brand_subtitle = subtitle
        subtitle.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        brand.addWidget(title); brand.addWidget(subtitle)
        hero_layout.addLayout(brand, 1)
        self.header_state = QLabel("●  SẴN SÀNG")
        self.header_state.setObjectName("statePill")
        self.header_state.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.header_state.setAlignment(Qt.AlignCenter)
        self._set_activity_state("ready")
        hero_layout.addWidget(self.header_state)
        root.addWidget(hero)
        # 6.5: Remove the redundant five-step ribbon. The sidebar already
        # provides direct navigation and the ribbon wasted vertical space.
        # True sidebar navigation: horizontal labels, no rotated QTabBar text.
        workspace = QSplitter(Qt.Horizontal)
        workspace.setChildrenCollapsible(False)
        workspace.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        workspace.setHandleWidth(8)
        self.nav = QListWidget()
        self.nav.setObjectName('studioNav')
        self.nav.setMinimumWidth(64)
        self.nav.setMaximumWidth(260)
        self.nav.setToolTip("Ctrl+K: tìm chức năng · Ctrl+B: thu gọn điều hướng")
        self.nav.setSpacing(5)
        self.nav.setIconSize(QSize(23, 23))
        self.nav.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.nav.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.nav.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        self.pages = QStackedWidget()
        self.pages.setObjectName('studioPages')
        self.pages.setFrameShape(QFrame.NoFrame)
        self.pages.setContentsMargins(0, 0, 0, 0)
        self.tabs = self.pages  # backward-compatible page container reference
        # User-facing workflow order: creation -> voices -> dialogue -> captions -> documents.
        def build_page(label, factory):
            started = time.monotonic()
            logging.info("Startup: building page %s", label)
            page = factory()
            logging.info("Startup: page %s ready (%.2fs)", label, time.monotonic() - started)
            return page
        sections = [
            ('▣  Ghép video & audio', build_page('Long video composer', self._long_video_tab)),
            ('◉  Clone & Thư viện', self._workspace_tabs([
                ('Clone giọng', build_page('Clone', self._clone_tab)), ('Thư viện giọng', build_page('Voice library', self._library_tab))])),
            ('▧  Sách & Tài liệu', build_page('Documents', self._docs_tab)),
            ('☷  Đạo diễn truyện', build_page('Story director', self._unified_dialogue_tab)),
            ('♫  Studio âm thanh', build_page('Audio studio', self._audio_studio_workspace)),
            ('▣  Video & Lồng tiếng', self._workspace_tabs([('Biên tập video', self._scroll_workspace(build_page('Video editor', self._video_tab))), ('Xóa phụ đề gốc', build_page('Subtitle removal', self._subtitle_removal_tab))])),
            ('◈  Nhận dạng & Dịch', build_page('ASR and translation', self._video_ai_tab)),
            ('⚙  Cài đặt', build_page('Settings', self._settings_tab)),
            ('▤  Tác vụ', self._workspace_tabs([('Hàng đợi', self._scroll_workspace(build_page('Queue', self._tasks_tab))), ('Dự án & lịch sử', self._scroll_workspace(build_page('Projects', self._projects_tab))), ('Hiệu năng', self._scroll_workspace(build_page('Performance', self._performance_tab))), ('Hướng dẫn sử dụng', self._scroll_workspace(build_page('User guide', UserGuide)))])),
        ]
        self._workspace_sections = sections
        # Grouped navigation: headings are non-selectable, actual pages map to stack indices.
        self._nav_page_map = {}
        self._nav_section_index = {}
        groups = [('GIỌNG NÓI', (1,)), ('VIDEO & PHỤ ĐỀ', (0, 5, 6)), ('SẢN XUẤT NỘI DUNG', (2, 3, 4)), ('HỆ THỐNG', (8, 7))]
        for heading, indices in groups:
            header = QListWidgetItem(heading)
            header.setFlags(Qt.NoItemFlags)
            header.setData(Qt.UserRole, 'section')
            self.nav.addItem(header)
            for i in indices:
                name, page = sections[i]
                item = QListWidgetItem(name)
                item.setSizeHint(QSize(195, 37))
                self.nav.addItem(item)
                item.setIcon(studio_nav_icon({0:'video',1:'library',2:'book',3:'dialogue',4:'audio',5:'video',6:'captions',7:'settings',8:'tasks'}.get(i,'tasks')))
                self._nav_page_map[self.nav.count()-1] = self.pages.count()
                self._nav_section_index[self.nav.count()-1] = i
                # Video editor scrolls independently; removal is a viewport,
                # not a document whose height follows the other tab.
                if i in (5, 8):
                    self.pages.addWidget(page)
                else:
                    self.pages.addWidget(self._scroll_workspace(page))
        self.nav.currentRowChanged.connect(self._select_workspace_page)
        self.nav.setCurrentRow(1)
        # Restore the last workspace on startup (saved only on close).
        try:
            last_section = 0 if os.getenv('VNVOICE_SAFE_START') == '1' else int(self._ui_settings.value('last_section', 5))
            # Older versions saved 8 for the removed Overview page.
            self._navigate_to_page(last_section if 0 <= last_section < len(self._workspace_sections) else 5)
        except (TypeError, ValueError):
            pass
        workspace.addWidget(self.nav)
        workspace.addWidget(self.pages)
        workspace.setStretchFactor(0, 0)
        workspace.setStretchFactor(1, 1)
        root.addWidget(workspace, 1)
        self.workspace_splitter = workspace
        self._compact_nav = False
        self._preferred_compact_nav = False
        self._nav_full_names = {row: self.nav.item(row).text() for row in self._nav_page_map}
        self._task_refresh_timer = QTimer(self)
        self._task_refresh_timer.setInterval(1200)
        self._task_refresh_timer.timeout.connect(self._refresh_tasks)
        self._preferred_compact_nav = str(self._ui_settings.value("compact_nav", "false")).lower() == "true"
        self._set_compact_nav(compact_navigation(self.width(), self._preferred_compact_nav, False))
        self._nav_toggle = QPushButton("☰")
        self._nav_toggle.setToolTip("Thu gọn hoặc mở rộng thanh điều hướng (Ctrl+B)")
        self._nav_toggle.setMaximumWidth(44)
        self._nav_toggle.clicked.connect(self.toggle_navigation)
        hero_layout.insertWidget(0, self._nav_toggle)
        # Compact player/task dock. Controls remain grouped when the window grows.
        self.player_panel = AudioPreview()
        self.player_dock = QFrame()
        self.player_dock.setObjectName('studioPlayerDock')
        self.player_dock.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        # Player dock colors are supplied by the shared palette.
        dock_layout = QVBoxLayout(self.player_dock)
        dock_layout.setContentsMargins(10, 6, 10, 7)
        dock_layout.setSpacing(5)
        dock_header = QHBoxLayout()
        dock_header.setSpacing(7)
        self.player_toggle = QToolButton()
        self.player_toggle.setText('Trình phát âm thanh')
        self.player_toggle.setArrowType(Qt.RightArrow)
        self.player_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.player_toggle.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        self.player_toggle.setCheckable(True)
        self.player_toggle.setChecked(False)
        self.player_toggle.setMinimumHeight(31)
        self.player_toggle.setProperty('studioRole', 'secondary')
        self.player_toggle.setToolTip('Hiện hoặc ẩn trình phát âm thanh')
        self.player_toggle.toggled.connect(self._toggle_player)
        dock_header.addWidget(self.player_toggle)
        self.queue_label = _RemovalStatusLabel('Không có tác vụ đang chạy')
        self.queue_label.setMinimumWidth(0)
        self.queue_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        dock_header.addWidget(self.queue_label, 1)
        self.stop_task = QPushButton('Dừng tác vụ')
        self.stop_task.setProperty('studioRole', 'secondary')
        self.stop_task.setIcon(self.style().standardIcon(QStyle.SP_DialogCloseButton))
        self.stop_task.setToolTip('Yêu cầu dừng tác vụ đang chạy một cách an toàn')
        self.stop_task.setMinimumHeight(30)
        self.stop_task.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
        self.stop_task.clicked.connect(self.request_cancel)
        self.stop_task.setEnabled(bool(getattr(self, "_queue_active", False)))
        dock_actions = QHBoxLayout()
        dock_actions.setSpacing(6)
        dock_actions.addWidget(self.stop_task)
        self.preview_result = QPushButton('Nghe đầu ra')
        self.preview_result.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
        self.preview_result.setToolTip('Mở và nghe tệp âm thanh đầu ra gần nhất')
        self.preview_result.setMinimumHeight(30)
        self.preview_result.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
        self.preview_result.clicked.connect(self._preview_last_audio)
        dock_actions.addWidget(self.preview_result)
        dock_layout.addLayout(dock_header)
        dock_header.addLayout(dock_actions)
        dock_layout.addWidget(self.player_panel)
        self.player_panel.hide()
        progress_row = QHBoxLayout()
        progress_row.setSpacing(8)
        progress_label = QLabel('Tiến trình')
        progress_label.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
        progress_row.addWidget(progress_label)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat('%p%')
        self.progress_bar.setMinimumHeight(22)
        progress_row.addWidget(self.progress_bar, 1)
        dock_layout.addLayout(progress_row)
        root.addWidget(self.player_dock)
        self.setCentralWidget(shell)
        try:
            geometry = None if os.getenv('VNVOICE_SAFE_START') == '1' else self._ui_settings.value('window_geometry')
            if geometry:
                self.restoreGeometry(geometry)
        except (TypeError, RuntimeError):
            pass
        try:
            saved_splitter = None if os.getenv('VNVOICE_SAFE_START') == '1' else self._ui_settings.value("splitter_state")
            if saved_splitter and not self._compact_nav:
                self.workspace_splitter.restoreState(saved_splitter)
        except (TypeError, RuntimeError):
            pass
        self.statusBar().showMessage("Sẵn sàng · Local-first · Ctrl+B: điều hướng")
        from PySide6.QtGui import QShortcut, QKeySequence
        self._nav_shortcut = QShortcut(QKeySequence("Ctrl+B"), self)
        self._nav_shortcut.activated.connect(self.toggle_navigation)
        self._window_recovery_shortcut = QShortcut(QKeySequence("Ctrl+Shift+F10"), self)
        self._window_recovery_shortcut.activated.connect(self._ensure_window_on_screen)
        self._workspace_shortcuts = []
        for sequence, callback in (("Ctrl+K", self._open_command_palette),
                                   ("Ctrl+1", lambda: self._navigate_to_page(0)),
                                   ("Ctrl+2", lambda: self._navigate_to_page(1)),
                                   ("Ctrl+3", lambda: self._navigate_to_page(2)),
                                   ("Ctrl+4", lambda: self._navigate_to_page(3)),
                                   ("Ctrl+5", lambda: self._navigate_to_page(4)),
                                   ("Ctrl+6", lambda: self._navigate_to_page(5)),
                                   ("Ctrl+7", lambda: self._navigate_to_page(6)),
                                   ("Ctrl+8", lambda: self._navigate_to_page(7)),
                                   ("Ctrl+9", lambda: self._navigate_to_page(8))):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(callback)
            self._workspace_shortcuts.append(shortcut)
        self._workspace_status = QLabel("Ctrl+K: tìm chức năng")
        self._workspace_status.setToolTip("Chuyển nhanh giữa 9 phân hệ")
        self._workspace_status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self._workspace_status.setMinimumWidth(0)
        self.statusBar().addPermanentWidget(self._workspace_status)
        # Native static hover and focus only.
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
        logging.info("Startup: applying appearance")
        self._apply_preferences()
        logging.info("Startup: refreshing voice library")
        self.refresh_voices()
        # refresh_voices already refreshes both speaker tables.
        self._session_autosave_timer.start()
        self._voice_sync_timer.start()
        self._task_refresh_timer.start()
        logging.info("Startup: MainWindow initialized")

    def toggle_navigation(self):
        self._preferred_compact_nav = not self._compact_nav
        self._set_compact_nav(self._preferred_compact_nav)
        self._ui_settings.setValue("compact_nav", self._preferred_compact_nav)

    def _set_compact_nav(self, compact):
        self._compact_nav = bool(compact)
        for row, full in self._nav_full_names.items():
            item = self.nav.item(row)
            item.setToolTip(full)
            item.setText("" if compact else full.split("  ", 1)[-1])
            item.setSizeHint(QSize(54 if compact else 195, 34))
        for row in range(self.nav.count()):
            if row not in self._nav_page_map:
                self.nav.item(row).setHidden(compact)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.nav.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.nav.setIconSize(QSize(24 if compact else 21, 24 if compact else 21))
        self.nav.setTextElideMode(Qt.ElideRight)
        self.nav.setSpacing(2)
        self.nav.setMinimumWidth(82 if compact else 150)
        self.nav.setMaximumWidth(82 if compact else 260)
        self.workspace_splitter.setSizes([82 if compact else 210, max(400, self.width()-(82 if compact else 210))])

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Compact automatically on narrow windows, retaining the saved preference.
        if hasattr(self, "_nav_full_names") and hasattr(self, "_preferred_compact_nav"):
            compact = compact_navigation(self.width(), self._preferred_compact_nav, self._compact_nav)
            if compact != self._compact_nav:
                self._set_compact_nav(compact)
        if hasattr(self, "_brand_subtitle"):
            self._brand_subtitle.setVisible(self.width() >= 1050)
            self._brand_title.setText("◉  VNVoice Studio 18.0" if self.width() >= 1050 else "VNVoice Studio")
            self._fit_activity_header()
        if hasattr(self, '_video_workspace_wide'):
            self._reflow_video_workspace()
        if hasattr(self, "video_widget"):
            self.video_widget._fit_height()
        if hasattr(self, "remove_preview"):
            panel = self.remove_preview.parentWidget()
            if hasattr(panel, "adjust_preview"):
                panel.adjust_preview()
        if hasattr(self, "player_panel"):
            self.player_panel.wave.setVisible(self.height() >= 720)
        if hasattr(self, "_workspace_status"):
            self._workspace_status.setVisible(self.width() >= 1000)

    def closeEvent(self, event):
        """Remember the window and selected workspace across restarts."""
        logging.info("Lifecycle: MainWindow close requested spontaneous=%s", event.spontaneous())
        if getattr(self, '_queue_active', False) or self.queue:
            answer = QMessageBox.question(self, 'Tác vụ đang chạy',
                'Có tác vụ đang chạy. Hủy tác vụ trước khi thoát để tránh mất dữ liệu.\nYêu cầu hủy và giữ ứng dụng mở?',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if answer == QMessageBox.Yes:
                pending = list(self.queue)
                try:
                    self.queue.clear()
                except Exception:
                    self.statusBar().showMessage('Không thể lưu trạng thái hủy hàng đợi. Hãy thử lại.',8000)
                    event.ignore()
                    return
                if getattr(self, '_clone_pending_callback', None) is not None and any(item[2] is self._clone_pending_callback for item in pending):
                    self._clone_busy = False; self._clone_pending_callback = None
                    self.clone_quality_status.setText("Tác vụ trong hàng đợi đã được hủy")
                    self._clone_refresh_controls()
                self.request_cancel()
            event.ignore()
            return
        if (self._voice_scan_worker.pending is not None and self._voice_scan_request
                and self._voice_scan_request[1] in ('apply', 'remove_apply')):
            QMessageBox.information(self, 'Thư viện giọng', 'Đang ghi thay đổi đã xác nhận. Hãy đóng cửa sổ sau khi hoàn tất.')
            event.ignore()
            return
        self._video_autosave_session()
        self._closing_window = True
        from shiboken6 import isValid
        timer = getattr(self, '_speaker_metrics_timer', None)
        if timer is not None and isValid(timer): timer.stop()
        self._disconnect_timeline_updates()
        if hasattr(self, "pro_timeline"):
            self.pro_timeline.release_preview(final=True)
        self._voice_scan_worker.invalidate()
        self._voice_scan_poll_timer.stop()
        self._voice_scan_next = None
        try:
            settings = getattr(self, '_ui_settings', QSettings('VNVoice', 'Studio65'))
            settings.setValue('window_geometry', self.saveGeometry())
            row = self.nav.currentRow()
            settings.setValue('last_section', self._nav_section_index.get(row, 5))
            settings.setValue("compact_nav", self._preferred_compact_nav)
            settings.setValue("splitter_state", self.workspace_splitter.saveState())
            settings.sync()
        except (RuntimeError, TypeError):
            pass
        super().closeEvent(event)
        logging.info("Lifecycle: MainWindow close accepted=%s", event.isAccepted())

    def hideEvent(self, event):
        logging.info("Lifecycle: MainWindow hidden spontaneous=%s", event.spontaneous())
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if getattr(self, "_closing_window", False):
            self._closing_window = False
            if self._voice_scan_worker.pending is not None:
                self._voice_scan_poll_timer.start()
            self._connect_timeline_updates()
        handle = self.windowHandle()
        if handle is not None and not getattr(self, '_screen_guard_connected', False):
            handle.screenChanged.connect(self._watch_window_screen)
            self._screen_guard_connected = True
            self._watch_window_screen(handle.screen())
        QTimer.singleShot(0, self._ensure_window_on_screen)

    def _watch_window_screen(self, screen):
        previous = getattr(self, '_guard_screen', None)
        if previous is not None:
            try:
                previous.availableGeometryChanged.disconnect(self._schedule_window_guard)
            except (RuntimeError, TypeError):
                pass
        self._guard_screen = screen
        if screen is not None:
            screen.availableGeometryChanged.connect(self._schedule_window_guard)
        self._schedule_window_guard()

    def _schedule_window_guard(self, *_):
        QTimer.singleShot(0, self._ensure_window_on_screen)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            self._schedule_window_guard()

    def _ensure_window_on_screen(self):
        """Fit the native frame, including the title bar, not just client area."""
        if getattr(self, "_closing_window", False): return
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None or self.isMaximized() or self.isMinimized() or self.isFullScreen():
            return
        available = screen.availableGeometry()
        if available.isEmpty():
            return
        frame, client = self.frameGeometry(), self.geometry()
        from .workspace_core import fit_client_to_screen
        margins = (client.left()-frame.left(), client.top()-frame.top(),
                   frame.right()-client.right(), frame.bottom()-client.bottom())
        rect = (client.x(), client.y(), client.width(), client.height())
        bounds = (available.x(), available.y(), available.width(), available.height())
        # Allow compact workspaces on screens with limited logical pixels (high DPI).
        self.setMinimumSize(min(760, max(1, bounds[2]-max(0,margins[0])-max(0,margins[2]))),
                            min(540, max(1, bounds[3]-max(0,margins[1])-max(0,margins[3]))))
        target = fit_client_to_screen(rect, bounds, margins, (self.minimumWidth(), self.minimumHeight()))
        if target != rect:
            self.setGeometry(*target)

    def _open_command_palette(self):
        """Find any workspace without duplicating its business logic."""
        from .workspace_core import rank_workspaces
        entries = [(i, label) for i, (label, _) in enumerate(self._workspace_sections)]
        query, accepted = QInputDialog.getText(self, 'Tìm chức năng · Ctrl+K',
            'Nhập tên chức năng (giọng, sách, ghép video, phụ đề, tác vụ...):')
        if not accepted:
            return
        ranked = rank_workspaces(entries, query)
        if not ranked:
            QMessageBox.information(self, 'Tìm chức năng', 'Không tìm thấy phân hệ phù hợp.')
            return
        if len(ranked) == 1:
            self._navigate_to_page(ranked[0][0])
            return
        names = [name for _, name in ranked]
        choice, ok = QInputDialog.getItem(self, 'Chọn phân hệ', 'Kết quả:', names, 0, False)
        if ok:
            self._navigate_to_page(ranked[names.index(choice)][0])

    def _open_model_center(self):
        self._navigate_to_page(7)
        self.model_center_toggle.setChecked(True)

    def _navigate_to_page(self, index):
        """Navigate via sidebar so selected state and page stay synchronized."""
        for row, page_index in self._nav_page_map.items():
            if self._nav_section_index.get(row) == index:
                self.nav.setCurrentRow(row)
                return

    def _select_workspace_page(self, row):
        index = self._nav_page_map.get(row)
        if index is not None:
            changed = self.pages.currentIndex() != index
            self.pages.setCurrentIndex(index)
            if changed and self._nav_section_index.get(row) == 6:
                scroller = self.pages.currentWidget()
                if isinstance(scroller, QScrollArea):
                    scroller.verticalScrollBar().setValue(0)
            try:
                self._workspace_status.setText(self._workspace_sections[self._nav_section_index[row]][0].strip() + ' · Ctrl+K')
            except (AttributeError, IndexError, KeyError):
                pass
            section_index = self._nav_section_index.get(row)
            for button in getattr(self, 'workflow_buttons', []):
                button.setProperty('activeStep', (section_index == 6 and 'Nhận dạng' in button.text()) or (section_index == 5 and 'Nhận dạng' not in button.text()))
                button.style().unpolish(button)
                button.style().polish(button)

    def _toggle_player(self, visible):
        self.player_panel.setVisible(visible)
        self.player_toggle.setArrowType(Qt.DownArrow if visible else Qt.RightArrow)

    def _fit_activity_header(self):
        """Reserve explicit vertical space even when the workspace is compressed."""
        if not hasattr(self, '_hero') or not hasattr(self, 'header_state'):
            return
        brand = self._brand_title.sizeHint().height()
        if not self._brand_subtitle.isHidden():
            brand += self._brand_subtitle.sizeHint().height() + 4
        nav = self._nav_toggle.sizeHint().height() if hasattr(self,'_nav_toggle') else 0
        height = max(brand, nav, self.header_state.sizeHint().height()) + 12
        self._hero.setFixedHeight(max(48, height))

    def _set_activity_state(self, state):
        from .activity_visual import ACTIVITY_STATES, activity_style
        label, tip, _, _, _ = ACTIVITY_STATES[state]
        self.header_state.setText(label)
        self.header_state.setToolTip(tip)
        # Local QSS deliberately survives application theme changes.
        self.header_state.setStyleSheet(activity_style(state))
        self.header_state.updateGeometry()
        self._fit_activity_header()
        self._speaker_activity_changed(state)

    def request_cancel(self):
        if not self._queue_active:
            self.statusBar().showMessage("Không có tác vụ đang chạy")
            return
        self.cancel_event.set()
        self.statusBar().showMessage('Đã yêu cầu hủy; tác vụ hỗ trợ hủy sẽ dừng tại điểm an toàn.')
        self._set_activity_state("cancelling")

    def enqueue(self, fn, *args, success=None, on_error=None, **kwargs):
        try:
            self.queue.append((fn,args,success,on_error,kwargs))
        except Exception:
            message='Không thể ghi nhận tác vụ vào hàng đợi. Kiểm tra quyền ghi dữ liệu rồi thử lại.'
            self.statusBar().showMessage(message,8000)
            if on_error is not None: on_error(message)
            return
        self._sync_speaker_controls()
        self.queue_label.setText(f'Hàng đợi: {len(self.queue)} tác vụ')
        self._start_next()

    def _start_next(self):
        if self._queue_active or not self.queue:
            return
        if self.thread is not None:
            try:
                if self.thread.isRunning():
                    QTimer.singleShot(200, self._start_next)
                    return
            except RuntimeError:
                self.thread = None
                self.worker = None
        composer=getattr(self,'_long_video_workspace',None)
        if composer is not None: composer.stop_preview()
        fn,args,success,on_error,kwargs=self.queue.pop(0)
        self._active_task_ticket=getattr(self.queue,'active_ticket',None)
        self._queue_active=True
        self._task_started_at = time.monotonic()
        self._task_admitted_at = None
        self._task_resource_forecast = None
        self.cancel_event.clear()
        self._failure_callback = on_error
        self._active_task_name = getattr(fn, "__name__", "Tác vụ")
        from .speaker_workspace import speaker_stage
        self._active_speaker_stage = speaker_stage(fn)
        self._speaker_stage_state = None
        self._sync_speaker_controls()
        self.queue_label.setText(f'Đang chạy · còn {len(self.queue)} tác vụ')
        try:
            self._launch_worker(fn,*args,success=success,**kwargs)
        except Exception as exc:
            if 'Worker trước chưa kết thúc' in str(exc):
                # Re-queue at front and wait cleanly instead of spamming a modal error loop.
                if hasattr(self.queue, 'insert'):
                    self.queue.insert(0, (fn,args,success,on_error,kwargs))
                else:
                    self.queue.append((fn,args,success,on_error,kwargs))
                self._queue_active=False
                self._active_speaker_stage = None
                self._sync_speaker_controls()
                QTimer.singleShot(250, self._start_next)
                return
            from .gui_task_queue import finish_ticket
            finish_ticket(self._active_task_ticket,'failed',type(exc).__name__)
            self._active_task_ticket=None
            self._task_failed(str(exc))
            self._queue_active=False
            self._active_speaker_stage = None
            self._sync_speaker_controls()
            QTimer.singleShot(0, self._start_next)

    def _run_async(self, fn, *args, success=None, **kwargs):
        self.enqueue(fn, *args, success=success, **kwargs)

    def _launch_worker(self, fn, *args, success=None, **kwargs):
        if self.thread is not None:
            try:
                running = self.thread.isRunning()
            except RuntimeError:
                self.thread = None
                self.worker = None
            else:
                if running:
                    raise RuntimeError("Worker trước chưa kết thúc")
        self._success_callback = success
        from .long_video_composer import compose_long_video, inspect_composition
        if fn in (compose_long_video, inspect_composition):
            kwargs["cancel"] = self.cancel_event
            if fn is compose_long_video:
                kwargs["progress"] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        from .video_mixer import render_mixed_video
        from .render_snapshot import render_with_snapshot
        if fn in (render_video, render_mixed_video, render_with_snapshot):
            if 'progress' not in kwargs:
                kwargs['progress'] = lambda done,total,path: self.progress_signal.emit(done,total,path)
            import inspect as _insp
            try:
                _params = _insp.signature(fn).parameters
                if 'stop_event' in _params and 'stop_event' not in kwargs:
                    kwargs['stop_event'] = self.cancel_event
                elif 'cancel' in _params and 'cancel' not in kwargs:
                    kwargs['cancel'] = self.cancel_event
            except (TypeError, ValueError):
                pass
        if fn is ocr_pdf:
            kwargs['cancel'] = self.cancel_event
            kwargs['progress'] = lambda done,total: self.progress_signal.emit(done,total,"OCR PDF")
        if fn is synthesize_long and 'progress' not in kwargs:
            kwargs['progress'] = lambda completed,total,path: self.progress_signal.emit(completed,total,path)
        if fn is synthesize_long:
            kwargs['cancel']=self.cancel_event
            kwargs.setdefault('shared_audio', True)
        from .video_ocr import recognize_visual, preview_ocr
        from .ocr_setup import prepare_ocr
        from .rapid_setup import prepare_rapid
        from .roi_tracking import track_regions
        from .embedded_subtitles import list_text_streams, extract_text_stream
        from .subtitle_region_auto import scan_region
        if fn in (recognize_visual, prepare_ocr, prepare_rapid, preview_ocr, track_regions, list_text_streams, extract_text_stream, scan_region):
            kwargs['cancel'] = self.cancel_event
            kwargs['progress'] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        from .voice_reference_quality import inspect_reference, inspect_reference_deep, prepare_reference
        if fn in (inspect_reference, prepare_reference):
            kwargs["cancel"] = self.cancel_event
        if fn is inspect_reference_deep:
            kwargs["cancel"] = self.cancel_event
            kwargs["progress"] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        from .asr_setup import prepare_asr
        if fn is prepare_asr:
            kwargs["cancel"] = self.cancel_event
            kwargs["progress"] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        from .subtitle_context_review import managed_review
        from .speaker_context_review import managed_review as speaker_managed_review
        from .speaker_acoustic_workspace import review_project_audio
        from .visual_speaker_workspace import review_visual_project
        from .unified_av_workspace import review_unified_project
        if fn in (managed_review, speaker_managed_review, review_project_audio, review_visual_project, review_unified_project):
            kwargs["cancel"] = self.cancel_event
            kwargs["progress"] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        from .region_asr import recognize_region
        from .region_asr import recognize_cue_regions
        from .dialogue_recovery import recognize_timeline_regions, scan_uncovered_audio
        if fn in (transcribe_video, recognize_region) or fn in (recognize_cue_regions, recognize_timeline_regions, scan_uncovered_audio):
            kwargs['progress'] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
            kwargs['cancel'] = self.cancel_event
        if fn is diarize_video:
            kwargs['cancel'] = self.cancel_event
            kwargs['progress'] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        from .voice_classifier import analyze_cues
        if fn is analyze_cues or fn in (self._video_gender_mode_worker, self._video_analyze_casting_worker):
            kwargs["cancel"] = self.cancel_event
            kwargs["progress"] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        from .local_translation import local_translate_cues
        from .hymt_translation import translate_cues as hymt_translate_cues
        if fn in (gemini_translate_cues, local_translate_cues):
            kwargs['cancel'] = self.cancel_event
            kwargs['progress'] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        if fn is hymt_translate_cues:
            kwargs['cancel'] = self.cancel_event
            kwargs['progress'] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        from .audio_mixer import mix_audio
        from .music_post import edit_music
        if fn in (concat_audio, normalize_audio, transcode_audio, edit_music):
            kwargs["cancel"] = self.cancel_event
        if fn is mix_audio:
            kwargs['cancel'] = self.cancel_event
            kwargs['progress'] = lambda done,total,stage: self.progress_signal.emit(done,total,stage)
        thread = QThread(self)
        if fn in (transcribe_video, recognize_visual, scan_region, recognize_timeline_regions, scan_uncovered_audio):
            from .recognition_workspace import run_profiled
            worker = TaskWorker(run_profiled, fn, args, kwargs, PROJECT_DIR / 'recognition_reports')
        else:
            worker = TaskWorker(fn, *args, **kwargs)
        from .gui_task_queue import task_kind
        worker.task_kind = task_kind(fn)
        worker.task_ticket = getattr(self,'_active_task_ticket',None)
        worker.admission_cancel = self.cancel_event
        worker.forecast.connect(self._on_worker_forecast)
        worker.waiting.connect(self._on_worker_waiting)
        worker.admitted.connect(self._on_worker_admitted)
        self.thread, self.worker = thread, worker
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._on_worker_finished)
        worker.failed.connect(self._on_worker_failed)
        worker.cancelled.connect(self._on_worker_cancelled)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.cancelled.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(self._on_thread_stopped)
        thread.finished.connect(thread.deleteLater)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFormat('Đang khởi tạo · chưa có dữ liệu tiến độ')
        self.progress_bar.setToolTip('')
        self._set_activity_state("running")
        self.statusBar().showMessage("Đang xử lý tác vụ…")
        thread.start()

    @Slot(object)
    def _on_worker_forecast(self, forecast):
        self._task_resource_forecast = forecast
        if forecast.get('low_headroom'):
            self.progress_bar.setToolTip('Lịch sử tác vụ tương tự cho thấy RAM dự phòng có thể thấp; đây là cảnh báo, không phải dự báo chính xác.')

    @Slot()
    def _on_worker_admitted(self):
        self._task_admitted_at = time.monotonic()
        if not self.cancel_event.is_set(): self._set_activity_state('running')
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFormat('Đang khởi tạo · chưa có dữ liệu tiến độ')
        forecast = getattr(self, '_task_resource_forecast', None)
        self.statusBar().showMessage('Đang xử lý tác vụ…' + (' · RAM dự phòng có thể thấp' if forecast and forecast.get('low_headroom') else ''))

    @Slot(str)
    def _on_worker_waiting(self, message):
        if not self.cancel_event.is_set(): self._set_activity_state('waiting')
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFormat('Đang chờ tài nguyên')
        self.statusBar().showMessage(message)

    @Slot(int, int, str)
    def _update_progress(self, done, total, path):
        self._speaker_stage_progress(done, total, path)
        if total <= 0:
            self.progress_bar.setRange(0, 0)
            self.progress_bar.setToolTip(str(path))
            self.statusBar().showMessage(str(path))
            return
        tenths = max(0, min(999, round(1000*done/total)))
        percent = tenths//10
        if self.progress_bar.maximum()!=100:
            self.progress_bar.setRange(0, 100)
        if self.progress_bar.value()!=percent:
            self.progress_bar.setValue(percent)
        fmt = f'{tenths/10:.1f}%' if tenths%10 else f'{percent}%'
        if self.progress_bar.format()!=fmt:
            self.progress_bar.setFormat(fmt)
        detail = str(path) if total==1000 else f'{done}/{total} · {path}'
        if self.progress_bar.toolTip()!=detail:
            self.progress_bar.setToolTip(detail)
        if self.statusBar().currentMessage()!=detail:
            self.statusBar().showMessage(detail)

    @Slot()
    def _on_thread_stopped(self):
        if getattr(self,'_publication_in_progress',False):
            self._thread_stop_pending=True
            return
        from .gui_task_queue import finish_ticket
        finish_ticket(getattr(self,'_active_task_ticket',None),'interrupted')
        self._active_task_ticket=None
        self.thread = None
        self.worker = None
        self._queue_active=False
        self._active_speaker_stage = None
        self._sync_speaker_controls()
        self.queue_label.setText(f'Hàng đợi: {len(self.queue)} tác vụ')
        pending=getattr(self,'_subtitle_completion_pending',None)
        self._subtitle_completion_pending=None
        if pending and not self.queue:
            QTimer.singleShot(0,pending)
        else:
            mixed=getattr(self,'_mixed_subtitle_review',None)
            if mixed is not None: mixed.automatic=False
        QTimer.singleShot(0,self._start_next)

    @Slot(str)
    def _on_worker_failed(self, error):
        self._publication_in_progress=True
        try:
            self._task_failed(error)
        finally:
            self._publication_in_progress=False
            if getattr(self,'_thread_stop_pending',False):
                self._thread_stop_pending=False
                self._on_thread_stopped()

    @Slot(str)
    def _on_worker_cancelled(self, message):
        self._publication_in_progress=True
        try:
            mixed=getattr(self,'_mixed_subtitle_review',None)
            if mixed is not None: mixed.automatic=False
            memory_pause = message.startswith('Tạm dừng tạo giọng để bảo vệ RAM')
            self._set_activity_state("ram_pause" if memory_pause else "stopped")
            self.progress_bar.setRange(0, 100)
            if not memory_pause: self.progress_bar.setValue(0)
            self.progress_bar.setFormat('Tạm dừng · RAM thấp · %p%' if memory_pause else 'Đã dừng')
            self.statusBar().showMessage(message, 0 if memory_pause else 8000)
            if memory_pause and getattr(self, 'doc_auto_resume', None) is not None and self.doc_auto_resume.isChecked():
                retry_state = getattr(self, '_last_tts_retry_state', None)
                if retry_state and retry_state.get('kind') == 'audiobook' and retry_state.get('retries', 0) < 3:
                    retry_state['retries'] += 1
                    attempt = retry_state['retries']
                    delays = (10, 20, 30)
                    delay_s = delays[min(attempt - 1, len(delays) - 1)]
                    trim_process_memory()
                    _tot_gb, _avail_gb = memory_status_gb()
                    self.statusBar().showMessage(
                        f'RAM còn {_avail_gb:.2f} GB · sẽ tự tiếp tục từ checkpoint sau {delay_s}s (lần {attempt}/3)…',
                        0,
                    )
                    def _do_auto_resume(st=retry_state):
                        if self.cancel_event.is_set() or getattr(self, '_queue_active', False):
                            return
                        trim_process_memory()
                        _, avail_now = memory_status_gb()
                        if avail_now > 0 and avail_now < 1.20 and st.get('retries', 0) < 3:
                            QTimer.singleShot(8000, lambda: _do_auto_resume(st))
                            self.statusBar().showMessage(f'Đang chờ RAM phục hồi ({avail_now:.2f} GB / cần ≥ 1.20 GB)…', 0)
                            return
                        self.cancel_event.clear()
                        self.enqueue(st['fn'], *st['args'], **st['kwargs'])
                    QTimer.singleShot(delay_s * 1000, _do_auto_resume)
            recovery = self._failure_callback
            self._failure_callback = None
            self._active_task_name = None
            self._suppress_task_error_dialog = False
            if recovery is not None:
                try:
                    recovery(message)
                except Exception:
                    logging.exception('Không thể phục hồi điều khiển sau khi hủy')
        finally:
            self._publication_in_progress=False
            if getattr(self,'_thread_stop_pending',False):
                self._thread_stop_pending=False
                self._on_thread_stopped()

    @Slot(object)
    def _on_worker_finished(self, result):
        self._publication_in_progress=True
        try:
            self._task_done(result, self._success_callback)
        finally:
            self._publication_in_progress=False
            if getattr(self,'_thread_stop_pending',False):
                self._thread_stop_pending=False
                self._on_thread_stopped()

    @Slot(object, object)
    def _task_done(self, result, callback):
        self.progress_bar.setRange(0, 100)
        if isinstance(result,str) and Path(result).is_file() and Path(result).suffix.lower() in (".wav",".mp3",".flac",".ogg"):
            try:
                self._last_audio_output = result
                self.player_panel.load(result)
                self.player_toggle.setChecked(True)
            except Exception:pass
        try:
            from .workflow_outcome import receipt, workflow_outcome, display_progress
            tts_receipt=None
            if self._active_task_name in ('synthesize_long', 'synthesize') and isinstance(result, str):
                try:
                    from .quality_center import audio_output_evidence
                    issues, metrics = audio_output_evidence(result)
                    self._record_quality('TTS output', result, issues, metrics, 'audio metadata only; not pronunciation verification')
                    if not issues and Path(result).is_file() and Path(result).stat().st_size:
                        tts_receipt=receipt('tts','completed','reported',total=1,done=1)
                    if issues: tts_receipt=receipt('tts','needs_review','reported',total=1,done=1,review=1,reasons=['quality_warning'])
                except Exception:
                    self._record_quality('TTS output', result, [(0,'warning','Không đọc được metadata âm thanh')], scope='audio metadata only')
                    tts_receipt=receipt('tts','needs_review','reported',total=1,done=1,review=1,reasons=['metadata_unavailable'])
            callback_outcome=None
            if callback:
                callback_outcome=callback(result)
            else:
                QMessageBox.information(self, "VNVoice", str(result))
            from .task_outcome import story_outcome
            outcome=story_outcome(result)
            from .recognition_outcome import recognition_outcome
            recognition=recognition_outcome(callback_outcome) or recognition_outcome(result)
            workflow=workflow_outcome(callback_outcome) or workflow_outcome(result) or tts_receipt
            pending=workflow is not None and workflow['disposition']=='pending'
            if pending:
                workflow=receipt('unverified','incomplete','not_applied',reasons=['missing_receipt'])
            elif workflow is None and recognition is None and outcome is None:
                workflow=receipt('unverified','needs_review','reported',reasons=['missing_receipt'])
            ticket=getattr(self,'_active_task_ticket',None)
            if ticket is not None:
                if pending:
                    ticket.publish('incomplete',applied=False)
                elif workflow is not None:
                    ticket.publish(workflow['outcome'],receipt=workflow)
                elif recognition is not None:
                    ticket.publish(recognition['outcome'],applied=recognition.get('published'))
                else:
                    ticket.publish(outcome['outcome'])
            if workflow is not None:
                state=workflow['outcome']
                self._set_activity_state('stopped' if state=='cancelled' else state)
                self.progress_bar.setValue(display_progress(workflow))
                self.progress_bar.setFormat(workflow['outcome_label'])
                self.statusBar().showMessage(workflow['outcome_label'],8000)
            elif recognition is not None:
                try:
                    from .quality_center import execution_report
                    execution_report(PROJECT_DIR/'quality_reports',(self._active_task_name or 'ASR')+': GUI publication',
                                     recognition['outcome'],telemetry={'recognition_outcome':recognition})
                except Exception:logging.exception('Recognition publication audit not saved')
                self._set_activity_state(recognition['outcome'])
                self.progress_bar.setValue(99 if recognition.get('published') else 0)
                self.progress_bar.setFormat(recognition['outcome_label'])
                self.statusBar().showMessage(recognition['outcome_label'],8000)
            elif outcome and outcome['outcome']!='completed':
                state=outcome['outcome']
                self._set_activity_state('stopped' if state=='cancelled' else state)
                scope=outcome['scope_targets']
                self.progress_bar.setValue(min(99,int(100*outcome['completed_targets']/scope)) if scope else 0)
                self.progress_bar.setFormat(outcome['outcome_label'])
                self.statusBar().showMessage(outcome['outcome_label'], 8000)
            else:
                self._set_activity_state('completed')
                self.progress_bar.setValue(100)
                self.progress_bar.setFormat('Hoàn thành · %p%')
                self.statusBar().showMessage("Hoàn tất", 5000)
        except Exception as exc:
            # A post-processing/UI callback must not leave task controls locked.
            from .gui_task_queue import finish_ticket
            finish_ticket(getattr(self,'_active_task_ticket',None),'failed',type(exc).__name__)
            try:
                from .quality_center import execution_report
                execution_report(PROJECT_DIR/'quality_reports', (self._active_task_name or 'task') + ': GUI finalization', 'failed', error_type=type(exc).__name__)
            except Exception:
                logging.exception('GUI finalization report not saved')
            self._task_failed(f"Không thể hoàn tất bước sau xử lý: {exc}")
        finally:
            self._failure_callback = None
            self._active_task_name = None

    @Slot(str)
    def _task_failed(self, error):
        mixed=getattr(self,'_mixed_subtitle_review',None)
        if mixed is not None: mixed.automatic=False
        logging.error("Task %s failed: %s", self._active_task_name, error)
        self._set_activity_state("failed")
        self.progress_bar.setRange(0, 100)
        from .media_decode_diagnostics import SOURCE_DAMAGE_MESSAGE
        damaged_source = SOURCE_DAMAGE_MESSAGE in error
        self.progress_bar.setValue(min(99,self.progress_bar.value()))
        self.progress_bar.setFormat('Lỗi nguồn media' if damaged_source else 'Lỗi · có thể chỉnh và chạy lại')
        self.statusBar().showMessage("Nguồn media không đầy đủ — chọn lại nguồn" if damaged_source else "Tác vụ thất bại — chỉnh cấu hình rồi thử lại", 8000)
        recovery = self._failure_callback
        self._failure_callback = None
        self._active_task_name = None
        try:
            if recovery is not None:
                recovery(error)
        except Exception as recovery_error:
            logging.exception('Không thể phục hồi điều khiển sau lỗi: %s', recovery_error)
        if not getattr(self, '_suppress_task_error_dialog', False):
            QMessageBox.critical(self, "VNVoice · Lỗi tác vụ", error if damaged_source else error + "\n\nTHỬ LẠI: chỉnh thông số rồi chạy lại tác vụ.")
        self._suppress_task_error_dialog = False

    def _long_video_tab(self):
        from .long_video_workspace import LongVideoWorkspace
        return LongVideoWorkspace(self)

    def _preview_last_audio(self):
        path = getattr(self, '_last_audio_output', '')
        if path and Path(path).is_file():
            self.preview_audio(path)
            self.player_toggle.setChecked(True)
        else:
            QMessageBox.information(self, 'Nghe đầu ra', 'Chưa có tệp âm thanh đầu ra trong phiên này.')

    def _named_export(self, source, task, suffix, *, language='', title='', folder=None):
        return available_path(suggested_path(folder or folder_for(self.preferences, 'exports'),
                              source, task, suffix, language=language, title=title),
                              getattr(self, '_export_reserved', set()))

    def _task_export(self, source, task, suffix, *, field=None, language='', title='', folder=None):
        reserved = getattr(self, '_export_reserved', None)
        if reserved is None:
            reserved = self._export_reserved = set()
        raw = field.text().strip() if field is not None else ''
        previous = field.property('vnvoice_auto_output') if field is not None else None
        if raw and raw != previous:
            candidate = output_path(raw, suffix)
            if source and candidate.resolve() == Path(source).resolve():
                raise ValueError('Không ghi đè lên file nguồn.')
            target = available_path(candidate, reserved)
        else:
            target = self._named_export(source, task, suffix, language=language, title=title, folder=folder or (Path(previous).parent if previous else None))
        target.parent.mkdir(parents=True, exist_ok=True)
        reserved.add(str(target))
        if field is not None:
            field.setText(str(target))
            field.setProperty('vnvoice_auto_output', str(target))
        return target

    def _reserve_dialog_output(self, path, suffix, sources=()):
        candidate = output_path(path, suffix)
        if any(p and Path(p).resolve() == candidate.resolve() for p in sources):
            raise ValueError('Không ghi đè lên file nguồn.')
        reserved = getattr(self, '_export_reserved', None)
        if reserved is None:
            reserved = self._export_reserved = set()
        target = available_path(candidate, reserved)
        reserved.add(str(target))
        return target

    def _auto_subtitle_export(self, cues, source, task, language=''):
        try:
            path = publish_subtitles(cues, self._named_export(source, task, '.srt', language=language), write_srt)
            self.video_srt.setText(str(path))
            self.statusBar().showMessage('Đã lưu phụ đề: ' + str(path), 10000)
            return path
        except Exception as exc:
            logging.exception('Automatic subtitle export failed')
            QMessageBox.warning(self, 'Lưu tự động', 'Phụ đề vẫn còn trong trình biên tập; chưa lưu được file: ' + str(exc))
            return None

    def _clone_tab(self):
        w = _CloneWorkspace()
        left = QWidget(); right = QWidget()
        for column in (left, right):
            column.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        lcol = QVBoxLayout(left); rcol = QVBoxLayout(right)
        for column in (lcol, rcol):
            column.setContentsMargins(0, 0, 0, 0); column.setSpacing(8)
        w.columns.addWidget(left, 1); w.columns.addWidget(right, 1)

        def group(title, parent):
            box = QGroupBox(title); body = QVBoxLayout(box)
            body.setContentsMargins(10, 12, 10, 10); body.setSpacing(6)
            parent.addWidget(box); return body

        def action(text, callback, body):
            button = QPushButton(text); button.clicked.connect(callback)
            button.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
            body.addWidget(button); return button

        info = group("01 · Thông tin giọng", lcol)
        self.clone_name = QLineEdit(); self.clone_name.setPlaceholderText("Tên giọng trong thư viện")
        info.addWidget(self.clone_name)
        self.clone_notes = QTextEdit(); self.clone_notes.setMaximumHeight(76)
        self.clone_notes.setPlaceholderText("Ghi chú (vùng miền, chất giọng, quyền sử dụng)…")
        info.addWidget(self.clone_notes)
        source = group("02 · Mẫu tham chiếu", lcol)
        self.clone_path = QLineEdit(); self.clone_path.setPlaceholderText("Chọn file âm thanh")
        pathrow = QHBoxLayout(); pathrow.addWidget(self.clone_path, 1)
        action("Chọn file", lambda: self.open_audio(self.clone_path), pathrow); source.addLayout(pathrow)
        self.clone_audio_info = QLabel("Chưa chọn file tham chiếu")
        self.clone_audio_info.setWordWrap(True); source.addWidget(self.clone_audio_info)
        self.clone_audio_info.setToolTip("Khuyến nghị mẫu sạch, một người nói, khoảng 3–8 giây. Thời lượng không bảo đảm chất lượng clone.")
        controls = QHBoxLayout(); source.addLayout(controls)
        self.clone_preview_btn = action("Nghe mẫu", lambda: self.preview_audio(self.clone_path.text()), controls)
        self.clone_folder_btn = action("Mở thư mục", lambda: self._clone_open_folder(self.clone_path.text()), controls)
        controls.addStretch(1)
        self.clone_prepare_btn = action("Tạo mẫu đã chuẩn hóa", self._prepare_clone_reference, source)
        self.clone_prepare_btn.setToolTip("Tạo WAV riêng: cắt khoảng tín hiệu rất nhỏ ở hai đầu, giữ đệm và giới hạn khuếch đại. Không sửa file gốc, không tách nhạc.")
        transcript = group("03 · Transcript tham chiếu", lcol)
        self.clone_transcript = QTextEdit(); self.clone_transcript.setMaximumHeight(108)
        self.clone_transcript.setPlaceholderText("Nhập lời đọc gốc để đối chiếu (không bắt buộc)")
        transcript.addWidget(self.clone_transcript)
        trow = QHBoxLayout(); transcript.addLayout(trow)
        self.clone_load_text_btn = action("Nạp TXT", self._clone_load_transcript, trow)
        self.clone_asr_btn = action("Nhận dạng offline", lambda: self._audit_clone_deep(recognize_only=True), trow)
        trow.addStretch(1)
        lcol.addStretch(1)

        quality = group("04 · Phân tích chất lượng", rcol)
        self.clone_quality_status = QLabel("Chưa phân tích mẫu")
        self.clone_quality_status.setTextFormat(Qt.PlainText); self.clone_quality_status.setWordWrap(True)
        self.clone_quality_status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        quality.addWidget(self.clone_quality_status)
        qrow = QHBoxLayout(); quality.addLayout(qrow)
        self.clone_audit_btn = action("Kiểm tra tín hiệu", self._audit_clone_reference, qrow)
        self.clone_deep_btn = action("Kiểm chứng offline", self._audit_clone_deep, qrow)
        self.clone_deep_btn.setToolTip("Đối chiếu transcript bằng Whisper và ước tính số người nói bằng Sherpa-ONNX.")
        registration = group("05 · Đăng ký thư viện", rcol)
        self.clone_register_status = QLabel("Chưa đăng ký mẫu hiện tại")
        self.clone_register_status.setWordWrap(True); self.clone_register_status.setTextFormat(Qt.PlainText)
        registration.addWidget(self.clone_register_status)
        row = QHBoxLayout(); registration.addLayout(row)
        self.clone_register_btn = action("Đăng ký giọng", self.do_register_voice, row); row.addStretch(1)
        trial = group("06 · Tạo và nghe bản thử", rcol)
        self.clone_test = QTextEdit(); self.clone_test.setMaximumHeight(110)
        self.clone_test.setPlaceholderText("Nhập câu thử bằng giọng tham chiếu…"); trial.addWidget(self.clone_test)
        self.clone_output = QLineEdit(); self.clone_output.setPlaceholderText("Tự đặt tên khi để trống")
        outrow = QHBoxLayout(); outrow.addWidget(self.clone_output, 1)
        action("Nơi lưu", self._clone_choose_output, outrow); trial.addLayout(outrow)
        testrow = QHBoxLayout(); trial.addLayout(testrow)
        self.clone_test_btn = action("Tạo bản thử", self.do_clone_test, testrow)
        self.clone_listen_btn = action("Nghe kết quả", lambda: self.preview_audio(self._clone_last_output), testrow)
        testrow.addStretch(1)
        rcol.addStretch(1)
        self._clone_last_output = ""; self._clone_busy = False; self._clone_audit = None
        self.clone_path.textChanged.connect(self._update_clone_audio_info)
        self.clone_name.textChanged.connect(self._clone_name_changed)
        self.clone_test.textChanged.connect(self._clone_refresh_controls)
        self.clone_transcript.textChanged.connect(self._clone_transcript_changed)
        self._clone_refresh_controls()
        return w

    def _clone_choose_output(self):
        suggested = self._named_export(self.clone_path.text(), "Clone", ".wav", title=self.clone_name.text().strip())
        path, _ = QFileDialog.getSaveFileName(self, "Lưu bản thử", self.clone_output.text() or str(suggested), "WAV (*.wav)")
        if path:
            self.clone_output.setText(str(output_path(path, ".wav", create_parent=False)))
            self.clone_output.setProperty('vnvoice_auto_output', None)

    def _clone_open_folder(self, path):
        try: QDesktopServices.openUrl(QUrl.fromLocalFile(str(audio_input_path(path).resolve().parent)))
        except Exception as exc: QMessageBox.warning(self, "Mẫu giọng", str(exc))

    def _clone_load_transcript(self):
        path, _ = QFileDialog.getOpenFileName(self, "Nạp transcript", "", "Văn bản (*.txt)")
        if path:
            try:
                if Path(path).stat().st_size > 1024*1024: raise ValueError("Transcript quá lớn (tối đa 1 MB)")
                self.clone_transcript.setPlainText(Path(path).read_text(encoding="utf-8-sig"))
            except Exception as exc: QMessageBox.warning(self, "Transcript", str(exc))

    def _clone_signature(self):
        from .voice_reference_quality import reference_signature
        try: return reference_signature(audio_input_path(self.clone_path.text()))
        except (OSError, ValueError): return None

    def _clone_refresh_controls(self, *_):
        valid = self._clone_signature() is not None
        ready = valid and not self._clone_busy
        for button in (self.clone_audit_btn, self.clone_deep_btn, self.clone_prepare_btn, self.clone_asr_btn):
            button.setEnabled(ready)
        self.clone_preview_btn.setEnabled(valid); self.clone_folder_btn.setEnabled(valid)
        self.clone_register_btn.setEnabled(ready and bool(self.clone_name.text().strip()))
        self.clone_test_btn.setEnabled(ready and bool(self.clone_test.toPlainText().strip()))
        self.clone_listen_btn.setEnabled(bool(self._clone_last_output and Path(self._clone_last_output).is_file()))

    def _clone_name_changed(self, *_):
        self.clone_register_status.setText("Chưa đăng ký tên giọng hiện tại")
        self._clone_refresh_controls()

    def _clone_transcript_changed(self):
        self._clone_audit = None
        self.clone_quality_status.setText("Transcript đã thay đổi · cần kiểm chứng lại")

    def _update_clone_audio_info(self, path):
        self._clone_audit = None
        self.clone_quality_status.setText("Chưa phân tích mẫu hiện tại")
        self.clone_register_status.setText("Chưa đăng ký mẫu hiện tại")
        self._clone_last_output = ""
        try:
            import soundfile as sf
            p = audio_input_path(path); info = sf.info(str(p))
            if not self.clone_name.text().strip(): self.clone_name.setText(p.stem)
            self.clone_audio_info.setText(f"{info.duration:.1f} giây · {info.samplerate:,} Hz · {info.channels} kênh · {p.stat().st_size / 1048576:.1f} MB" +
                (" · Khuyến nghị 3–8 giây" if not 3 <= info.duration <= 8 else ""))
        except Exception:
            self.clone_audio_info.setText("Chưa đọc được mẫu · kiểm tra file và định dạng")
        self._clone_refresh_controls()

    def _clone_queue(self, fn, *args, success, status, **kwargs):
        self._clone_busy = True; self.clone_quality_status.setText(status); self._clone_refresh_controls()
        def done(result):
            try: success(result)
            finally:
                self._clone_busy = False; self._clone_pending_callback = None; self._clone_refresh_controls()
        def failed(error):
            self._clone_busy = False; self._clone_pending_callback = None; self.clone_quality_status.setText("Tác vụ chưa hoàn thành · có thể chạy lại")
            self._clone_refresh_controls()
        self._clone_pending_callback = done
        self.enqueue(fn, *args, success=done, on_error=failed, **kwargs)

    def _clone_report(self, result, signature, transcript=None):
        if self._clone_signature() != signature or (transcript is not None and self.clone_transcript.toPlainText().strip() != transcript): return
        self._clone_audit = (signature, result)
        self._record_quality('Clone reference', signature[0], [(0,'warning',w) for w in result['warnings']], {k:result[k] for k in ('duration','rms_dbfs','rate','near_clip_fraction','quiet_fraction','speaker_candidates','transcript_cer') if k in result}, 'signal and optional ASR/speaker checks')
        details = (f"{result['duration']:.2f}s · RMS {result['rms_dbfs']:.1f} dBFS · {result['rate']} Hz"
                   f"\nGần clipping: {result['near_clip_fraction']:.2%} · Tín hiệu nhỏ: {result['quiet_fraction']:.1%}")
        if 'dc_offset' in result:
            details += f"\nDC: {result['dc_offset']:.2%} · Mức khối P10/P90: {result['block_p10_dbfs']}/{result['block_p90_dbfs']} dBFS"
        if 'speaker_candidates' in result: details += f"\nỨng viên người nói: {result['speaker_candidates']}"
        if 'transcript_cer' in result: details += f"\nCER: {result['transcript_cer']:.1%}"
        if 'recognized' in result: details += "\nASR: " + result['recognized']
        details += "\n" + ("\n".join(result['warnings']) or "Không phát hiện cảnh báo trong các phép đo đã chạy.")
        details += "\nChưa đánh giá nhạc nền; kết quả AI chỉ là tham khảo."
        self.clone_quality_status.setText(details)

    def _audit_clone_reference(self):
        from .voice_reference_quality import inspect_reference
        signature = self._clone_signature()
        if not signature: return
        self._clone_queue(inspect_reference, signature[0], success=lambda result: self._clone_report(result, signature), status="Đang chờ kiểm tra tín hiệu…")

    def _audit_clone_deep(self, *, recognize_only=False):
        from .voice_reference_quality import inspect_reference_deep
        signature = self._clone_signature()
        if not signature: return
        transcript = self.clone_transcript.toPlainText().strip()
        model_size = 'small'
        if transcript or recognize_only:
            from .model_manager import inventory
            available = [m['name'] for m in inventory() if m['ready']]
            if not available:
                QMessageBox.warning(self, 'Mẫu giọng', 'Chưa có model Whisper cục bộ.'); return
            model_size, ok = QInputDialog.getItem(self, 'Model kiểm chứng', 'Whisper đã cài:', available, len(available)-1, False)
            if not ok: return
        def show(result):
            if self._clone_signature() != signature or self.clone_transcript.toPlainText().strip() != transcript: return
            if recognize_only and not transcript and result.get('recognized'):
                self.clone_transcript.setPlainText(result['recognized'])
                self._clone_report(result, signature)
            else: self._clone_report(result, signature, transcript)
        self._clone_queue(inspect_reference_deep, signature[0], transcript=transcript, model_size=model_size,
                          recognize=recognize_only, check_speakers=not recognize_only, success=show, status="Đang chờ kiểm chứng offline…")

    def _prepare_clone_reference(self):
        from .voice_reference_quality import prepare_reference
        signature = self._clone_signature()
        if not signature: return
        try: target = self._task_export(signature[0], "Reference", ".wav")
        except Exception as exc: QMessageBox.warning(self, "Đầu ra", str(exc)); return
        def show(result):
            if self._clone_signature() != signature: return
            if QMessageBox.question(self, "Mẫu đã chuẩn hóa", f"Đã lưu: {result['path']}\nSử dụng mẫu mới thay cho mẫu hiện tại?", QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes) == QMessageBox.Yes:
                self.clone_path.setText(result['path'])
                self._clone_report(result['quality'], self._clone_signature())
            else: self.clone_quality_status.setText("Đã lưu mẫu riêng: " + result['path'])
        self._clone_queue(prepare_reference, signature[0], str(target), success=show, status="Đang chờ chuẩn hóa mẫu…")

    def do_register_voice(self):
        signature = self._clone_signature(); name = self.clone_name.text().strip()
        if not signature or not name: return
        audit = self._clone_audit
        if not audit or audit[0] != signature or audit[1]['warnings']:
            if QMessageBox.question(self, "Kiểm tra mẫu", "Mẫu chưa kiểm tra hoặc có cảnh báo. Vẫn đăng ký?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes: return
        from .db import get_voice
        safe = ''.join(c for c in name if c.isalnum() or c in ' _-').strip()
        if get_voice(safe) and QMessageBox.question(self, "Tên giọng đã tồn tại", "Cập nhật hồ sơ giọng này?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes: return
        def show(result):
            self.refresh_voices()
            if self._clone_signature() == signature and self.clone_name.text().strip() == name:
                self.clone_register_status.setText("Đã đăng ký: " + name)
                self.clone_quality_status.setText("Đã lưu hồ sơ giọng. Có thể tạo bản thử.")
        self._clone_queue(register_voice, name, signature[0], self.clone_notes.toPlainText(), success=show, status="Đang chờ đăng ký giọng…")

    def do_clone_test(self):
        signature = self._clone_signature(); text = self.clone_test.toPlainText().strip()
        if not signature or not text: return
        try: target = self._task_export(signature[0], "Clone", ".wav", field=self.clone_output, title=self.clone_name.text().strip())
        except Exception as exc: QMessageBox.warning(self, "Đầu ra", str(exc)); return
        def show(result):
            if self._clone_signature() == signature:
                self._clone_last_output = str(result); self.clone_quality_status.setText("Đã lưu bản thử: " + str(result))
        self._clone_queue(synthesize_long, text, str(target), reference_audio=signature[0], verify_signal=True, success=show, status="Đang chờ tạo bản thử…")

    def _library_tab(self):
        w = QWidget(); layout = QVBoxLayout(w)
        layout.addWidget(QLabel("Tự đồng bộ thư mục giọng. Mục mất nguồn được đánh dấu; chỉ gỡ đăng ký khi xác nhận."))
        self.voice_list = QListWidget(); layout.addWidget(self.voice_list, 1)
        self.voice_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.voice_library_status = QLabel(); layout.addWidget(self.voice_library_status)
        btn = QPushButton("Quét thư mục"); btn.clicked.connect(self.refresh_voices)
        sync = QPushButton('Đồng bộ đường dẫn'); sync.clicked.connect(self._sync_voice_library)
        tag=QPushButton("Gắn nhãn giọng");tag.clicked.connect(self.tag_voice)
        play=QPushButton("▶ Nghe mẫu");play.clicked.connect(self.play_selected_voice)
        layout.addWidget(_CompactCommandBar(btn, sync, tag, play))
        remove = QPushButton('Gỡ mục mất nguồn đã chọn')
        remove.clicked.connect(lambda: self._remove_missing_voices(False))
        remove_all = QPushButton('Gỡ tất cả mục mất nguồn')
        remove_all.clicked.connect(lambda: self._remove_missing_voices(True))
        layout.addWidget(_CompactCommandBar(remove, remove_all))
        return w

    def _remove_missing_voices(self, all_missing=False):
        records = () if all_missing else tuple(item.data(Qt.UserRole) for item in self.voice_list.selectedItems())
        self._request_voice_scan('remove_all' if all_missing else 'remove_selected', records)

    def _request_voice_scan(self, mode='refresh', approved=()):
        if getattr(self, '_closing_window', False) or getattr(self, '_settings_saving', False):
            return
        previous = (self._voice_scan_signature, *self._voice_scan_display) if mode == 'auto' and self._voice_scan_display is not None and self._voice_scan_signature is not None else None
        request = (self.preferences['voice_dir'], mode, tuple(approved), previous)
        if self._voice_scan_worker.pending is not None:
            # Preserve an explicit confirmation/apply ahead of a refresh.
            if mode != 'auto' and (self._voice_scan_next is None or
                                   self._voice_scan_next[1] in ('auto', 'refresh')):
                self._voice_scan_next = request
            return
        self._voice_scan_request = request
        if self._voice_scan_worker.start(request):
            self._voice_scan_poll_timer.start()
            if mode != 'auto' and hasattr(self, 'voice_library_status'):
                self.voice_library_status.setText('Đang quét thư viện giọng…')

    def _sync_voice_library(self):
        self._request_voice_scan('plan')

    def _auto_sync_voice_library(self):
        if QApplication.activeModalWidget() is None:
            self._request_voice_scan('auto')

    def _poll_voice_library_scan(self):
        if QApplication.activeModalWidget() is not None:
            return
        request = self._voice_scan_request
        try:
            result = self._voice_scan_worker.poll(request)
            if result is None or getattr(self, '_closing_window', False):
                return
            if request[0] != self.preferences['voice_dir']:
                return
            if result.get('unchanged'):
                return
            if 'removal_plan' in result:
                records = result['removal_plan']
                if not records:
                    QMessageBox.information(self, 'Thư viện giọng', 'Không có mục mất nguồn đủ điều kiện gỡ.')
                    self._request_voice_scan('refresh')
                    return
                names = ', '.join(r['name'] for r in records[:10])
                if QMessageBox.question(self, 'Gỡ đăng ký giọng',
                        f'{len(records)} mục: {names}\nChỉ gỡ hồ sơ và nhãn, không xóa audio. Dự án cũ có thể cần gán lại giọng. Tiếp tục?',
                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
                    self._request_voice_scan('remove_apply', records)
                else:
                    self._request_voice_scan('refresh')
                return
            if 'plan' in result:
                plan = result['plan']
                approved = plan['remove_records']
                if approved:
                    names = ', '.join(plan['remove'][:8])
                    if QMessageBox.question(self, 'Xác nhận gỡ giọng khỏi danh sách',
                            f"Có {len(approved)} mục mất nguồn: {names}\nChỉ gỡ đăng ký, không xóa audio. Tiếp tục?",
                            QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                        self._request_voice_scan('refresh')
                        return
                self._request_voice_scan('apply', approved)
                return
            display = (result['voices'], result['statuses'])
            if display != self._voice_scan_display or request[1] != 'auto' or self._voice_scan_signature is None:
                self._render_voice_library(*display)
                self._voice_scan_display = display
            self._voice_scan_signature = result['signature']
            if result.get('error'):
                self.voice_library_status.setText('Không thể quét thư mục: ' + result['error'])
            if request[1] == 'remove_apply':
                r = result['result']
                QMessageBox.information(self, 'Thư viện giọng', f"Đã gỡ {r['removed']} mục; bỏ qua {r['approved']-r['removed']} mục không còn đủ điều kiện.")
            if request[1] == 'apply':
                r = result['result']
                QMessageBox.information(self, 'Đồng bộ thư viện',
                    f"Đã quét {r['scanned']} file; thêm {r['added']}; sửa {r['updated']}; gỡ {r['removed']} mục.\n"
                    f"Mất nguồn: {len(r['missing'])}; chưa truy cập: {len(r['unavailable'])}; chưa chắc chắn: {len(r['ambiguous'])}")
        except Exception as exc:
            logging.warning('Không thể quét thư viện giọng: %s', exc)
            if hasattr(self, 'voice_library_status'):
                self.voice_library_status.setText('Quét thư viện thất bại: ' + str(exc))
        finally:
            if self._voice_scan_worker.pending is None:
                self._voice_scan_poll_timer.stop()
                queued, self._voice_scan_next = self._voice_scan_next, None
                if queued and queued[0] == self.preferences['voice_dir']:
                    self._request_voice_scan(queued[1], queued[2])

    def refresh_voices(self, reconcile=True):
        self._request_voice_scan('refresh')

    def _render_voice_library(self, voices, statuses):
        for combo_name in ("batch_voice", "doc_voice"):
            combo = getattr(self, combo_name, None)
            if combo:
                labels = ["Mặc định"] + [v["name"] for v in voices]
                if [combo.itemText(i) for i in range(combo.count())] == labels:
                    continue
                current = combo.currentText()
                combo.clear()
                combo.addItem("Mặc định")
                # Preset labels are loaded from the installed VieNeu SDK on demand
                # by the engine; the default token is always safe.
                for v in voices: combo.addItem(v["name"])
                idx = combo.findText(current)
                if idx >= 0: combo.setCurrentIndex(idx)
        dub_combo = getattr(self, 'video_dub_voice', None)
        if dub_combo is not None:
            previous = dub_combo.currentData()
            dub_combo.blockSignals(True)
            dub_combo.clear()
            dub_combo.addItem('Giọng mặc định', '')
            for v in voices: dub_combo.addItem(v['name'], v['name'])
            index = dub_combo.findData(previous)
            dub_combo.setCurrentIndex(index if index >= 0 else 0)
            dub_combo.blockSignals(False)
        if hasattr(self, 'video_voice_bindings'):
            self._video_refresh_speaker_voices()
        if hasattr(self, "conversation_speaker_table"):
            self._refresh_speaker_table("conversation")
        if hasattr(self, "subtitle_speaker_table"):
            self._refresh_speaker_table("subtitle")
        if hasattr(self, "voice_list"):
            selected = {item.data(Qt.UserRole)['id'] for item in self.voice_list.selectedItems() if item.data(Qt.UserRole)}
            self.voice_list.clear()
            missing = unavailable = 0
            for v in voices:
                status = statuses.get(v['id'], 'unavailable')
                missing += status == 'missing'; unavailable += status == 'unavailable'
                label = {'ready':'Có nguồn', 'missing':'Mất nguồn', 'unavailable':'Chưa truy cập được'}[status]
                item = QListWidgetItem(f'{v["name"]} · {label} · {v["reference_path"]}')
                item.setData(Qt.UserRole, v); item.setToolTip(v['reference_path'])
                self.voice_list.addItem(item)
                item.setSelected(v['id'] in selected)
            self.voice_library_status.setText(f'{len(voices)} giọng · {missing} mất nguồn · {unavailable} chưa truy cập được')

    def _batch_tab(self):
        w = QWidget(); layout = QVBoxLayout(w)
        layout.addWidget(QLabel("Mỗi dòng là một đoạn; có thể chọn file TXT hoặc CSV có cột text."))
        self.batch_text = QTextEdit(); self.batch_text.setPlaceholderText("Đoạn thứ nhất\nĐoạn thứ hai")
        layout.addWidget(self.batch_text, 1)
        row = QHBoxLayout(); self.batch_voice = QComboBox(); self.batch_voice.addItem("Mặc định")
        row.addWidget(QLabel("Giọng:")); row.addWidget(self.batch_voice, 1)
        btn = QPushButton("Chạy batch"); btn.clicked.connect(self.do_batch)
        load = QPushButton("Nạp TXT/CSV"); load.clicked.connect(self.load_batch)
        layout.addLayout(row)
        layout.addWidget(_CompactCommandBar(load, btn))
        return w

    def load_batch(self):
        p, _ = QFileDialog.getOpenFileName(self, "Chọn TXT/CSV", "", "Text/CSV (*.txt *.csv)")
        if not p: return
        if p.lower().endswith(".csv"):
            with open(p, encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.batch_text.setPlainText("\n".join(r.get("text", "") for r in rows))
        else:
            self.batch_text.setPlainText(Path(p).read_text(encoding="utf-8-sig"))

    def do_batch(self):
        lines = [x.strip() for x in self.batch_text.toPlainText().splitlines() if x.strip()]
        if lines:
            if getattr(self, 'doc_use_glossary', None) is not None and self.doc_use_glossary.isChecked():
                gp = self.doc_glossary_path.text().strip()
                if gp and Path(gp).is_file():
                    try:
                        from .smart_text_studio import load_glossary, apply_glossary
                        entries = load_glossary(gp)
                        lines = [apply_glossary(ln, entries)[0] for ln in lines]
                    except (OSError, ValueError, json.JSONDecodeError) as exc:
                        logging.debug('Batch glossary skipped: %s', exc)
            self._run_async(batch_from_lines, lines, self.batch_voice.currentText())

    def _docs_tab(self):
        w = QWidget(); layout = QVBoxLayout(w)
        layout.addWidget(QLabel("Tài liệu lớn · chỉ tải bản xem trước, xử lý theo chương và lưu tiến độ tự động."))
        row = QHBoxLayout(); self.doc_path = QLineEdit(); self.doc_path.setReadOnly(True)
        b = QPushButton("Mở tài liệu"); b.clicked.connect(self.load_doc)
        row.addWidget(self.doc_path, 1); row.addWidget(b)
        ocr = QPushButton('OCR PDF → TXT'); ocr.clicked.connect(self.do_ocr); row.addWidget(ocr)
        layout.addLayout(row)
        self.doc_pdf_ocr = QCheckBox('Tự OCR trang PDF không có văn bản khi xuất')
        self.doc_pdf_ocr.setChecked(True)
        self.doc_pdf_ocr.setToolTip('Chỉ OCR trang thiếu lớp chữ; cần Tesseract và Poppler. Trang vẫn trống sẽ được báo lỗi để tránh mất nội dung.')
        pdf_row = QHBoxLayout(); pdf_row.addWidget(self.doc_pdf_ocr,1)
        self.doc_pdf_language = QComboBox()
        for label,lang in [('Việt + Anh','vie+eng'),('Trung giản thể + Anh','chi_sim+eng'),('Trung phồn thể + Anh','chi_tra+eng'),('Anh','eng')]:
            self.doc_pdf_language.addItem(label,lang)
        self.doc_pdf_language.setToolTip('Ngôn ngữ OCR của tài liệu PDF; cần gói ngôn ngữ Tesseract tương ứng.')
        pdf_row.addWidget(self.doc_pdf_language); layout.addLayout(pdf_row)
        self.doc_isolated = QCheckBox('Tách tiến trình audiobook')
        self.doc_isolated.setChecked(True)
        layout.addWidget(self.doc_isolated)
        _tts_rec = recommend_tts_settings()
        self.doc_auto_resume = QCheckBox('Tự tiếp tục khi RAM phục hồi (tối đa 3 lần)')
        self.doc_auto_resume.setChecked(True)
        self.doc_auto_resume.setEnabled(self.doc_isolated.isChecked())
        self.doc_isolated.toggled.connect(self.doc_auto_resume.setEnabled)
        self.doc_auto_resume.setToolTip('Khi RAM thấp tạm dừng tại checkpoint, tự thu hồi RAM và chờ 10s→20s→30s để tiếp tục tự động thay vì dừng hẳn.')
        layout.addWidget(self.doc_auto_resume)
        self.doc_low_ram_stable = QCheckBox('Chế độ bền bỉ RAM thấp (máy 8 GB · giảm đỉnh ONNX)')
        self.doc_low_ram_stable.setChecked(_tts_rec['tier'] == 'low_ram')
        self.doc_low_ram_stable.setToolTip('Tự giữ tách tiến trình, giảm kích thước đoạn (≤ 420 ký tự), giải phóng RAM trước mỗi tác vụ và tự thử lại khi RAM phục hồi.')
        layout.addWidget(self.doc_low_ram_stable)
        self.doc_content_cache = QCheckBox('Tái sử dụng audio giống hệt giữa các tài liệu')
        self.doc_content_cache.setEnabled(self.doc_isolated.isChecked())
        self.doc_content_cache.setToolTip('Thử nghiệm · chỉ dùng worker riêng và hồ sơ model cục bộ nhận diện được; chạy offline nếu có hồ sơ. Giới hạn WAV dùng chung 1 GiB, không xóa checkpoint cũ. Bỏ tick để dùng checkpoint RC168.')
        self.doc_isolated.toggled.connect(self.doc_content_cache.setEnabled)
        self.doc_isolated.toggled.connect(lambda enabled: self.doc_content_cache.setChecked(False) if not enabled else None)
        layout.addWidget(self.doc_content_cache)
        self.doc_quality = QCheckBox('Kiểm tra chất lượng đoạn đọc')
        self.doc_quality.setToolTip('Kiểm tra tín hiệu và thời lượng; thử lại audio không hợp lệ một lần. Không tự xác nhận đúng nội dung.')
        self.doc_quality_asr = QCheckBox('Đối chứng ASR đoạn nghi vấn')
        self.doc_quality_asr.setToolTip('Tùy chọn chậm hơn, cần model Whisper offline đã cài. Chỉ kiểm chứng đoạn có mật độ ký tự bất thường.')
        self.doc_quality_asr.setEnabled(False)
        self.doc_quality.toggled.connect(self.doc_quality_asr.setEnabled)
        self.doc_quality.toggled.connect(lambda checked: self.doc_quality_asr.setChecked(False) if not checked else None)
        quality_row = QHBoxLayout(); quality_row.addWidget(self.doc_quality); quality_row.addWidget(self.doc_quality_asr); quality_row.addStretch(1)
        layout.addLayout(quality_row)
        self.doc_stats = QLabel('Chưa mở tài liệu')
        layout.addWidget(self.doc_stats)
        self.doc_text = QTextEdit()
        self.doc_text.setPlaceholderText('Xem trước nội dung. Với tài liệu lớn, chỉ hiển thị một phần để tránh treo giao diện.')
        layout.addWidget(self.doc_text, 1)
        self.doc_chapters = QListWidget()
        self.doc_chapters.setMaximumHeight(110)
        layout.addWidget(QLabel('Mục lục chương (tối đa 300 chương đầu):'))
        layout.addWidget(self.doc_chapters)
        row2 = QHBoxLayout()
        self.doc_voice = QComboBox(); self.doc_voice.addItem("Mặc định")
        row2.addWidget(QLabel('Giọng đọc:')); row2.addWidget(self.doc_voice, 1)
        self.doc_format = QComboBox(); self.doc_format.addItems(['wav', 'mp3'])
        row2.addWidget(QLabel('Định dạng:')); row2.addWidget(self.doc_format)
        self.doc_chunk = QSpinBox(); self.doc_chunk.setRange(250,900)
        _pref_chunk = int(self.preferences['chunk_size'])
        if _tts_rec['tier'] == 'low_ram' and _pref_chunk > 460:
            _pref_chunk = int(_tts_rec['chunk_size'])
        self.doc_chunk.setValue(max(250, min(900, _pref_chunk)))
        row2.addWidget(QLabel('Ký tự/đoạn:')); row2.addWidget(self.doc_chunk)
        layout.addLayout(row2)
        narration_row = QHBoxLayout()
        self.doc_semantic = QCheckBox('Chia đoạn theo ngữ nghĩa')
        self.doc_semantic.setChecked(True)
        self.doc_semantic.setToolTip('Ưu tiên đoạn văn, câu, cụm từ; không tự sửa nội dung. Kích thước đoạn là giới hạn tối đa.')
        self.doc_pronunciation = QCheckBox('Cách đọc tiếng Việt')
        self.doc_pronunciation.setToolTip('Mở rộng đơn vị rõ nghĩa, ngày dd/mm/yyyy sau “ngày” và giờ HH:MM sau “lúc”. Giữ nguyên biểu thức không rõ; tắt nếu đọc ngôn ngữ khác.')
        narration_row.addWidget(self.doc_semantic); narration_row.addWidget(self.doc_pronunciation); narration_row.addStretch(1)
        layout.addLayout(narration_row)
        glossary_row = QHBoxLayout()
        self.doc_use_glossary = QCheckBox('Từ điển phát âm')
        self.doc_use_glossary.setToolTip('Thay thế tên riêng, từ viết tắt và từ nước ngoài bằng cách đọc chuẩn trước khi tạo giọng (JSON/CSV).')
        self.doc_glossary_path = QLineEdit()
        self.doc_glossary_path.setPlaceholderText('Đường dẫn file từ điển (.json / .csv)')
        self.doc_glossary_path.setText(str(QSettings('VNVoice', 'Studio80').value('tts/glossary_path', '') or ''))
        self.doc_use_glossary.setChecked(bool(self.doc_glossary_path.text().strip()))
        gloss_browse = QPushButton('Chọn…')
        gloss_sample = QPushButton('Tạo mẫu')
        def _pick_glossary():
            gp, _ = QFileDialog.getOpenFileName(self, 'Chọn từ điển phát âm', '', 'Từ điển (*.json *.csv);;Tất cả (*)')
            if gp:
                self.doc_glossary_path.setText(gp)
                self.doc_use_glossary.setChecked(True)
                QSettings('VNVoice', 'Studio80').setValue('tts/glossary_path', gp)
        def _create_sample_glossary():
            sp, _ = QFileDialog.getSaveFileName(self, 'Lưu từ điển phát âm mẫu', 'tu_dien_phat_am.json', 'JSON (*.json)')
            if not sp:
                return
            try:
                from .smart_text_studio import GlossaryEntry, save_glossary
                save_glossary(sp, [
                    GlossaryEntry(term='AI', reading='ây ai', note='Viết tắt tiếng Anh'),
                    GlossaryEntry(term='PDF', reading='pê đê ép', note='Định dạng tài liệu'),
                    GlossaryEntry(term='VNVoice', reading='Vê En Voi', note='Tên ứng dụng'),
                    GlossaryEntry(term='YouTube', reading='Diu Túp', note='Nền tảng video'),
                ])
                self.doc_glossary_path.setText(sp)
                self.doc_use_glossary.setChecked(True)
                QSettings('VNVoice', 'Studio80').setValue('tts/glossary_path', sp)
                self.statusBar().showMessage(f'Đã tạo từ điển mẫu: {Path(sp).name}', 6000)
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, 'Từ điển phát âm', f'Không thể lưu mẫu: {exc}')
        gloss_browse.clicked.connect(_pick_glossary)
        gloss_sample.clicked.connect(_create_sample_glossary)
        self.doc_glossary_path.textChanged.connect(lambda val: QSettings('VNVoice', 'Studio80').setValue('tts/glossary_path', val.strip()))
        glossary_row.addWidget(self.doc_use_glossary)
        glossary_row.addWidget(self.doc_glossary_path, 1)
        glossary_row.addWidget(gloss_browse)
        glossary_row.addWidget(gloss_sample)
        layout.addLayout(glossary_row)
        self.doc_adaptive = QCheckBox('Chia đoạn thích ứng nội dung (thử nghiệm)')
        self.doc_adaptive.setToolTip('Giảm giới hạn đoạn khi chữ Hán hoặc dấu ngắt dày; không đổi theo RAM để giữ checkpoint. Tắt để dùng kế hoạch RC172.')
        layout.addWidget(self.doc_adaptive)
        selection_row = QHBoxLayout()
        selection_row.addWidget(QLabel('Phạm vi chương:'))
        self.doc_chapter_selection = QLineEdit()
        self.doc_chapter_selection.setPlaceholderText('Tất cả · hoặc 1,3-5')
        self.doc_chapter_selection.setToolTip('Số thứ tự mục chương trong tài liệu đã phân tích, kể cả mở đầu. Với PDF OCR, mục lục có thể thay đổi sau OCR.')
        selection_row.addWidget(self.doc_chapter_selection,1); layout.addLayout(selection_row)
        inspector_row = QHBoxLayout()
        inspect_btn = QPushButton('Xem các đoạn của chương')
        inspect_btn.clicked.connect(self.inspect_doc_chapter)
        inspector_row.addWidget(inspect_btn)
        self.doc_regenerate = QLineEdit()
        self.doc_regenerate.setPlaceholderText('Tạo lại đoạn: VD 2,4-5 (tùy chọn)')
        self.doc_regenerate.setToolTip('Chỉ áp dụng khi chọn đúng một chương. Để trống để tiếp tục checkpoint bình thường.')
        inspector_row.addWidget(self.doc_regenerate, 1)
        layout.addLayout(inspector_row)
        edit_row = QHBoxLayout()
        self.doc_edit_plan = QLineEdit()
        self.doc_edit_plan.setPlaceholderText('Bản sửa đoạn JSON (tùy chọn)')
        self.doc_edit_plan.setToolTip('Xuất bản sửa riêng; không thay đổi tài liệu hoặc audiobook gốc.')
        edit_row.addWidget(self.doc_edit_plan,1)
        edit_browse = QPushButton('Mở bản sửa')
        def choose_edit():
            p, _ = QFileDialog.getOpenFileName(self, 'Mở bản sửa đoạn', '', 'JSON (*.json)')
            if p: self.doc_edit_plan.setText(p)
        edit_browse.clicked.connect(choose_edit); edit_row.addWidget(edit_browse)
        layout.addLayout(edit_row)
        row3 = QHBoxLayout()
        self.doc_output = QLineEdit(str(folder_for(self.preferences,'audiobooks')))
        row3.addWidget(self.doc_output,1)
        choose = QPushButton('Thư mục audiobook')
        choose.clicked.connect(lambda: self._choose_folder(self.doc_output))
        row3.addWidget(choose); layout.addLayout(row3)
        row4 = QHBoxLayout()
        chapter = QPushButton('Xuất tài liệu gốc theo chương')
        chapter.setToolTip('Đọc toàn bộ file nguồn; không dùng phần văn bản xem trước đã chỉnh sửa. Có checkpoint.')
        chapter.clicked.connect(self.export_chapters)
        row4.addWidget(chapter)
        speak = QPushButton('Tạo WAV từ nội dung đang hiển thị')
        speak.setToolTip('Chỉ xử lý nội dung đang hiển thị; dùng Xuất theo chương để xử lý tài liệu đầy đủ')
        speak.clicked.connect(self.do_doc_tts)
        row4.addWidget(speak)
        timeline_btn = QPushButton('Timeline audiobook')
        timeline_btn.setToolTip('Mở audiobook đã xuất; nghe theo chương và tua theo thời gian cộng dồn.')
        timeline_btn.clicked.connect(self.open_audiobook_timeline)
        row4.addWidget(timeline_btn)
        layout.addLayout(row4)
        return w

    def open_audiobook_timeline(self):
        from .audiobook_timeline import load_timeline
        from .audiobook_timeline_gui import AudiobookTimelineDialog
        path, _ = QFileDialog.getOpenFileName(self, 'Mở Timeline audiobook',
            getattr(self, '_last_audiobook_folder', self.doc_output.text()), 'Audiobook (audiobook.json)')
        if not path: return
        try: chapters = load_timeline(path)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self,'Timeline audiobook',str(exc)); return
        self.player_panel.pause()
        self.video_player.pause()
        dialog = AudiobookTimelineDialog(chapters,self)
        try: dialog.exec()
        finally: dialog.deleteLater()

    def _audiobook_export_done(self, folder):
        self._last_audiobook_folder = str(folder)
        self.doc_regenerate.clear()
        QMessageBox.information(self,'Audiobook','Đã xuất các chương vào:\n'+str(folder))

    def inspect_doc_chapter(self):
        from .audiobook_workspace import inspect_chapter
        path = self.doc_path.text().strip()
        if not Path(path).is_file():
            QMessageBox.warning(self, 'Tài liệu', 'Hãy mở tài liệu trước.'); return
        chapter, ok = QInputDialog.getInt(self, 'Kiểm tra chương', 'Số thứ tự chương:', max(1, self.doc_chapters.currentRow()+1), 1, 1000000)
        if not ok: return
        from .audiobook_workspace import chunk_digest, apply_segment_edits, load_edit_plan, checkpoint_audio
        from .book_jobs import _write_manifest
        options = dict(chunk_size=self.doc_chunk.value(), semantic=self.doc_semantic.isChecked(), adaptive=self.doc_adaptive.isChecked(),
                       pronunciation=self.doc_pronunciation.isChecked(), pdf_ocr=self.doc_pdf_ocr.isChecked(),
                       pdf_language=self.doc_pdf_language.currentData())
        voice = self.doc_voice.currentText(); fmt = self.doc_format.currentText()
        use_content_cache = self.doc_isolated.isChecked() and self.doc_content_cache.isChecked()
        edit_path = self.doc_edit_plan.text().strip()
        def show(result):
            dialog = QDialog(self); dialog.setWindowTitle(f"Chương {chapter} · {len(result['chunks'])} đoạn")
            layout = QVBoxLayout(dialog)
            listing = QListWidget(); body = QPlainTextEdit()
            original = result['chunks']; chunks = list(original)
            try:
                if edit_path:
                    plan = load_edit_plan(edit_path, path).get(chapter)
                    if plan:
                        if plan["body_hash"] != chunk_digest(result["body"]): raise ValueError("Chương gốc đã thay đổi.")
                        chunks = apply_segment_edits(original, plan["edits"], options['chunk_size'])
            except (ValueError, OSError) as exc:
                QMessageBox.warning(self, 'Bản sửa', str(exc)); return
            listing.addItems([f'{i+1}. {len(t)} ký tự · {t[:80]}' for i,t in enumerate(chunks)])
            current = [-1]
            player = QMediaPlayer(dialog); audio = QAudioOutput(dialog); player.setAudioOutput(audio)
            def collect():
                if current[0]>=0: chunks[current[0]] = body.toPlainText().strip()
                return [{'index':i+1,'original':chunk_digest(old),'text':new} for i,(old,new) in enumerate(zip(original,chunks)) if old!=new]
            def change(i):
                collect(); player.stop(); current[0]=i
                body.setPlainText(chunks[i] if 0<=i<len(chunks) else '')
            listing.currentRowChanged.connect(change)
            layout.addWidget(listing); layout.addWidget(body); listing.setCurrentRow(0)
            layout.addWidget(QLabel('Sửa văn bản đọc; mỗi đoạn giữ nguyên ID. Lưu bản sửa riêng trước khi xuất.'))
            buttons = QHBoxLayout()
            def listen():
                try:
                    edits = collect(); apply_segment_edits(original, edits, options['chunk_size'])
                    p = checkpoint_audio(result, current[0]+1, voice=voice, format=fmt, edits=edits, content_cache=use_content_cache, **options)
                    if not p: QMessageBox.information(dialog,'Nghe đoạn','Chưa có audio phù hợp. Hãy xuất audiobook trước.'); return
                    player.stop(); player.setSource(QUrl.fromLocalFile(p)); player.play()
                except (ValueError,OSError,RuntimeError) as exc: QMessageBox.warning(dialog,'Nghe đoạn',str(exc))
            def save():
                try:
                    edits = collect(); apply_segment_edits(original, edits, options['chunk_size'])
                    if not edits: QMessageBox.information(dialog,'Bản sửa','Không có đoạn thay đổi.'); return
                    p,_ = QFileDialog.getSaveFileName(dialog,'Lưu bản sửa đoạn',str(Path(path).with_suffix('.chapter-'+str(chapter)+'.edits.json')),'JSON (*.json)')
                    if not p: return
                    target = Path(p)
                    if target.suffix.lower()!='.json': target=target.with_suffix('.json')
                    if target.resolve()==Path(path).resolve(): raise ValueError('Không ghi đè tài liệu gốc.')
                    from .media_integrity import source_unchanged
                    if not source_unchanged(path, result['source_stamp']): raise ValueError('Tài liệu đã thay đổi; mở lại chương.')
                    _write_manifest(target,{'version':1,'source':result['source'],'chapter':chapter,'body_hash':chunk_digest(result['body']),'edits':edits})
                    self.doc_edit_plan.setText(str(target)); self.doc_chapter_selection.setText(str(chapter))
                    self.doc_regenerate.clear(); dialog.accept()
                except (ValueError,OSError) as exc: QMessageBox.warning(dialog,'Bản sửa',str(exc))
            for label, fn in [('Nghe audio đã tạo',listen),('Dừng',player.stop),('Lưu bản sửa',save)]:
                btn=QPushButton(label); btn.clicked.connect(fn); buttons.addWidget(btn)
            layout.addLayout(buttons)
            dialog.resize(760, 520); dialog.exec(); player.stop()
        self.enqueue(inspect_chapter, path, chapter, **options, cancel=self.cancel_event, success=show)

    def do_doc_tts(self):
        text = self.doc_text.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, 'Chưa có nội dung', 'Mở tài liệu hoặc nhập văn bản trước.'); return
        if getattr(self, 'doc_use_glossary', None) is not None and self.doc_use_glossary.isChecked():
            gp = self.doc_glossary_path.text().strip()
            if gp and Path(gp).is_file():
                try:
                    from .smart_text_studio import load_glossary, apply_glossary
                    entries = load_glossary(gp)
                    text, replaced = apply_glossary(text, entries)
                    if replaced:
                        self.statusBar().showMessage(f'Đã áp dụng từ điển phát âm ({replaced} chỗ thay thế).', 5000)
                except (OSError, ValueError, json.JSONDecodeError) as exc:
                    logging.debug('Glossary skipped: %s', exc)
        if self._doc_overview and not self._document_full_loaded:
            choice = QMessageBox.question(self, 'Chỉ là bản xem trước',
                'Chỉ tạo WAV từ nội dung đang hiển thị, không phải toàn bộ tài liệu. Tiếp tục?',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if choice != QMessageBox.Yes: return
        target = self._task_export(self.doc_path.text(), 'Doc-TTS', '.wav', language='vi')
        if getattr(self, 'doc_low_ram_stable', None) is not None and self.doc_low_ram_stable.isChecked():
            trim_process_memory()
        _eff_chunk = min(self.doc_chunk.value(), 420) if (getattr(self, 'doc_low_ram_stable', None) is not None and self.doc_low_ram_stable.isChecked()) else self.doc_chunk.value()
        self._last_tts_retry_state = {'kind': 'doc_tts', 'retries': 0, 'text': text, 'target': str(target), 'chunk_size': _eff_chunk}
        self.enqueue(synthesize_long, text, str(target), voice=self.doc_voice.currentText(), chunk_size=_eff_chunk, semantic=self.doc_semantic.isChecked(), pronunciation=self.doc_pronunciation.isChecked(), adaptive=self.doc_adaptive.isChecked())

    def _show_document_overview(self, result):
        if Path(self.doc_path.text()).resolve() != Path(result['path']).resolve(): return
        self._doc_overview = result
        self._document_full_loaded = not result.get('pdf_missing_pages') and not result.get('preview_truncated',True)
        self.doc_stats.setText(f"{result['characters']:,} ký tự · {result['chapters']} chương · "
                               + ('Toàn bộ nội dung' if self._document_full_loaded else 'Chỉ xem trước')
                               + (f" · {len(result.get('pdf_missing_pages', []))} trang thiếu văn bản" if result.get('pdf_missing_pages') else ''))
        self.doc_text.setPlainText(result['preview'])
        self.doc_chapters.clear()
        self.doc_chapters.addItems([f"{i}. {title}" for i,title in enumerate(result['titles'],1)])
        self.statusBar().showMessage('Đã đọc mục lục và bản xem trước. Chưa tạo âm thanh.')

    def load_doc(self):
        p, _ = QFileDialog.getOpenFileName(self, 'Mở tài liệu', '',
                                          'Documents (*.txt *.md *.pdf *.docx *.epub)')
        if not p: return
        self.doc_path.setText(p)
        self.doc_chapter_selection.clear()
        self.doc_regenerate.clear()
        self.doc_edit_plan.clear()
        self._doc_overview = None
        self.doc_text.clear()
        self.doc_chapters.clear()
        self.doc_stats.setText('Đang phân tích tài liệu trong nền…')
        self.enqueue(document_overview, p, self.preferences['doc_preview_chars'],
                     success=self._show_document_overview)

    def _director_tab(self):
        w=QWidget(); layout=QVBoxLayout(w);layout.setSpacing(6);layout.setContentsMargins(8,8,8,8)
        heading=QLabel('TRUYỆN DÀI  •  Phân vai → Duyệt kết quả → Gắn giọng → Audiobook');heading.setWordWrap(True);layout.addWidget(heading)
        top=QHBoxLayout()
        self.director_file=QLineEdit();self.director_file.setPlaceholderText('Chọn DOCX, TXT, MD hoặc EPUB (mỗi lần phân tích một chương)')
        top.addWidget(self.director_file,1)
        browse=QPushButton('Mở truyện…');browse.clicked.connect(self._director_open);top.addWidget(browse)
        layout.addLayout(top)
        self.director_text=QPlainTextEdit();self.director_text.setPlaceholderText('Dán một chương truyện vào đây. Nội dung gốc sẽ được bảo toàn.');self.director_text.setMinimumHeight(110);self.director_text.setMaximumHeight(180)
        layout.addWidget(self.director_text)
        options=QHBoxLayout()
        self.director_chapter=QLineEdit('Chuong_001');self.director_chapter.setPlaceholderText('Mã chương')
        options.addWidget(QLabel('Chương:'));options.addWidget(self.director_chapter)
        self.director_project=QLineEdit(str(PROJECT_DIR / 'character_director.sqlite3'))
        options.addWidget(QLabel('Dự án:'));options.addWidget(self.director_project,1)
        layout.addLayout(options)
        actions=[]
        for label,handler in [('Phân vai thông minh',self._director_smart),('Lưu dự án',self._director_save),('Mở chương đã lưu',self._director_restore)]:
            b=QPushButton(label);b.clicked.connect(handler);actions.append(b)
        commands=_CompactCommandBar(*actions)
        from .story_ai_presets import PRESETS
        ai=QGroupBox('Tùy chọn phân vai thông minh')
        av=QVBoxLayout(ai)
        model_hint=QLabel('Qwen3.5-4B · CPU · RAM thích ứng · đọc hiểu theo cảnh');model_hint.setWordWrap(True);av.addWidget(model_hint)
        ai_hint=QLabel('Ngân sách thấp: ưu tiên nhóm có nhiều câu chưa rõ vai. Đồng thuận AI vẫn cần duyệt.');ai_hint.setWordWrap(True);av.addWidget(ai_hint)
        modes=QHBoxLayout();modes.addWidget(QLabel('Chế độ:'))
        self.director_ai_mode=QComboBox();self.director_ai_mode.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon);self.director_ai_mode.setMinimumContentsLength(14)
        for label,key in [('Nhanh – không dùng LLM','offline'),('Thông minh – ngân sách tự động','balanced'),('Chuyên sâu – 100 lượt','deep'),('Toàn truyện – tối đa 2.000 lượt','full'),('Tùy chỉnh','custom')]:self.director_ai_mode.addItem(label,key)
        self.director_ai_mode.setCurrentIndex(1);modes.addWidget(self.director_ai_mode,1);av.addLayout(modes)
        disclosure=QToolButton();disclosure.setText('Cấu hình nâng cao');disclosure.setCheckable(True);disclosure.setArrowType(Qt.RightArrow);disclosure.setToolButtonStyle(Qt.ToolButtonTextBesideIcon);disclosure.setProperty('recognitionDisclosure',True);av.addWidget(disclosure)
        advanced=QWidget();advanced.setVisible(False);adv=QVBoxLayout(advanced);adv.setContentsMargins(0,0,0,0);av.addWidget(advanced)
        disclosure.toggled.connect(advanced.setVisible);disclosure.toggled.connect(lambda opened:disclosure.setArrowType(Qt.DownArrow if opened else Qt.RightArrow))
        self.director_resume_ai=QCheckBox('Lưu và khôi phục checkpoint');self.director_resume_ai.setChecked(True);adv.addWidget(self.director_resume_ai)
        self.director_project_memory=QCheckBox('Dùng danh tính đã lưu xuyên chương (thử nghiệm)');self.director_project_memory.setChecked(False);adv.addWidget(self.director_project_memory)
        self.director_chronological=QCheckBox('Đọc theo thứ tự trong đợt + bộ nhớ bằng chứng trên ổ đĩa');self.director_chronological.setChecked(True);adv.addWidget(self.director_chronological)
        ramrow=QHBoxLayout();ramrow.addWidget(QLabel('Bộ nhớ:'))
        self.director_memory_mode=QComboBox();self.director_memory_mode.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon);self.director_memory_mode.setMinimumContentsLength(14)
        for label,value in [('Tự động · 8K',('auto',8192)),('Tiết kiệm · 8K',('low',8192)),('Tiết kiệm tối đa · 4K (thử nghiệm)',('low',4096)),('Cân bằng · 8K',('balanced',8192)),('Tốc độ · 8K',('speed',8192))]:self.director_memory_mode.addItem(label,value)
        ramrow.addWidget(self.director_memory_mode,1);adv.addLayout(ramrow)
        self.director_kv_q8=QCheckBox('KV Q8 (thử nghiệm, cần kiểm chứng chất lượng)');self.director_kv_q8.setChecked(False);adv.addWidget(self.director_kv_q8)
        managed=QPushButton('Kiểm chứng AI theo phương pháp cũ');managed.clicked.connect(self._director_managed_review);adv.addWidget(_CompactCommandBar(managed))
        self._director_verified_models=[]
        self.director_semantic_endpoint=QLineEdit('http://127.0.0.1:8080/v1/chat/completions');adv.addWidget(self.director_semantic_endpoint)
        ar=QHBoxLayout();probe=QPushButton('Kiểm tra model');probe.clicked.connect(self._director_probe_models);ar.addWidget(probe)
        self.director_semantic_model=QComboBox();self.director_semantic_model.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon);self.director_semantic_model.setMinimumContentsLength(12);ar.addWidget(self.director_semantic_model,1);adv.addLayout(ar)
        ar=QHBoxLayout();ar.addWidget(QLabel('Ngân sách lượt AI:'))
        self.director_semantic_budget=QSpinBox();self.director_semantic_budget.setRange(2,2000);self.director_semantic_budget.setValue(40);ar.addWidget(self.director_semantic_budget)
        ar.addWidget(QLabel('Câu/nhóm tối đa:'));self.director_semantic_batch=QSpinBox();self.director_semantic_batch.setRange(1,20);self.director_semantic_batch.setValue(12);ar.addWidget(self.director_semantic_batch);adv.addLayout(ar)
        self.director_review_ai=QPushButton('Kiểm chứng qua dịch vụ thủ công');self.director_review_ai.setEnabled(False);self.director_review_ai.clicked.connect(self._director_semantic_review);adv.addWidget(_CompactCommandBar(self.director_review_ai))
        self.director_semantic_endpoint.textChanged.connect(lambda *_: (self._director_verified_models.clear(),self.director_review_ai.setEnabled(False)))
        def apply_preset(*_):
            values=PRESETS.get(self.director_ai_mode.currentData())
            if values:
                for spin,value in zip((self.director_semantic_budget,self.director_semantic_batch),values):
                    previous=spin.blockSignals(True);spin.setValue(value);spin.blockSignals(previous)
            elif self.director_ai_mode.currentData()=='custom':disclosure.setChecked(True)
        def mark_custom(*_):self.director_ai_mode.setCurrentIndex(self.director_ai_mode.findData('custom'))
        self.director_ai_mode.currentIndexChanged.connect(apply_preset)
        self.director_semantic_budget.valueChanged.connect(mark_custom);self.director_semantic_batch.valueChanged.connect(mark_custom)
        apply_preset()
        self.director_ai_status=QLabel('Cài lần đầu: INSTALL_AI.bat. AI tự dừng dịch vụ do ứng dụng khởi động.');self.director_ai_status.setWordWrap(True);av.addWidget(self.director_ai_status);layout.addWidget(ai);layout.addWidget(commands)
        feedback=QPushButton('Xuất đối chiếu phân vai (.ZIP)…');feedback.clicked.connect(self._director_export_feedback);adv.addWidget(_CompactCommandBar(feedback))
        import_roles=QPushButton('Nhập vai Word…');import_roles.clicked.connect(self._director_import_roles);adv.addWidget(_CompactCommandBar(import_roles))
        hint=QLabel('Bảng phân vai • Nhấp đúp Người nói để sửa. Chọn giọng ở bảng nhân vật.');hint.setWordWrap(True);layout.addWidget(hint)
        self._director_page_size=200
        self._director_gate=StoryRequestGate()
        self._director_segments=[]
        self._director_source=None
        self._director_context_key=None
        self._director_dirty=False
        self._director_review_indices=range(0)
        self._director_visible_rows=[]
        self._director_voice_signature=None
        self._director_voice_project=None
        self._director_quote_aliases={}
        self._director_quote_names=()
        self.director_table=QTableWidget(0,5)
        self.director_table.setHorizontalHeaderLabels(['Loại','Nội dung (xem trước)','Người nói','Xác nhận','Biểu cảm / cách đọc'])
        self.director_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Interactive)
        self.director_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        self.director_table.horizontalHeader().setSectionResizeMode(2,QHeaderView.Interactive)
        self.director_table.horizontalHeader().setSectionResizeMode(3,QHeaderView.Interactive)
        self.director_table.horizontalHeader().setSectionResizeMode(4,QHeaderView.Interactive)
        self.director_table.setColumnWidth(0,100)
        self.director_table.setColumnWidth(3,155)
        self.director_table.setColumnWidth(4,145)
        self.director_table.setColumnWidth(2,145)
        self.director_table.setMinimumHeight(220);self.director_table.setMaximumHeight(480)
        self.director_table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.director_table.horizontalHeader().setMaximumSectionSize(1200)
        self.director_table.setSizeAdjustPolicy(QAbstractItemView.AdjustIgnored)
        self.director_table.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        self.director_table.horizontalHeader().setStretchLastSection(False)
        self.director_table.setTextElideMode(Qt.ElideRight)
        self.director_table.verticalHeader().setDefaultSectionSize(36)
        self.director_table.verticalHeader().setMinimumSectionSize(32)
        self.director_table.setItemDelegateForColumn(2, SpeakerEditorDelegate(self.director_table))
        self.director_table.setWordWrap(False)
        self.director_table.itemChanged.connect(self._director_speaker_changed)
        self.director_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.director_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._director_edit_triggers=self.director_table.editTriggers()
        layout.addWidget(self.director_table)
        pages=QHBoxLayout()
        self.director_filter=QComboBox()
        for label,value in [('Tất cả phân đoạn','all'),('Chỉ lời thoại','dialogue'),('Chưa xác định','unknown'),('Chưa rõ tên','provisional'),('Cần xác nhận','review')]:self.director_filter.addItem(label,value)
        self.director_filter.currentIndexChanged.connect(self._director_filter_changed)
        pages.addWidget(self.director_filter)
        pages.addWidget(QLabel('Trang kết quả:'))
        self.director_page=QSpinBox();self.director_page.setRange(1,1)
        self.director_page.valueChanged.connect(self._director_refresh_page)
        pages.addWidget(self.director_page)
        self.director_page_label=QLabel('0 phân đoạn');pages.addWidget(self.director_page_label,1)
        prev=QPushButton('‹');prev.setToolTip('Trang trước');prev.clicked.connect(lambda:self.director_page.stepDown());pages.addWidget(prev)
        nxt=QPushButton('›');nxt.setToolTip('Trang sau');nxt.clicked.connect(lambda:self.director_page.stepUp());pages.addWidget(nxt)
        layout.addLayout(pages)
        self.director_review_summary=QLabel('Phân vai offline hoặc thủ công. Kiểm tra người nói, sau đó lưu dự án.')
        self.director_review_summary.setWordWrap(True);layout.addWidget(self.director_review_summary)
        voice_hint=QLabel('Nhân vật / Giọng đọc (áp dụng xuyên chương trong cùng dự án)');voice_hint.setWordWrap(True);layout.addWidget(voice_hint)
        manage=[]
        for title,fn in [('＋ Thêm nhân vật',self._director_add_character),('✎ Đổi tên',self._director_rename_character),('Thêm biệt danh',self._director_add_alias),('Xóa nhân vật',self._director_delete_character)]:
            btn=QPushButton(title);btn.clicked.connect(fn);manage.append(btn)
        layout.addWidget(_CompactCommandBar(*manage))
        self.director_voices=QTableWidget(0,2)
        self.director_voices.setHorizontalHeaderLabels(['Nhân vật','Giọng từ thư viện'])
        self.director_voices.horizontalHeader().setSectionResizeMode(0,QHeaderView.Interactive)
        self.director_voices.setColumnWidth(0,220)
        self.director_voices.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        self.director_voices.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.director_voices.horizontalHeader().setMaximumSectionSize(1200)
        self.director_voices.setMinimumHeight(120);self.director_voices.setMaximumHeight(260)
        self.director_voices.setSizeAdjustPolicy(QAbstractItemView.AdjustIgnored)
        self.director_voices.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        self.director_voices.horizontalHeader().setStretchLastSection(False)
        self.director_voices.verticalHeader().setDefaultSectionSize(38)
        self.director_voices.verticalHeader().setMinimumSectionSize(34)
        self.director_voices.setAlternatingRowColors(True)
        layout.addWidget(self.director_voices)
        manual=QHBoxLayout()
        manual.addWidget(QLabel('Gán thủ công cho lời thoại đã chọn:'))
        self.director_manual_speaker=QComboBox()
        self.director_manual_speaker.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.director_manual_speaker.setMinimumContentsLength(12)
        manual.addWidget(self.director_manual_speaker,1)
        assign=QPushButton('Gán người nói cho dòng chọn')
        assign.clicked.connect(self._director_assign_selected)
        
        assign_all=QPushButton('Gán cho tất cả câu chưa xác định')
        assign_all.clicked.connect(self._director_assign_unknown)
        
        layout.addLayout(manual)
        layout.addWidget(_CompactCommandBar(assign,assign_all))
        export_policy=QHBoxLayout()
        export_policy.addWidget(QLabel('Lời thoại chưa xác định khi xuất:'))
        self.director_unresolved=QComboBox()
        self.director_unresolved.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.director_unresolved.setMinimumContentsLength(16)
        self.director_unresolved.addItem('Nghe thử: đọc bằng giọng người kể chuyện', 'narrator')
        self.director_unresolved.addItem('Nghe thử: bỏ qua câu chưa xác định (mất nội dung)', 'skip')
        self.director_unresolved.addItem('Xuất chính thức: xác nhận toàn bộ vai', 'error')
        self.director_unresolved.setCurrentIndex(self.director_unresolved.findData('error'))
        export_policy.addWidget(self.director_unresolved,1)
        layout.addLayout(export_policy)
        bottom=QHBoxLayout()
        self.director_folder=QLineEdit(str(folder_for(self.preferences,'exports')))
        bottom.addWidget(QLabel('Xuất:'));bottom.addWidget(self.director_folder,1)
        pick=QPushButton('Duyệt…');pick.clicked.connect(lambda:self._choose_folder(self.director_folder));bottom.addWidget(pick)
        layout.addLayout(bottom)
        self.director_mp3=QCheckBox('Xuất MP3 (FFmpeg)');layout.addWidget(self.director_mp3)
        self.director_check_audio=QCheckBox('Đối chiếu lời đọc tiếng Việt bằng Whisper')
        self.director_check_audio.setToolTip('Tùy chọn offline. Dùng Medium, Turbo hoặc Small sau khi tạo giọng. Không tự sửa lời.')
        layout.addWidget(self.director_check_audio)
        render=QPushButton('Tạo audiobook WAV + SRT');render.clicked.connect(self._director_render)
        layout.addWidget(_CompactCommandBar(render))
        self.director_status=QLabel('Sẵn sàng. Phân tích và phân vai không cần Internet.');self.director_status.setWordWrap(True);layout.addWidget(self.director_status)
        self._director_panel=w
        self.director_text.textChanged.connect(self._director_source_changed)
        self.director_chapter.textChanged.connect(self._director_source_changed)
        self.director_project.textChanged.connect(self._director_source_changed)
        self.director_semantic_endpoint.textChanged.connect(lambda *_: self._director_gate.invalidate())
        layout.addStretch(1)
        # Ignore natural horizontal size hints from long labels and table editors.
        # Keep vertical hints so all controls remain reachable by scrolling.
        w.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        return self._scroll_workspace(w)





    def _director_smart(self):
        """One entry point; offline mode never starts the LLM."""
        if self.director_ai_mode.currentData() == 'offline':
            self._director_analyze()
        else:
            self._director_understand()

    def _speaker_editor(self, kind):
        """Reusable voice assignment panel for conversation and caption narration."""
        group = QGroupBox('Phân vai và chọn giọng từ thư viện')
        lay = QVBoxLayout(group)
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels(['Nhân vật', 'Giọng đọc'])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setAlternatingRowColors(True)
        table.setMinimumHeight(205)
        table.setMaximumHeight(250)
        table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        table.verticalHeader().setDefaultSectionSize(44)
        table.setShowGrid(False)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        setattr(self, kind+'_speaker_table', table)
        lay.addWidget(table, 1)
        row = QHBoxLayout()
        refresh = QPushButton('↻ Phân tích nhân vật')
        refresh.clicked.connect(lambda:self._refresh_speaker_table(kind))
        row.addWidget(refresh)
        play = QPushButton('▶ Nghe mẫu giọng đã chọn')
        play.clicked.connect(lambda:self._preview_assigned_voice(kind))
        row.addWidget(play)
        lay.addLayout(row)
        return group

    def _speaker_text(self, kind):
        return self.conversation_text.toPlainText() if kind=='conversation' else self.srt_text.toPlainText()

    def _refresh_speaker_table(self, kind):
        table = getattr(self, kind+'_speaker_table', None)
        if table is None:return
        text = self._speaker_text(kind)
        # A plain subtitle transcript without speaker labels is read with one voice.
        if kind=='subtitle' and not self.subtitle_speakers.isChecked():
            speakers = ['Người dẫn']
        else:
            try:
                speakers = list(dict.fromkeys(s for s,_ in parse_conversation(text)))
            except ValueError as exc:
                self.statusBar().showMessage('Kiểm tra định dạng nhân vật: '+str(exc),6000)
                return
        existing = self._speaker_map(kind)
        table.setRowCount(0)
        voices = [v['name'] for v in list_voices()]
        for speaker in speakers:
            row = table.rowCount()
            table.insertRow(row)
            item = QTableWidgetItem(speaker)
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            table.setItem(row,0,item)
            combo = QComboBox()
            combo.setMinimumHeight(32)
            combo.setToolTip('Chọn hồ sơ giọng trong thư viện hoặc giọng mặc định')
            combo.addItem('Giọng mặc định VieNeu', '__default__')
            for voice in voices: combo.addItem(voice,voice)
            previous = existing.get(speaker, '')
            idx = combo.findData(previous)
            if idx>=0:combo.setCurrentIndex(idx)
            table.setCellWidget(row,1,combo)
        self.statusBar().showMessage(f'Đã nhận diện {len(speakers)} vai; chọn giọng trong bảng.')

    def _speaker_map(self,kind):
        table = getattr(self,kind+'_speaker_table',None)
        if table is None:return {}
        result = {}
        for i in range(table.rowCount()):
            item = table.item(i,0)
            combo = table.cellWidget(i,1)
            if item and combo:result[item.text()] = combo.currentData() or ''
        return result

    def _preview_assigned_voice(self,kind):
        table=getattr(self,kind+'_speaker_table')
        row=table.currentRow()
        if row<0 and table.rowCount():row=0
        if row<0:
            QMessageBox.information(self,'Nghe mẫu','Hãy phân tích nhân vật trước.');return
        voice=table.cellWidget(row,1).currentData()
        if not voice or voice == '__default__':
            QMessageBox.information(self,'Nghe mẫu','Giọng mặc định không có file mẫu trong thư viện.');return
        from .db import get_voice
        record=get_voice(voice)
        if record:self.preview_audio(record['reference_path'])

    def _studio_options(self,kind,layout):
        options=QHBoxLayout()
        folder=QLineEdit(str(folder_for(self.preferences,'exports')))
        setattr(self,kind+'_folder',folder)
        options.addWidget(QLabel('Thư mục xuất:'))
        options.addWidget(folder,1)
        browse=QPushButton('Duyệt…')
        browse.clicked.connect(lambda checked=False,e=folder:self._choose_folder(e))
        options.addWidget(browse)
        layout.addLayout(options)
        actions=QHBoxLayout()
        mp3=QCheckBox('Xuất thêm MP3 (cần FFmpeg)')
        setattr(self,kind+'_mp3',mp3)
        actions.addWidget(mp3)
        srt=QCheckBox('Tạo SRT theo thời lượng audio')
        srt.setChecked(True)
        setattr(self,kind+'_srt',srt)
        actions.addWidget(srt)
        actions.addStretch(1)
        layout.addLayout(actions)
        progress=QLabel('Sẵn sàng · có thể nghe mẫu trước khi tạo')
        setattr(self,kind+'_hint',progress)
        layout.addWidget(progress)

    def _render_studio(self,kind):
        text=self._speaker_text(kind)
        mapping=self._speaker_map(kind)
        try:
            if kind=='subtitle' and not self.subtitle_speakers.isChecked():
                turns=subtitle_turns(text,mapping.get('Người dẫn','') or '__default__')
            else:
                turns=extract_turns(text,mapping,default_voice='__default__')
        except ValueError as exc:
            QMessageBox.warning(self,'Kiểm tra nội dung',str(exc));return
        folder=getattr(self,kind+'_folder').text().strip()
        if not folder:
            QMessageBox.warning(self,'Thư mục xuất','Chọn thư mục xuất trước.');return
        mp3=getattr(self,kind+'_mp3').isChecked()
        if mp3:
            from .audio_tools import ffmpeg_available
            if not ffmpeg_available():
                QMessageBox.warning(self,'FFmpeg','Chưa tìm thấy FFmpeg. Bỏ chọn MP3 để tạo WAV hoặc cài FFmpeg.');return
        def on_progress(done,total,path):
            self.progress_signal.emit(done,total,path)
        self.enqueue(render_session,turns,folder,name=('Hoi_thoai' if kind=='conversation' else 'Phu_de'),
                     export_mp3=mp3,create_srt=getattr(self,kind+'_srt').isChecked(),
                     chunk_size=self.preferences.get('chunk_size',800),
                     progress=on_progress,cancel=self.cancel_event,
                     success=lambda result:self._studio_render_done(kind,result))

    def _studio_render_done(self,kind,result):
        from .workflow_outcome import receipt
        count=len(result['segments'])
        review_ids=set(result.get('review_rows',())) | {i for pair in result.get('repeated_pcm',()) for i in pair}
        flagged=bool(review_ids)
        getattr(self,kind+'_hint').setText(('Cần duyệt: ' if flagged else 'Hoàn thành: ')+result['folder'])
        self.player_panel.load(result['mp3'] or result['wav'])
        self.player_toggle.setChecked(True)
        QMessageBox.information(self,'Đã xuất',
            'Thư mục: '+result['folder']+'\nWAV: '+result['wav']+
            ('\nMP3: '+result['mp3'] if result['mp3'] else '')+
            ('\nSRT: '+result['srt'] if result['srt'] else ''))
        return receipt('session','needs_review' if flagged else 'completed','reported',total=count,done=count,review=len(review_ids),reasons=['review_findings'] if flagged else [])

    def _subtitle_removal_tab(self):
        """Compact video workspace with live seek, persistent editable mask and tools."""
        from .subtitle_region_widget import SubtitleRegionWidget
        w=QWidget(); w.setObjectName('removalPage'); root=QVBoxLayout(w); root.setContentsMargins(8,6,8,6);root.setSpacing(5)
        w.setStyleSheet("""
            QWidget#removalPage QPushButton { padding: 4px 8px; min-height: 22px; }
            QWidget#removalPage QLineEdit, QWidget#removalPage QComboBox,
            QWidget#removalPage QSpinBox, QWidget#removalPage QDoubleSpinBox { padding: 3px 5px; min-height: 22px; }
            QWidget#removalPage QGroupBox { margin-top: 8px; padding: 5px; }
            QWidget#removalPage QListWidget { padding: 2px; }
        """)
        self._remove_frame_signals=_FrameSignals()
        self._remove_frame_signals.ready.connect(self._subtitle_frame_ready)
        self._remove_frame_pool=QThreadPool(w);self._remove_frame_pool.setMaxThreadCount(1)
        self._remove_frame_request=0
        self._remove_frame_cache={}
        self._remove_seek_timer=QTimer(w);self._remove_seek_timer.setSingleShot(True)
        self._remove_seek_timer.setInterval(110)
        self._remove_seek_timer.timeout.connect(self._subtitle_request_frame)
        self.remove_src=QLineEdit();self.remove_src.setPlaceholderText('Chọn video nguồn…')
        self.remove_dst=QLineEdit();self.remove_dst.setPlaceholderText('Đường dẫn video xuất…')
        for title,edit,save in [('Nguồn',self.remove_src,False),('Đầu ra',self.remove_dst,True)]:
            line=QHBoxLayout();line.addWidget(QLabel(title));line.addWidget(edit,1)
            btn=QPushButton('Chọn…');btn.clicked.connect(lambda _=False,save=save:self._subtitle_remove_choose(save))
            line.addWidget(btn);root.addLayout(line)
        self.remove_src.editingFinished.connect(self._subtitle_source_changed)
        main=QSplitter(Qt.Horizontal)
        main.setHandleWidth(7)
        preview_panel=_RemovalPreviewPanel();pv=QVBoxLayout(preview_panel);pv.setContentsMargins(0,0,0,0);pv.setSpacing(6)
        self.remove_preview=SubtitleRegionWidget()
        self.remove_preview.setMinimumSize(1, 1)
        self.remove_preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        preview_panel.preview_widget=self.remove_preview
        pv.addWidget(self.remove_preview, 0)
        timeline=QHBoxLayout();timeline.setSpacing(6)
        self.remove_seek=QSlider(Qt.Horizontal);self.remove_seek.setRange(0,1000)
        self.remove_seek.setToolTip('Kéo tới đâu, khung hình tự cập nhật tới đó; không cần nhấn Xem khung hình')
        self.remove_seek.valueChanged.connect(self._subtitle_timeline_changed)
        timeline.addWidget(self.remove_seek,1)
        self.remove_time_label=QLabel('00:00 / 00:00');timeline.addWidget(self.remove_time_label)
        pv.addLayout(timeline)
        self.remove_second=QSpinBox();self.remove_second.setRange(0,100000);self.remove_second.setSuffix(' giây');self.remove_second.setMaximumWidth(115)
        self.remove_second.valueChanged.connect(self._subtitle_second_changed)
        # OCR timeline scanning removed; manual seek remains available.
        timeline.addWidget(self.remove_second)
        self.remove_hits=[]
        inspector=QWidget();ins=QVBoxLayout(inspector);ins.setContentsMargins(8,0,0,0);ins.setSpacing(5)
        header=QLabel('CÔNG CỤ XÓA PHỤ ĐỀ');header.setStyleSheet('font-weight:700;')
        ins.addWidget(header)
        self.remove_mode=QComboBox();self.remove_mode.addItems(['Tự động · Theo luồng phụ đề','Phụ đề mềm · Không mã hóa lại','Vùng cố định · FFmpeg','Nhiều vùng · Theo thời gian'])
        self.remove_mode.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); self.remove_mode.setMinimumContentsLength(12)
        self.remove_mode.setToolTip('Tự động: nếu có luồng phụ đề mềm thì sao chép video và bỏ luồng; nếu không có, xử lý vùng vàng bằng FFmpeg. Không tự phát hiện chữ cứng.')
        mode_row=QHBoxLayout(); mode_row.addWidget(QLabel('Chế độ')); mode_row.addWidget(self.remove_mode,1); ins.addLayout(mode_row); self.remove_mode.setAccessibleName('Phương pháp')
        self.remove_encoding=QComboBox()
        for label,key in [('Tự động theo nguồn','auto'),('Chất lượng cao','quality'),('Cân bằng','balanced'),('Tiết kiệm dung lượng','compact'),('H.264 tương thích','compat')]: self.remove_encoding.addItem(label,key)
        self.remove_encoding.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); self.remove_encoding.setMinimumContentsLength(12)
        self.remove_encoding.setToolTip('Tự động thử 3 đoạn ngắn để chọn CRF; không bảo đảm dung lượng cố định. Phụ đề mềm luôn sao chép luồng.')
        encoding_row=QHBoxLayout(); encoding_row.addWidget(QLabel('Mã hóa')); encoding_row.addWidget(self.remove_encoding,1); ins.addLayout(encoding_row); self.remove_encoding.setAccessibleName('Mã hóa đầu ra')
        analyze_btn=QPushButton('Phân tích nguồn · FFprobe')
        analyze_btn.setToolTip('Kiểm tra luồng phụ đề mềm, âm thanh và kích thước; không sử dụng OCR')
        analyze_btn.clicked.connect(self._subtitle_remove_analyze)
        ins.addWidget(analyze_btn)
        group=QGroupBox('Vùng xử lý · Pixel gốc');coords=QGridLayout(group); coords.setContentsMargins(6,6,6,6); coords.setSpacing(4)
        self.remove_coords=[]
        for i,label in enumerate(('X','Y','Rộng','Cao')):
            spin=QSpinBox();spin.setRange(0 if i<2 else 2,8192)
            spin.setValue((0,800,1280,110)[i]);spin.setToolTip('Tọa độ theo video gốc, tự đồng bộ với khung vàng')
            coords.addWidget(QLabel(label),i//2,i%2*2)
            coords.addWidget(spin,i//2,i%2*2+1);self.remove_coords.append(spin)
        ins.addWidget(group)
        reuse_ocr=QPushButton('Dùng vùng OCR đã lưu')
        reuse_ocr.setToolTip('Chỉ áp dụng cho cùng file nguồn. Kiểm tra khung vàng trước khi xóa chữ.')
        reuse_ocr.clicked.connect(self._subtitle_use_saved_ocr_region)
        ins.addWidget(reuse_ocr)
        self._remove_regions=[]
        self.remove_region_panel=QWidget(); region_layout=QVBoxLayout(self.remove_region_panel)
        region_layout.setContentsMargins(0,0,0,0);region_layout.setSpacing(4)
        interval=QHBoxLayout()
        self.remove_begin=QDoubleSpinBox(); self.remove_end=QDoubleSpinBox()
        for title,spin in [('Từ (s)',self.remove_begin),('Đến (s)',self.remove_end)]:
            spin.setDecimals(3);spin.setRange(0,100000);interval.addWidget(QLabel(title));interval.addWidget(spin,1)
        self.remove_end.setValue(1)
        region_layout.addLayout(interval)
        marks=[]
        for title,callback in [('Đặt từ',lambda: self.remove_begin.setValue(self.remove_second.value())),('Đặt đến',lambda: self.remove_end.setValue(self.remove_second.value())),('Toàn video',self._subtitle_region_whole)]:
            btn=QPushButton(title);btn.clicked.connect(callback);marks.append(btn)
        region_layout.addWidget(_CompactCommandBar(*marks))
        self.remove_region_list=QListWidget();self.remove_region_list.setMinimumHeight(42);self.remove_region_list.setMaximumHeight(72)
        self.remove_region_list.currentRowChanged.connect(self._subtitle_region_select)
        region_layout.addWidget(self.remove_region_list)
        actions=[]
        for title,callback in [('＋ Thêm',lambda: self._subtitle_region_save(False)),('Cập nhật',lambda: self._subtitle_region_save(True)),('Xóa',self._subtitle_region_delete)]:
            btn=QPushButton(title);btn.clicked.connect(callback);actions.append(btn)
        region_layout.addWidget(_CompactCommandBar(*actions))
        interpolate_btn=QPushButton('Nội suy vùng tới mốc kế')
        interpolate_btn.setToolTip('Chọn vùng đầu, đặt vùng kế tiếp trong danh sách. Nội suy theo bước thời gian; không tự theo dõi chữ.')
        interpolate_btn.clicked.connect(self._subtitle_region_interpolate)
        region_layout.addWidget(interpolate_btn)
        track_btn=QPushButton('Tự tìm vùng chữ theo thời gian')
        track_btn.setToolTip('OCR lấy mẫu trong vùng vàng; tiếp tục checkpoint nếu dừng; kiểm tra lịch trước khi xuất.')
        track_btn.clicked.connect(self._subtitle_track_regions)
        region_layout.addWidget(track_btn)
        region_toggle = QToolButton()
        region_toggle.setText('Lịch vùng xử lý')
        region_toggle.setCheckable(True)
        region_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        region_toggle.setArrowType(Qt.RightArrow)
        def show_regions(opened):
            self.remove_region_panel.setVisible(opened and self.remove_mode.currentIndex() == 3)
            region_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)
            QTimer.singleShot(0, preview_panel.adjust_preview)
        region_toggle.toggled.connect(show_regions)
        def region_mode(index):
            region_toggle.setVisible(index == 3)
            region_toggle.setChecked(index == 3 and preview_panel.height() >= 460)
            show_regions(region_toggle.isChecked())
        region_toggle.hide()
        pv.addWidget(region_toggle)
        pv.addWidget(self.remove_region_panel)
        pv.addStretch(1)
        self.remove_mode.currentIndexChanged.connect(region_mode)
        self.remove_mode.currentIndexChanged.connect(lambda i:self._subtitle_region_overlay())
        self.remove_region_panel.hide()
        compare_btn=QPushButton('Xem thử trước / sau · FFmpeg')
        compare_btn.clicked.connect(self._subtitle_balanced_preview)
        ins.addWidget(compare_btn)
        manual=QLabel('Kéo trong khung vàng để di chuyển; kéo 8 điểm để đổi kích thước. Phím mũi tên: 1 px, Shift: 10 px.')
        manual.setWordWrap(True);manual.setProperty('studioMuted', True)
        manual.setToolTip(manual.text())
        manual.hide()  # Guidance remains available as a tooltip on the preview.
        ins.addWidget(manual)
        self.remove_status=_RemovalStatusLabel('Chọn video để bắt đầu. Timeline tự xem trước khi kéo.')
        self.remove_status.setWordWrap(False);ins.addWidget(self.remove_status)
        start=QPushButton('Xuất video đã xử lý');start.setMinimumHeight(30)
        start.clicked.connect(self._subtitle_remove_start);ins.addWidget(start)
        # Compact inspector: no nested scroll bar; controls fit in the right pane.
        inspector.setMinimumWidth(300)
        main.addWidget(preview_panel);main.addWidget(inspector)
        main.setStretchFactor(0,7);main.setStretchFactor(1,3)
        main.setChildrenCollapsible(False)
        main.setSizes([950,360])
        # The workspace expands, but the canvas fits its media aspect ratio.
        # Spare height belongs below the transport, never inside the canvas.
        # Keep inspector controls at their natural height, with spare space below.
        main.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        preview_panel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        inspector.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        ins.addStretch(1)
        ins.setAlignment(Qt.AlignTop)
        for control in inspector.findChildren(QWidget):
            if isinstance(control,(QLabel,QComboBox,QPushButton,QGroupBox,QSpinBox,QDoubleSpinBox)):
                control.setSizePolicy(control.sizePolicy().horizontalPolicy(),QSizePolicy.Fixed)
        main.setObjectName("subtitleRemovalWorkspace")
        preview_panel.setObjectName("subtitlePreviewColumn")
        root.addWidget(main, 1)
        # Refit when the tab is shown and after the initial layout settles.
        QTimer.singleShot(0, preview_panel.adjust_preview)
        self.remove_preview.regionSelected.connect(self._subtitle_remove_set_region)
        for spin in self.remove_coords:
            spin.valueChanged.connect(self._subtitle_coords_changed)
        def sync_removal_controls(index):
            soft=index==1
            self.remove_encoding.setEnabled(not soft)
            group.setVisible(not soft)
            reuse_ocr.setVisible(not soft)
            self.remove_preview.setRegionEditingEnabled(not soft)
            if not soft:
                self._subtitle_coords_changed()
            compare_btn.setText('Xem ảnh nguồn · Phụ đề mềm' if soft else 'Xem thử trước / sau · FFmpeg')
            QTimer.singleShot(0,preview_panel.adjust_preview)
        self.remove_mode.currentIndexChanged.connect(sync_removal_controls)
        sync_removal_controls(self.remove_mode.currentIndex())
        self._remove_source_size=None
        self._remove_duration=0.0
        self._remove_region_source=None
        self._remove_source_stamp=None
        self._remove_frame_stamp=None
        self._remove_tool_request=0
        return w

    def _subtitle_region_whole(self):
        self.remove_begin.setValue(0);self.remove_end.setValue(self._remove_duration)

    def _subtitle_region_interpolate(self):
        from .timed_regions import interpolate_regions, region_filter
        index=self.remove_region_list.currentRow()
        rows=list(self._remove_regions)
        if not 0<=index<len(rows)-1:
            QMessageBox.information(self,'Nội suy vùng','Chọn vùng có mốc kế tiếp trong danh sách.');return
        step,ok=QInputDialog.getDouble(self,'Nội suy vùng','Bước thời gian (giây); xử lý liên tục tới mốc kế',0.5,0.1,60,2)
        if not ok:return
        try:
            if not self._remove_source_size:raise ValueError('Chọn video nguồn trước')
            replacement=interpolate_regions(rows[index],rows[index+1],step=step)
            proposed=rows[:index]+replacement+rows[index+1:]
            region_filter(proposed,*self._remove_source_size,self._remove_duration)
        except ValueError as exc:
            QMessageBox.warning(self,'Nội suy vùng',str(exc));return
        self._remove_regions=proposed
        self._subtitle_region_refresh(index)

    def _subtitle_track_regions(self):
        from .roi_tracking import track_regions
        src=self.remove_src.text().strip()
        if not Path(src).is_file() or not self._remove_source_size:return
        start,end=self.remove_begin.value(),self.remove_end.value()
        if end<=start:
            QMessageBox.warning(self,'Theo dõi vùng','Chọn khoảng thời gian hợp lệ.');return
        roi=tuple(v.value() for v in self.remove_coords)
        language,ok=QInputDialog.getItem(self,'Theo dõi vùng','Ngôn ngữ OCR:', ['chi_sim','chi_tra','vie','eng','chi_sim+eng'],0,False)
        if not ok:return
        step,ok=QInputDialog.getDouble(self,'Theo dõi vùng','Bước lấy mẫu (giây)',0.5,0.25,2,2)
        if not ok:return
        from .media_integrity import source_signature, source_unchanged
        try:
            signature = source_signature(src)
        except OSError as exc:
            self.remove_status.setText(str(exc))
            return
        before = list(self._remove_regions)

        def unchanged():
            return (self.remove_src.text().strip() == src and source_unchanged(src, signature)
                    and self._remove_regions == before
                    and tuple(v.value() for v in self.remove_coords) == roi
                    and (self.remove_begin.value(), self.remove_end.value()) == (start, end))

        def done(result):
            if not unchanged():
                self.remove_status.setText('Nguồn hoặc vùng đã thay đổi. Hãy chạy lại tìm vùng chữ.')
                return
            rows=result['rows']
            if not rows:
                self.remove_status.setText('Không tìm thấy vùng đủ tin cậy.');return
            answer=QMessageBox.question(self,'Lịch vùng đề xuất',f"Tìm thấy {len(rows)} vùng từ {result['sampled']} ảnh. Thay lịch hiện tại? Hãy kiểm tra preview trước khi xuất.")
            if answer == QMessageBox.Yes and unchanged():
                self._remove_regions = rows
                self._subtitle_region_refresh()
                self.remove_status.setText(f'Đã áp dụng {len(rows)} vùng. Xem thử trước khi xuất.')
        self.remove_status.setText('Đang chờ tìm vùng chữ theo thời gian…')
        self.enqueue(track_regions, src, start=start, end=end, search_roi=roi, language=language,
                     step=step, checkpoint_dir=PROJECT_DIR / 'roi_tracking', expected_source=signature, success=done,
                     on_error=lambda error: self.remove_status.setText(f'Tìm vùng chữ gián đoạn · {error}'))

    def _subtitle_region_rows(self):
        from .timed_regions import region_filter
        rows=list(self._remove_regions)
        if not self._remove_source_size: raise ValueError('Chọn video nguồn trước')
        region_filter(rows,*self._remove_source_size,self._remove_duration)
        return rows

    def _subtitle_region_save(self, update):
        from .timed_regions import region_filter
        index=self.remove_region_list.currentRow()
        if update and index<0: return
        row=(*[v.value() for v in self.remove_coords],self.remove_begin.value(),self.remove_end.value())
        rows=list(self._remove_regions)
        if update: rows[index]=row
        else: rows.append(row);index=len(rows)-1
        try:
            if not self._remove_source_size: raise ValueError('Chọn video nguồn trước')
            region_filter(rows,*self._remove_source_size,self._remove_duration)
        except ValueError as exc:
            QMessageBox.warning(self,'Vùng xử lý',str(exc));return
        self._remove_regions=rows
        self._subtitle_region_refresh(index)

    def _subtitle_region_refresh(self,index=-1):
        self.remove_region_list.blockSignals(True);self.remove_region_list.clear()
        for i,(x,y,w,h,a,b) in enumerate(self._remove_regions,1):
            self.remove_region_list.addItem(f'{i:02d} · {a:.3f}–{b:.3f}s · {w}×{h} @ {x},{y}')
        self.remove_region_list.setCurrentRow(index);self.remove_region_list.blockSignals(False)
        self._subtitle_region_overlay()

    def _subtitle_region_select(self,index):
        if 0<=index<len(self._remove_regions):
            x,y,w,h,a,b=self._remove_regions[index]
            self.remove_begin.setValue(a);self.remove_end.setValue(b)
            self._subtitle_remove_set_region(x,y,w,h)
            self.remove_second.setValue(int(a))
        self._subtitle_region_overlay()

    def _subtitle_region_delete(self):
        index=self.remove_region_list.currentRow()
        if 0<=index<len(self._remove_regions):
            del self._remove_regions[index];self._subtitle_region_refresh()

    def _subtitle_use_saved_ocr_region(self):
        from .ocr_region_memory import lookup
        from .video_ocr import roi_pixels
        src=self.remove_src.text().strip()
        if not self._remove_source_size or src!=self._remove_region_source:
            self.remove_status.setText('Chọn và tải video nguồn trước.'); return
        region=lookup(QSettings('VNVoice','OCRRegions'),src)
        if region is None:
            self.remove_status.setText('Chưa có vùng OCR đã lưu cho video này.'); return
        for spin,value in zip(self.remove_coords,roi_pixels(*self._remove_source_size,region)):
            spin.blockSignals(True);spin.setValue(value);spin.blockSignals(False)
        self._subtitle_coords_changed()
        self.remove_status.setText('Đã lấy vùng OCR. Kiểm tra khung vàng và chọn chế độ xóa phù hợp.')

    def _subtitle_region_overlay(self):
        if not hasattr(self,'remove_region_list'): return
        second=self.remove_second.value()
        selected=self.remove_region_list.currentRow()
        rows=[(i+1,row[:4]) for i,row in enumerate(self._remove_regions)
              if self.remove_mode.currentIndex()==3 and i!=selected and row[4]<=second<row[5]]
        self.remove_preview.setOtherRegions(rows)

    def _subtitle_format_time(self, seconds):
        seconds=max(0,int(seconds))
        return f'{seconds//3600:02d}:{seconds//60%60:02d}:{seconds%60:02d}'

    def _subtitle_coords_changed(self, _value=None):
        if getattr(self, '_remove_source_size', None):
            width, height = self._remove_source_size
            x, y, w, h = (spin.value() for spin in self.remove_coords)
            x = max(1,min(x, width - 3)); y = max(1,min(y, height - 3))
            w = min(w, width - x - 1); h = min(h, height - y - 1)
            values = (x, y, max(2, w), max(2, h))
            for spin, value in zip(self.remove_coords, values):
                if spin.value() != value:
                    spin.blockSignals(True); spin.setValue(value); spin.blockSignals(False)
        self.remove_preview.setRegion(*(v.value() for v in self.remove_coords))

    def _subtitle_timeline_changed(self, value):
        self.remove_second.blockSignals(True)
        self.remove_second.setValue(value)
        self.remove_second.blockSignals(False)
        self._subtitle_seek_refresh()

    def _subtitle_second_changed(self, value):
        self.remove_seek.blockSignals(True)
        self.remove_seek.setValue(value)
        self.remove_seek.blockSignals(False)
        self._subtitle_seek_refresh()

    def _subtitle_seek_refresh(self):
        current=self.remove_seek.value();total=getattr(self,'_remove_duration',0)
        self.remove_time_label.setText(f'{self._subtitle_format_time(current)} / {self._subtitle_format_time(total)}')
        self._subtitle_region_overlay()
        self._remove_frame_request+=1  # invalidate any older background result immediately
        self._remove_seek_timer.start()

    def _subtitle_source_changed(self):
        from .media_integrity import source_signature
        src=self.remove_src.text().strip()
        try: stamp=source_signature(src) if Path(src).is_file() else None
        except OSError: stamp=None
        if src != self._remove_region_source or stamp != self._remove_source_stamp:
            self._remove_region_source=src
            self._remove_source_stamp=stamp
            self._remove_regions.clear();self.remove_region_list.clear();self._remove_duration=0.0
            self.remove_preview.setFrame(QPixmap())
            self._subtitle_region_overlay()
        self.remove_hits=[];self._remove_frame_cache.clear()
        self._remove_frame_request+=1
        self._remove_tool_request+=1
        self._remove_source_size=None
        self._remove_seek_timer.stop()
        self.remove_seek.setMaximum(1);self.remove_second.setMaximum(1)
        self.remove_seek.setValue(0);self.remove_second.setValue(0)
        if not Path(src).is_file():
            self.remove_status.setText('Chọn video nguồn hợp lệ để bắt đầu.')
            return
        try:
            from .subtitle_removal import probe_source
            info=probe_source(src)
            duration=float(info.get('format',{}).get('duration') or 0)
            import math
            if not math.isfinite(duration) or duration < 0: duration=0
            self._remove_duration=duration
            self.remove_begin.setMaximum(duration);self.remove_end.setMaximum(duration)
            if not self._remove_regions: self._subtitle_region_whole()
            max_second=max(0,math.ceil(duration)-1)
            self.remove_second.setMaximum(max_second)
            self.remove_seek.setMaximum(max_second)
            video=next((stream for stream in info.get('streams',[]) if stream.get('codec_type')=='video'),None)
            if video:
                width=int(video.get('width') or 0);height=int(video.get('height') or 0)
                if width>=4 and height>=4:
                    self._remove_source_size=(width,height)
                    for spin, maximum in zip(self.remove_coords,(width-2,height-2,width,height)):
                        spin.setMaximum(maximum)
                    self._subtitle_coords_changed()
        except Exception as exc:self.remove_status.setText('Không đọc được thời lượng: '+str(exc))
        self._subtitle_seek_refresh()

    def _subtitle_request_frame(self):
        src=self.remove_src.text().strip()
        if not Path(src).is_file():return
        from .media_integrity import source_signature
        try: stamp=source_signature(src)
        except OSError:
            self.remove_status.setText('Nguồn không còn hợp lệ.');return
        if stamp != self._remove_source_stamp:
            self._remove_frame_cache.clear()
            self.remove_preview.setFrame(QPixmap())
            self.remove_status.setText('Video nguồn đã đổi. Chọn lại nguồn để kiểm tra vùng.')
            return
        second=float(self.remove_seek.value());request_id=self._remove_frame_request
        self._remove_frame_stamp=stamp
        key=(src,second,stamp)
        if key in self._remove_frame_cache:
            self._subtitle_frame_ready(request_id,src,second,self._remove_frame_cache[key],'')
            return
        self.remove_status.setText('Đang tải khung hình '+self._subtitle_format_time(second)+'…')
        self._remove_frame_pool.clear()  # discard queued stale seeks, keep at most one running
        self._remove_frame_pool.start(_FrameRequest(self._remove_frame_signals,request_id,src,second))

    def _subtitle_frame_ready(self, request_id, src, second, payload, error):
        if request_id!=self._remove_frame_request or src!=self.remove_src.text().strip():return
        from .media_integrity import source_unchanged
        if not source_unchanged(src,self._remove_frame_stamp):
            self._remove_frame_cache.clear()
            self.remove_preview.setFrame(QPixmap())
            self.remove_status.setText('Video nguồn đã đổi. Chọn lại nguồn để kiểm tra vùng.')
            return
        if error:
            self.remove_status.setText('Không tải được khung hình: '+error);return
        image=QPixmap()
        if not image.loadFromData(payload):
            self.remove_status.setText('Không đọc được ảnh khung hình.');return
        if len(payload)<=24*1024*1024:
            self._remove_frame_cache[(src,second,self._remove_frame_stamp)]=payload
            while len(self._remove_frame_cache)>12 or sum(map(len,self._remove_frame_cache.values()))>24*1024*1024:
                self._remove_frame_cache.pop(next(iter(self._remove_frame_cache)))
        self.remove_preview.setFrame(image)
        self._subtitle_region_overlay()
        # Refit the canvas to the current frame aspect and viewport budget.
        self.remove_preview.updateGeometry()
        if hasattr(self.remove_preview.parentWidget(), "adjust_preview"):
            self.remove_preview.parentWidget().adjust_preview()
        self.remove_preview.setRegion(*(spin.value() for spin in self.remove_coords))
        self.remove_status.setText('Khung hình '+self._subtitle_format_time(second)+' · Kéo khung vàng để chỉnh vùng.')

    def _subtitle_ocr_ready(self):
        """Check optional OCR dependencies before launching jobs."""
        import importlib.util
        missing = [pkg for mod,pkg in (('cv2','opencv-python'),('pytesseract','pytesseract'),('PIL','Pillow')) if importlib.util.find_spec(mod) is None]
        if missing:
            self.remove_status.setText('OCR chưa sẵn sàng: thiếu ' + ', '.join(missing))
            QMessageBox.warning(self, 'Thiếu thư viện OCR', 'Thiếu: ' + ', '.join(missing) + '\n\nMở PowerShell trong thư mục VNVoice, chạy:\nuv sync --extra ocr\n\nSau đó khởi động lại ứng dụng.')
            return False
        from .tesseract_runtime import configure_pytesseract
        try:
            configure_pytesseract()
        except Exception as exc:
            self.remove_status.setText(str(exc))
            QMessageBox.warning(self,'OCR chưa sẵn sàng',str(exc))
            return False
        return True

    def _subtitle_scan_timeline(self):
        if not self._subtitle_ocr_ready(): return
        from .subtitle_navigation import scan_subtitle_times
        src=self.remove_src.text().strip()
        if not Path(src).is_file():
            QMessageBox.warning(self,'Video nguồn','Hãy chọn video hợp lệ.');return
        self.remove_status.setText('Đang tìm các mốc phụ đề bằng OCR lấy mẫu…')
        self.enqueue(scan_subtitle_times,src,samples=12,success=lambda result:self._subtitle_scan_done(result, src),
            on_error=lambda e:self.remove_status.setText('Lỗi tìm mốc: '+str(e)))

    def _subtitle_scan_done(self,result,source=None):
        if source is not None and self.remove_src.text().strip()!=source:
            return  # A completed scan must not modify a different video.
        self.remove_hits=result['matches']
        self.remove_seek.setMaximum(max(1,int(result['duration'])))
        self.remove_second.setMaximum(max(1,int(result['duration'])))
        self.remove_status.setText(f"Đã quét {result['sampled']} mốc; tìm thấy {len(self.remove_hits)} mốc nghi có chữ. Có thể bỏ sót phụ đề ngắn.")
        if self.remove_hits:self._subtitle_seek_hit(1)

    def _subtitle_seek_hit(self,direction):
        if not self.remove_hits:
            self.remove_status.setText('Chưa có mốc. Nhấn Tìm mốc chữ trước.');return
        now=self.remove_second.value()
        hits=sorted(self.remove_hits,key=lambda h:h['second'])
        options=([h for h in hits if h['second']>now+.1] if direction>0 else [h for h in hits if h['second']<now-.1])
        hit=(options[0] if direction>0 else options[-1]) if options else (hits[0] if direction>0 else hits[-1])
        self.remove_second.setValue(round(hit['second']))
        self._subtitle_remove_set_region(*hit['region'])

    def _subtitle_remove_detect_ocr(self):
        if not self._subtitle_ocr_ready(): return
        from .subtitle_locator import inspect_samples
        src=self.remove_src.text().strip()
        if not Path(src).is_file():
            QMessageBox.warning(self,'Video nguồn','Hãy chọn tệp video hợp lệ trước khi quét OCR.')
            return
        self.remove_status.setText('Đang quét OCR nhiều khung hình…')
        second=self.remove_second.value()
        self.enqueue(inspect_samples,src,second=second,samples=5,
            success=lambda result:self._subtitle_remove_ocr_done(result,src,second),
            on_error=lambda error:self.remove_status.setText('OCR lỗi: '+str(error)))

    def _subtitle_remove_ocr_done(self, result, source=None, second=None):
        if source is not None and self.remove_src.text().strip()!=source:
            return
        if second is not None and self.remove_second.value()!=second:
            self.remove_status.setText('Đã đổi vị trí xem trước; hãy quét lại vùng chữ tại vị trí mới.')
            return
        region=result.get('region')
        if region:
            self._subtitle_remove_set_region(*region)
            self.remove_status.setText(
                f"OCR: {result['frames_with_text']}/{result['samples']} khung hình có chữ; "
                f"độ tin cậy {result['confidence']}%. Kiểm tra vùng trước khi xuất.")
        else:
            self.remove_status.setText(result.get('message','Không tìm thấy chữ.'))

    def _subtitle_remove_set_region(self, x, y, w, h):
        for spin, value in zip(self.remove_coords, (x,y,w,h)):
            spin.blockSignals(True);spin.setValue(int(value));spin.blockSignals(False)
        self._subtitle_coords_changed()
        self.remove_status.setText(f'Đã chọn vùng: X={x}, Y={y}, rộng={w}, cao={h} px')

    def _subtitle_remove_choose(self, save):
        if save:
            path,_=QFileDialog.getSaveFileName(self,'Lưu video sạch',self.remove_dst.text() or 'video_clean.mp4','Video (*.mp4 *.mkv *.mov)')
            if path: self.remove_dst.setText(path)
        else:
            path,_=QFileDialog.getOpenFileName(self,'Chọn video nguồn','','Video (*.mp4 *.mkv *.mov *.avi)')
            if path:
                self.remove_src.setText(path)
                self.remove_dst.setText(str(self._named_export(path, 'Clean', '.mp4', folder=Path(path).parent)))
                self.remove_dst.setProperty('vnvoice_auto_output', self.remove_dst.text())
                self._subtitle_source_changed()

    def _subtitle_remove_preview(self):
        """Compatibility hook for existing callers; live timeline is the default."""
        self._remove_frame_request+=1
        self._remove_seek_timer.stop()
        self._subtitle_request_frame()

    def _subtitle_remove_analyze(self):
        src=self.remove_src.text().strip()
        if not Path(src).is_file():
            QMessageBox.warning(self,'Video nguồn','Hãy chọn video nguồn hợp lệ.');return
        from .subtitle_removal import analyze_subtitle_source
        from .media_integrity import source_signature, source_unchanged
        try: stamp=source_signature(src)
        except OSError as exc:
            self.remove_status.setText(str(exc));return
        self._remove_tool_request+=1
        ticket=self._remove_tool_request
        def current():
            return (ticket==self._remove_tool_request and src==self.remove_src.text().strip()
                    and source_unchanged(src,stamp))
        self.remove_status.setText('Đang phân tích luồng video bằng FFprobe…')
        self.enqueue(analyze_subtitle_source,src,
            success=lambda info:self._subtitle_remove_analyze_ready(info) if current() else None,
            on_error=lambda error:self.remove_status.setText('Không phân tích được: '+str(error)) if current() else None)

    def _subtitle_remove_analyze_ready(self, info):
        self.remove_status.setText(
            f"{info['width']}×{info['height']} · "
            f"{info['subtitle_stream_count']} luồng phụ đề mềm · "
            f"{info['audio_stream_count']} luồng âm thanh. " + info['warning'])
        self.remove_status.setToolTip(info['warning'])

    def _subtitle_comparison_state(self):
        """Immutable selection; a timed schedule is copied, not held by reference."""
        index=self.remove_mode.currentIndex()
        return (self.remove_src.text().strip(), self.remove_second.value(), index,
                tuple(v.value() for v in self.remove_coords) if index!=1 else None,
                tuple(tuple(r) for r in self._subtitle_region_rows()) if index==3 else None)

    def _subtitle_balanced_preview(self):
        """Compare an original frame with the FFmpeg-only repair result."""
        src=self.remove_src.text().strip()
        if not Path(src).is_file():
            QMessageBox.warning(self,'Thiếu video','Hãy chọn video nguồn trước.');return
        from .subtitle_removal import preview_ffmpeg_comparison
        from .media_integrity import source_signature, source_unchanged
        try:
            selection=self._subtitle_comparison_state()
            stamp=source_signature(src)
        except (OSError,ValueError) as exc:
            QMessageBox.warning(self,'Vùng xử lý',str(exc));return
        _,second,index,region,regions=selection
        if stamp!=self._remove_source_stamp:
            self.remove_status.setText('Video nguồn đã đổi. Chọn lại nguồn để kiểm tra vùng.');return
        self._remove_tool_request+=1
        ticket=self._remove_tool_request
        def current():
            if ticket!=self._remove_tool_request or not source_unchanged(src,stamp): return False
            try: return selection==self._subtitle_comparison_state()
            except ValueError: return False
        def done(result):
            if current(): self._subtitle_balanced_preview_ready(result,mode=preview_mode)
            elif ticket==self._remove_tool_request and self.remove_src.text().strip()==src:
                self.remove_status.setText('Nguồn hoặc vùng đã đổi. Hãy xem thử lại.')
        preview_mode={0:'auto',1:'soft'}.get(index,'region')
        self.remove_status.setText('Đang tạo bản xem thử bằng FFmpeg…')
        self.enqueue(preview_ffmpeg_comparison,src,regions=regions,second=second,region=region,mode=preview_mode,expected_source=stamp,
            success=done,
            on_error=lambda error:self.remove_status.setText('Lỗi xem thử: '+str(error)) if current() else None)

    def _subtitle_balanced_preview_ready(self, result, mode=None):
        from PySide6.QtWidgets import QDialog, QSizePolicy
        before,after=result
        dialog=QDialog(self);dialog.setWindowTitle('So sánh trước / sau · FFmpeg')
        dialog.resize(1050,450)
        layout=QHBoxLayout(dialog)
        class _AspectPreview(QLabel):
            def __init__(self, pixmap):
                super().__init__()
                self._original = pixmap
                self.setAlignment(Qt.AlignCenter)
                self.setMinimumSize(160, 90)
                self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
            def resizeEvent(self, event):
                super().resizeEvent(event)
                if not self._original.isNull():
                    self.setPixmap(self._original.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        method='Kết quả xử lý FFmpeg'
        if before == after:
            method=('Bỏ luồng phụ đề mềm không thay đổi pixel video' if mode=='soft' else 'Hình ảnh không thay đổi · kiểm tra phương pháp và vùng chữ')
        for title,payload in [('Trước xử lý',before),('Sau xử lý · '+method,after)]:
            panel=QVBoxLayout();panel.addWidget(QLabel(title))
            pix=QPixmap();pix.loadFromData(payload)
            label=_AspectPreview(pix)
            panel.addWidget(label,1);layout.addLayout(panel,1)
        self.remove_status.setText('Xem thử hoàn tất · Kiểm tra vùng mờ trước khi xuất video.')
        dialog.exec()

    def _subtitle_remove_start(self):
        from .subtitle_removal import remove_subtitles_safe
        src=self.remove_src.text().strip(); dst=self.remove_dst.text().strip()
        if src and not dst:
            dst = str(self._named_export(src, 'Clean', '.mp4'))
        if not src or not dst:
            QMessageBox.warning(self,'Thiếu đường dẫn','Hãy chọn video nguồn và tệp xuất.'); return
        if not Path(src).is_file():
            QMessageBox.warning(self,'Nguồn không hợp lệ','Không tìm thấy tệp video nguồn.');return
        if Path(src).resolve()==Path(dst).resolve():
            QMessageBox.warning(self,'Đường dẫn không hợp lệ','Không thể ghi đè lên video nguồn.');return
        if not Path(dst).parent.is_dir():
            QMessageBox.warning(self,'Thư mục không hợp lệ','Thư mục lưu video chưa tồn tại.');return
        try: dst = str(self._task_export(src, 'Clean', Path(dst).suffix or '.mp4', field=self.remove_dst))
        except (ValueError, OSError, RuntimeError) as exc:
            QMessageBox.warning(self, 'Đầu ra', str(exc)); return
        mode=('auto','soft','region','region')[self.remove_mode.currentIndex()]
        regions=None
        if self.remove_mode.currentIndex()==3:
            try: regions=self._subtitle_region_rows()
            except ValueError as exc:
                QMessageBox.warning(self,'Vùng xử lý',str(exc));return
        region=tuple(x.value() for x in self.remove_coords) if mode!='soft' else None
        from .media_integrity import source_signature
        try:
            signature = source_signature(src)
        except OSError as exc:
            self.remove_status.setText(str(exc))
            return
        if signature != self._remove_source_stamp:
            self.remove_status.setText('Video nguồn đã đổi. Chọn lại nguồn để kiểm tra vùng.');return
        self.remove_status.setText('Đang chờ xử lý…')
        if mode == 'auto':
            from .subtitle_removal import remove_auto_balanced
            self.enqueue(remove_auto_balanced,src,dst,region=region,cancel=self.cancel_event,expected_source=signature,encoding=self.remove_encoding.currentData(),
                progress=lambda done,total,stage:self.progress_signal.emit(done,total,stage),
                success=lambda result:self._subtitle_remove_done(result),
                on_error=lambda error:self.remove_status.setText('Lỗi xử lý: '+str(error)))
            return
        self.enqueue(remove_subtitles_safe,src,dst,mode=mode,region=region,regions=regions,expected_source=signature,encoding=self.remove_encoding.currentData(),
            cancel=self.cancel_event,
            progress=lambda done,total,stage:self.progress_signal.emit(done,total,stage),
            success=lambda result:self._subtitle_remove_done(result),
            on_error=lambda error:self.remove_status.setText('Lỗi: '+str(error)))

    def _subtitle_remove_done(self, result):
        size=Path(result).stat().st_size/1_000_000
        self.remove_status.setText(f'Hoàn thành · {size:.1f} MB: {result}')
        QMessageBox.information(self,'Đã xuất video',f'Video đã xử lý được lưu tại:\n{result}\nDung lượng: {size:.1f} MB')

    def _scroll_workspace(self, page):
        scroller = QScrollArea()
        scroller.setObjectName('pageScroller')
        scroller.setWidgetResizable(True)
        scroller.setFrameShape(QFrame.NoFrame)
        scroller.setContentsMargins(0, 0, 0, 0)
        scroller.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroller.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        page.setMinimumWidth(0)
        scroller.setWidget(page)
        return scroller

    def _workspace_tabs(self, entries):
        tabs = QTabWidget()
        tabs.setDocumentMode(True)
        tabs.setUsesScrollButtons(True)
        tabs.tabBar().setExpanding(False)
        for title, page in entries:
            tabs.addTab(page, title)
        return tabs

    def _unified_dialogue_tab(self):
        """One workflow, two complementary editors; retains all old controls."""
        tabs = QTabWidget()
        tabs.setObjectName('dialogueWorkspace')
        tabs.addTab(self._director_tab(), 'Truyện dài · Phân vai offline')
        tabs.addTab(self._conversation_tab(), 'Hội thoại có sẵn tên nhân vật')
        tabs.setDocumentMode(True)
        return tabs

    def _conversation_tab(self):
        w=QWidget();layout=QVBoxLayout(w)
        layout.addWidget(QLabel('① Nhập lời thoại dạng “Nhân vật: nội dung” → ② Phân tích → ③ Chọn giọng → ④ Nghe mẫu / xuất audio.'))
        self.conversation_text=QPlainTextEdit()
        self.conversation_text.setPlaceholderText('Lan: Xin chào!\nNam: Chào Lan!')
        self.conversation_text.setPlainText('Lan: Xin chào mọi người.\nNam: Chào Lan, hôm nay chúng ta bắt đầu nhé.')
        self._conversation_timer=QTimer(self)
        self._conversation_timer.setSingleShot(True)
        self._conversation_timer.setInterval(500)
        self._conversation_timer.timeout.connect(lambda:self._refresh_speaker_table('conversation'))
        self.conversation_text.textChanged.connect(self._conversation_timer.start)
        self.conversation_text.setMinimumHeight(135)
        self.conversation_text.setMaximumHeight(190)
        layout.addWidget(self.conversation_text)
        layout.addWidget(self._speaker_editor('conversation'))
        self._studio_options('conversation',layout)
        run=QPushButton('▶ Tạo hội thoại + ghép WAV + phụ đề')
        run.clicked.connect(lambda:self._render_studio('conversation'))
        layout.addWidget(run)
        layout.addStretch(1)
        return w

    def do_conversation(self):
        self._render_studio('conversation')

    def _subtitle_tab(self):
        w=QWidget();layout=QVBoxLayout(w)
        layout.addWidget(QLabel('① Nhập transcript → ② Chọn chế độ nhân vật → ③ Gắn giọng → ④ Xuất WAV và SRT.'))
        self.srt_text=QPlainTextEdit()
        self.srt_text.setPlaceholderText('Mỗi dòng một câu phụ đề, hoặc “Nhân vật: lời thoại”.')
        self._subtitle_timer=QTimer(self)
        self._subtitle_timer.setSingleShot(True)
        self._subtitle_timer.setInterval(500)
        self._subtitle_timer.timeout.connect(lambda:self._refresh_speaker_table('subtitle'))
        self.srt_text.textChanged.connect(self._subtitle_timer.start)
        self.srt_text.setMinimumHeight(135)
        self.srt_text.setMaximumHeight(190)
        layout.addWidget(self.srt_text)
        self.subtitle_speakers=QCheckBox('Transcript có tên nhân vật (Tên: lời thoại)')
        self.subtitle_speakers.toggled.connect(lambda _:self._refresh_speaker_table('subtitle'))
        layout.addWidget(self.subtitle_speakers)
        layout.addWidget(self._speaker_editor('subtitle'))
        self._studio_options('subtitle',layout)
        row=QHBoxLayout()
        render=QPushButton('▶ Tạo audio và phụ đề SRT')
        render.clicked.connect(lambda:self._render_studio('subtitle'))
        row.addWidget(render)
        estimate=QPushButton('Chỉ xuất SRT ước lượng')
        estimate.clicked.connect(self.do_srt)
        row.addWidget(estimate)
        layout.addLayout(row)
        layout.addWidget(QLabel('Lưu ý: timestamp khớp từng đoạn âm thanh, không phải căn chỉnh từng từ.'))
        layout.addWidget(QLabel('SRT từ WAV có sẵn: mỗi dòng transcript ứng với một WAV.'))
        self.srt_audio_files=QPlainTextEdit()
        self.srt_audio_files.setMaximumHeight(65)
        self.srt_audio_files.setPlaceholderText('Đường dẫn WAV, mỗi dòng một file…')
        layout.addWidget(self.srt_audio_files)
        actual=QPushButton('Tạo SRT từ WAV có sẵn')
        actual.clicked.connect(self.do_audio_srt)
        layout.addWidget(actual)
        layout.addStretch(1)
        return w

    def do_srt(self):
        text = self.srt_text.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Thiếu nội dung", "Nhập transcript trước khi tạo phụ đề."); return
        content = make_srt(text)
        p, _ = QFileDialog.getSaveFileName(self, "Lưu phụ đề", str(self._named_export(None, "Transcript", ".srt", title="Transcript")), "SRT (*.srt)")
        if p:
            target = publish_subtitles([], output_path(p, ".srt"), lambda _, dest: dest.write_text(content, encoding="utf-8-sig"))
            QMessageBox.information(self, "Đã xuất phụ đề", str(target))

    def _video_timeline_track_action(self, track):
        if track == 1:
            self.video_audio_output.setMuted(not self.video_audio_output.isMuted())
        elif track == 2:
            self.video_cc_button.toggle()
        elif track == 3:
            path = self.video_narration.text().strip()
            if not path or not Path(path).is_file():
                QMessageBox.information(self, 'Thuyết minh', 'Chưa có file thuyết minh. Hãy chọn hoặc tạo lồng tiếng trước.')
                return
            self.video_player.pause()
            self.player_panel.load(path)
            self.player_toggle.setChecked(True)
            self.player_panel.player.play()

    def _timeline_update_signals(self):
        model = self.video_cues.model()
        return (self.video_narration.textChanged, self.video_cues.itemChanged,
                model.rowsInserted,
                model.rowsRemoved, model.modelReset)

    @Slot()
    def _schedule_timeline_refresh(self):
        from shiboken6 import isValid
        timer = getattr(self, '_timeline_timer', None)
        if (not getattr(self, '_closing_window', False) and getattr(self, '_timeline_panel_open', True)
                and timer is not None and isValid(timer)):
            timer.start()

    def _connect_timeline_updates(self):
        if getattr(self, '_timeline_updates_connected', False): return
        for signal in self._timeline_update_signals():
            signal.connect(self._schedule_timeline_refresh)
        self._timeline_updates_connected = True

    def _disconnect_timeline_updates(self):
        from shiboken6 import isValid
        timer = getattr(self, '_timeline_timer', None)
        if timer is not None and isValid(timer): timer.stop()
        if getattr(self, '_timeline_updates_connected', False):
            for signal in self._timeline_update_signals():
                try: signal.disconnect(self._schedule_timeline_refresh)
                except (RuntimeError, TypeError): pass
        self._timeline_updates_connected = False

    def _timeline_refresh(self):
        if getattr(self, '_closing_window', False) or not hasattr(self, 'pro_timeline'): return
        if not getattr(self, '_timeline_panel_open', True): return
        try:
            rows = [(i, r.start_ms, r.end_ms, r.text, r.speaker)
                    for i, r in enumerate(self._dialogue_records())]
        except ValueError:
            # A partially edited row must not hide other valid cues.
            rows=[]
            for row in range(self.video_cues.rowCount()):
                try:
                    vals=[self.video_cues.item(row,c).text() for c in (0,1,2,4)]
                    rows.append((row,parse_time(vals[0]),parse_time(vals[1]),vals[2],vals[3]))
                except (AttributeError,ValueError): continue
        self.pro_timeline.canvas.group_rows = {i.row() for i in self.video_cues.selectionModel().selectedRows()}
        duration = self._video_project_duration()
        self.pro_timeline.set_data(duration,rows)
        self.pro_timeline.set_media(getattr(self,"_video_loaded_path",None),duration)
        self.pro_timeline.set_narration(self.video_narration.text().strip(),duration)
        from .speech_workspace import validated_spans
        spans = validated_spans(getattr(self, '_speech_map_stamp', None), self.video_source.text().strip(), duration)
        self.pro_timeline.set_speech_map(spans, rows)
        self.pro_timeline.set_selected(self._video_selected_row())
        if getattr(self, '_video_context_kind', None) in (0, 1, 3) and self.video_inspector_toggle.isChecked():
            self._video_inspect_track(self._video_context_kind, focus=False)
        if getattr(self,'_video_context_kind',None)==5 and self.video_inspector_toggle.isChecked():
            interval = self._video_context_interval
            if interval and (interval in self.pro_timeline.canvas.speech_gaps or interval in self.pro_timeline.canvas.speech_spans):
                self._video_inspect_speech(*interval, focus=False)
            else:
                self._video_inspect_track(5, focus=False)

    def _dialogue_ids(self):
        table = self.video_cues
        items = [table.item(r, 0) for r in range(table.rowCount())]
        raw = [item.data(Qt.UserRole + 96) if item is not None else None for item in items]
        ids = normalize_ids(raw, len(items))
        for item, old, uid in zip(items, raw, ids):
            if item is not None and old != uid:
                item.setData(Qt.UserRole + 96, uid)
        return ids

    def _dialogue_records(self):
        cached = getattr(self, '_dialogue_record_cache', None)
        if cached is None:
            table = self.video_cues
            ids = self._dialogue_ids()
            rows = [[table.item(r,c).text() if table.item(r,c) else None
                     for c in range(5)] for r in range(table.rowCount())]
            cached = self._dialogue_record_cache = records_from_rows(rows, ids)
        return cached

    def _invalidate_caption_index(self, *_):
        self._drag_index = None
        self._caption_index = None
        self._dialogue_record_cache = None

    def _drag_caption_row(self, position, drag, group):
        single = drag[0] if drag else None
        selected = group[0] if group else frozenset()
        key = (self.video_cues.rowCount(), single, selected)
        cache = getattr(self, '_drag_index', None)
        if cache is None or cache[0] != key:
            fixed, moving, valid = [], [], False
            for row in range(key[0]):
                try:
                    a, b = (parse_time(self.video_cues.item(row, col).text()) for col in (0, 1))
                except (AttributeError, ValueError):
                    continue
                if row == single:
                    valid = True
                else:
                    (moving if row in selected else fixed).append((row, a, b))
            cache = self._drag_index = key, CaptionIndex.build(fixed), CaptionIndex.build(moving), valid
        _, fixed, moving, valid = cache
        rows = [fixed.at(position)]
        if group:
            rows.append(moving.at(position - group[3]))
        if valid and drag[5][0] <= position < drag[5][1]:
            rows.append(single)
        return min((r for r in rows if r >= 0), default=-1)

    def _indexed_caption_row(self, position):
        index = getattr(self, '_caption_index', None)
        if index is None:
            intervals = []
            for row in range(self.video_cues.rowCount()):
                try:
                    intervals.append((row, parse_time(self.video_cues.item(row,0).text()),
                                      parse_time(self.video_cues.item(row,1).text())))
                except (AttributeError, ValueError):
                    continue
            index = self._caption_index = CaptionIndex.build(intervals)
        return index.at(position)

    def _editor_snapshot(self):
        self._dialogue_ids()
        table = self.video_cues
        context = (self.video_source.text().strip(), self.video_srt.text().strip())
        rows, signature = [], []
        for r in range(table.rowCount()):
            items, keys = [], []
            for c in range(table.columnCount()):
                item = table.item(r,c)
                items.append(item.clone() if item is not None else None)
                keys.append((table.model().itemData(table.model().index(r,c)), item.flags()) if item is not None else None)
            rows.append(tuple(items)); signature.append(tuple(keys))
        bindings = dict(getattr(self, "_video_saved_voice_bindings", {}))
        link = getattr(self, '_alignment_translation_link', None)
        font_size = self.video_font.value()
        return Snapshot(context, (tuple(signature), tuple(sorted(bindings.items())), link, font_size),
                        (tuple(rows), bindings, link, font_size), self._video_selected_row(),
                        max(1, table.rowCount() * table.columnCount()))

    def _editor_restore(self, snapshot):
        table = self.video_cues
        blocked = table.blockSignals(True)
        try:
            rows, bindings, link, font_size = snapshot.payload
            table.clearContents(); table.setRowCount(len(rows))
            for r, items in enumerate(rows):
                for c, item in enumerate(items):
                    if item is not None: table.setItem(r,c,item.clone())
                table.setRowHeight(r,42)
            if 0 <= snapshot.selection < table.rowCount(): table.selectRow(snapshot.selection)
            else: table.setCurrentCell(-1,-1); table.clearSelection()
        finally:
            table.blockSignals(blocked)
        self.video_font.setValue(font_size)
        self._alignment_translation_link = link
        self._invalidate_caption_index()
        self._video_saved_voice_bindings = dict(bindings)
        self._video_refresh_speaker_voices()
        self._video_persist_casting()
        self._video_select_cue(); self._timeline_refresh()
        self._video_refresh_caption_at(self.video_player.position())
        self._video_autosave_session()

    def _timeline_drag_preview(self, row, start, end, position):
        if row != self._video_selected_row() and not self.pro_timeline.canvas.group_drag:
            return
        self.video_player.pause()
        self.pro_timeline.selection_info.setText(
            f'Câu {row + 1} · {srt_time(start)} → {srt_time(end)}')
        self._video_seek_to(position)
        self._video_refresh_caption_at(position)

    def _timeline_drag_finished(self):
        self.pro_timeline.set_selected(self._video_selected_row())
        self._video_refresh_caption_at(self.video_player.position())

    @committed_edit
    def _timeline_edit(self,row,a,b):
        if not 0<=row<self.video_cues.rowCount(): return
        if self.pro_timeline.canvas.locked: return
        if not 0<=a<b: return
        duration = self._video_project_duration()
        if duration > 0 and b > duration: return
        self._timeline_write(row,(srt_time(a),srt_time(b)))

    def _timeline_write(self,row,values):
        self.video_cues.item(row,0).setText(values[0]); self.video_cues.item(row,1).setText(values[1])
        self.video_cues.selectRow(row); self._video_select_cue(); self._timeline_refresh()

    def _timeline_replay(self,redo=False):
        if self.pro_timeline.canvas.locked: return
        if not (self._editor_history.future if redo else self._editor_history.past): return
        try:
            if self._editor_history.replay(self._editor_snapshot(), self._editor_restore, redo):
                self.video_status.setText('Đã làm lại chỉnh sửa' if redo else 'Đã hoàn tác chỉnh sửa')
            else:
                self.video_status.setText('Không có chỉnh sửa tương thích để hoàn tác/làm lại.')
        except Exception as exc:
            self._editor_history.clear()
            QMessageBox.warning(self, 'Lịch sử chỉnh sửa', str(exc))

    def _video_tab(self):
        """Offline subtitle placement, dubbing, video preview and FFmpeg export."""
        class VideoWorkspacePage(QWidget):
            def resizeEvent(page, event):
                super().resizeEvent(event)
                if hasattr(self, '_video_workspace_wide'):
                    QTimer.singleShot(0, self._reflow_video_workspace)
            def showEvent(page, event):
                super().showEvent(event)
                if hasattr(self, '_video_workspace_wide'):
                    QTimer.singleShot(0, self._reflow_video_workspace)
        w = VideoWorkspacePage(); w.setObjectName('refinedVideoWorkspace'); layout = QVBoxLayout(w)
        layout.setContentsMargins(6, 4, 6, 4); layout.setSpacing(6)
        w.setStyleSheet('''
            QWidget#videoDialogueBrowser { border: 1px solid palette(mid); border-radius: 6px; }
            QFrame#videoInspectorSurface { border: 1px solid palette(mid); border-radius: 6px; }
            QPushButton#videoExportPrimary { color: white; padding: 6px 12px; border-radius: 6px;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #116c72,stop:1 #23636c); }
            QPushButton#videoExportPrimary:hover { background: #237e84; }
            QPushButton#videoExportPrimary:focus { border: 1px solid #c0d5ff; }
        ''')
        def panel_open(key, default):
            if os.getenv('VNVOICE_SAFE_START') == '1':
                return False
            try:
                return bool(self._ui_settings.value(key, default, type=bool))
            except (TypeError, ValueError, RuntimeError):
                logging.warning('Startup: ignoring invalid panel setting %s', key)
                return default
        source_box = QWidget()
        source_outer = QVBoxLayout(source_box)
        source_outer.setContentsMargins(0, 0, 0, 0)
        source_outer.setSpacing(2)
        self.source_toggle = QToolButton()
        self.source_toggle.setText('Nguồn video')
        self.source_toggle.setToolTip('Mở hoặc thu gọn video nguồn, phụ đề và thuyết minh')
        self.source_toggle.setCheckable(True)
        self.source_toggle.setChecked(panel_open('source_panel_open', False))
        self.source_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.source_toggle.setArrowType(Qt.DownArrow if self.source_toggle.isChecked() else Qt.RightArrow)
        self.source_toggle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.source_toggle.setMinimumHeight(31)
        self.source_toggle.setProperty('studioRole', 'secondary')
        project_bar = QHBoxLayout(); project_bar.setSpacing(6)
        project_bar.addWidget(self.source_toggle, 1)
        source_outer.addLayout(project_bar)
        source_body = QFrame()
        source_body.setObjectName('sourcePanelBody')
        source_form = QFormLayout(source_body)
        source_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        source_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        source_form.setContentsMargins(6,4,6,4); source_form.setSpacing(5)
        source_outer.addWidget(source_body)
        source_body.setVisible(self.source_toggle.isChecked())
        def toggle_source(opened):
            source_body.setVisible(opened)
            self.source_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)
            QSettings('VNVoice','Studio80').setValue('source_panel_open', opened)
        self.source_toggle.toggled.connect(toggle_source)
        self.video_source = QLineEdit()
        self.video_source.setPlaceholderText('Video gốc .mp4, .mkv, .mov…')
        def update_project_summary(value):
            self.source_toggle.setToolTip(value or 'Mở hoặc thu gọn nguồn video, phụ đề và thuyết minh')
        self.video_source.textChanged.connect(update_project_summary)
        self.video_source.editingFinished.connect(self._video_open_preview)
        source_form.addRow('Video gốc:', self._video_path_row(self.video_source, 'video'))
        # Ảnh tĩnh & Slideshow JSON đã được chuyển sang tab 'Ghép video & audio'.
        restore_session = QPushButton('Phục hồi phiên', source_body)
        restore_session.setToolTip('Khôi phục phiên biên tập đã tự lưu.')
        restore_session.clicked.connect(self._video_offer_recovery)
        restore_session.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        restore_session.setStyleSheet('QPushButton { padding: 3px 12px; min-height: 0px; }')
        restore_session.setFixedHeight(max(28, restore_session.fontMetrics().height() + 10))
        source_form.addRow(restore_session)
        self.video_narration = QLineEdit()
        self.video_narration.setPlaceholderText('Tùy chọn: WAV / MP3 thuyết minh hoặc lồng tiếng đã tạo')
        source_form.addRow('Thuyết minh:', self._video_path_row(self.video_narration, 'audio'))
        self.video_srt = QLineEdit()
        self.video_srt.setPlaceholderText('Nạp phụ đề SRT / ASS / SSA / VTT / LRC')
        source_form.addRow('Phụ đề:', self._video_path_row(self.video_srt, 'srt'))
        layout.addWidget(source_box)

        split = QSplitter(Qt.Horizontal)
        editor = QWidget(); left = QVBoxLayout(editor); left.setContentsMargins(6,4,6,4)
        editor.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        subtitle_header = QHBoxLayout(); subtitle_header.addWidget(QLabel('LỜI THOẠI')); subtitle_header.addStretch(1)
        left.addLayout(subtitle_header)
        self.video_cues = QTableWidget(0, 5)
        self.video_cues.setHorizontalHeaderLabels(['Bắt đầu', 'Kết thúc', 'Nội dung', 'Vị trí X/Y', 'Vai / giọng'])
        self.video_cues.setColumnHidden(4, True)
        self.video_cues.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        cue_header = self.video_cues.horizontalHeader()
        cue_header.setMinimumSectionSize(42)
        cue_header.setSectionsMovable(False)
        cue_header.setStretchLastSection(False)
        for column, sample in ((0, '00:00:00.000'), (1, '00:00:00.000'), (3, 'Vị trí X/Y'), (4, 'Vai / giọng')):
            cue_header.setSectionResizeMode(column, QHeaderView.Interactive)
            self.video_cues.setColumnWidth(column, max(72, cue_header.fontMetrics().horizontalAdvance(sample) + 18))
        self.video_cues.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.video_cues.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.video_cues.setTextElideMode(Qt.ElideRight)
        self.video_cues.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.video_cues.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.video_cues.setMinimumHeight(110)
        self.video_cues.setAlternatingRowColors(True)
        self.video_cues.itemSelectionChanged.connect(self._video_select_cue)
        self.video_cues.itemChanged.connect(self._video_speaker_cell_changed)
        # Model signals are independent of table.blockSignals during bulk edits.
        cue_model = self.video_cues.model()
        for signal in (cue_model.dataChanged, cue_model.rowsInserted, cue_model.rowsRemoved,
                       cue_model.modelReset, cue_model.layoutChanged):
            signal.connect(self._invalidate_caption_index)
        self._drag_index = None
        self._caption_index = None
        self._dialogue_record_cache = None
        left.addWidget(self.video_cues, 1)
        editor.setObjectName('videoDialogueBrowser')
        
        # Centralized commands: no large action grid in the property panel.
        commands = QToolButton(w); commands.setPopupMode(QToolButton.InstantPopup)
        commands.setObjectName('videoEditCommands')
        commands.setMinimumHeight(28)
        menu = QMenu(commands); menu.setObjectName('videoEditMenu')
        menu.addAction('Kiểm tra & báo cáo…', self._video_audit_subtitles)
        timing_menu = QMenu('Timecode', commands); timing_menu.setObjectName('videoEditMenu')
        timing_menu.addAction('Dời timecode…', self._video_choose_shift_scope)
        timing_menu.addAction('Căn chỉnh theo lời thoại…', self._video_align_existing)
        timing_menu.addAction('Sửa chồng lấn nhỏ…', self._video_repair_small_overlaps)
        menu.addAction('Kiểm chứng nội dung đã chọn…', self._video_recognize_region)
        menu.addAction('AI kiểm chứng văn bản…', self._video_ai_text_review)
        menu.addAction('Tách lời thoại theo người nói…', self._video_split_speakers)
        role_toggle = QToolButton(); role_toggle.setText('Vai / giọng'); role_toggle.setCheckable(True)
        role_toggle.setToolTip('Hiện cột phân vai khi cần chỉnh sửa; không xóa dữ liệu phân vai')
        role_toggle.toggled.connect(lambda visible: self.video_cues.setColumnHidden(4, not visible))
        subtitle_header.addWidget(role_toggle)
        browser_actions = QHBoxLayout()
        for label, callback, tip in [('＋', self._video_add_cue, 'Thêm câu tại vị trí phát'), ('−', self._video_delete_cue, 'Xóa câu đang chọn'), ('Tìm…', self._video_find_cue, 'Tìm nội dung hoặc #số câu (Ctrl+F)')]:
            button = QToolButton(editor); button.setText(label); button.setToolTip(tip)
            button.clicked.connect(callback); browser_actions.addWidget(button)
        browser_actions.addStretch(1); left.addLayout(browser_actions)
        find_shortcut = QShortcut(QKeySequence('Ctrl+F'), w)
        find_shortcut.setContext(Qt.WidgetWithChildrenShortcut)
        find_shortcut.activated.connect(self._video_find_cue)

        preview = QWidget(); right = QVBoxLayout(preview); right.setContentsMargins(4,0,0,0)
        # No redundant PREVIEW label or instructions above the player
        self.video_player = QMediaPlayer(self)
        self.video_audio_output = QAudioOutput(self)
        self.video_player.setAudioOutput(self.video_audio_output)
        self.video_widget = VideoOverlayView()
        self.video_widget.on_play_pause = self._video_toggle_play
        self.video_widget.on_fullscreen_toggle = self._video_fullscreen
        self.video_overlay = VideoSubtitleOverlay(self._video_overlay_moved)
        self.video_overlay.on_drag_start = self._video_begin_overlay_drag
        self.video_overlay.on_resize_start = self._video_begin_overlay_resize
        self.video_overlay.on_resize_finish = self._video_finish_overlay_resize
        self.video_widget.canvas.addItem(self.video_overlay)
        self.video_player.setVideoOutput(self.video_widget.video_item)
        self.video_player.sourceChanged.connect(lambda *_: self.video_widget._blur_backdrop.clear())
        self.video_widget.video_item.nativeSizeChanged.connect(
            lambda size: self.video_widget.set_native_frame(size.width(), size.height()))
        controls = QWidget()
        controls.setObjectName('videoFloatingControls')
        floating = QVBoxLayout(controls)
        floating.setContentsMargins(14, 8, 14, 8)
        floating.setSpacing(6)
        self.video_seek = QSlider(Qt.Horizontal)
        self.video_seek.setRange(0, 0)
        self.video_player.durationChanged.connect(lambda duration: self.video_seek.setRange(0, max(0, duration)))
        self.video_seek.actionTriggered.connect(lambda _action: self._video_seek_to(self.video_seek.sliderPosition()))
        self.video_seek.setToolTip('Kéo để tua video')
        self.video_seek.setAccessibleName('Vị trí phát video')
        self.video_player.positionChanged.connect(self._video_update_position)
        floating.addWidget(self.video_seek)
        bar = QHBoxLayout()
        bar.setSpacing(6)
        play = QToolButton(); play.setObjectName('previewPrimaryPlay'); play.setIcon(studio_preview_icon('play')); play.setIconSize(QSize(17, 17)); play.setToolTip('Phát / Tạm dừng (Space)')
        play.setAccessibleName('Phát / Tạm dừng'); play.setFixedSize(30, 30); play.clicked.connect(self._video_toggle_play); bar.addWidget(play)
        self.video_play_button = play
        self.video_player.playbackStateChanged.connect(
            lambda state: play.setIcon(studio_preview_icon('pause' if state == QMediaPlayer.PlayingState else 'play')))
        volume = QToolButton(); volume.setIcon(studio_preview_icon('volume')); volume.setIconSize(QSize(17,17)); volume.setToolTip('Bật / tắt tiếng')
        volume.setAccessibleName('Bật / tắt tiếng'); volume.setFixedSize(30, 30); volume.clicked.connect(lambda: self.video_audio_output.setMuted(not self.video_audio_output.isMuted()))
        self.video_audio_output.mutedChanged.connect(lambda muted: volume.setIcon(studio_preview_icon('muted' if muted else 'volume')))
        bar.addWidget(volume)
        # Keep maintenance and experimental controls out of the playback row.
        preview_options = QToolButton(); preview_options.setText('⋯')
        preview_options.setAccessibleName('Tùy chọn Preview')
        preview_options.setToolTip('Nạp lại nguồn hoặc quản lý Proxy thử nghiệm')
        preview_options.setFixedSize(30, 30)
        preview_options.setPopupMode(QToolButton.InstantPopup)
        preview_menu = QMenu(preview_options); preview_menu.setObjectName('videoEditMenu')
        preview_menu.addAction('Bố cục khung xuất / vị trí chữ', lambda: self._video_show_output_layout())
        preview_menu.addAction('Nạp lại video nguồn', lambda: self._video_open_preview(force=True))
        proxy = preview_menu.addAction('Proxy', self._video_create_proxy)
        proxy.setToolTip('Tạo hoặc bật/tắt proxy Preview (thử nghiệm); không đổi nguồn dự án.')
        preview_options.setMenu(preview_menu); bar.addWidget(preview_options)
        self.video_proxy_button = proxy
        self._video_proxy_session = None
        self._video_proxy_active = False
        self.video_clock = QLabel('00:00 / 00:00'); bar.addWidget(self.video_clock)
        self.video_preview_state = _PreviewStatusLabel('Chưa chọn video')
        bar.addStretch(1)
        captions = QToolButton(); captions.setText('CC'); captions.setObjectName('previewCaptions'); captions.setToolTip('Ẩn / hiện phụ đề')
        self.video_cc_button = captions
        captions.setAccessibleName('Ẩn / hiện phụ đề'); captions.setFixedSize(32, 30); captions.setCheckable(True); captions.setChecked(True)
        captions.toggled.connect(lambda _: self._video_refresh_caption_at(self.video_player.position()))
        bar.addWidget(captions)
        layout_button=QToolButton(); layout_button.setText('9:16'); layout_button.setToolTip('Bố cục khung xuất và vị trí phụ đề'); layout_button.setAccessibleName('Bố cục video dọc'); layout_button.clicked.connect(self._video_toggle_output_preview); bar.addWidget(layout_button); self.video_layout_button=layout_button
        full = QToolButton(); full.setObjectName('previewFullscreen'); full.setIcon(studio_preview_icon('fullscreen')); full.setToolTip('Toàn màn hình (Esc để thoát)')
        self.video_full_button = full
        full.setIconSize(QSize(17, 17))
        full.setAccessibleName('Toàn màn hình'); full.setFixedSize(30, 30); full.clicked.connect(self._video_fullscreen); bar.addWidget(full)
        floating.addLayout(bar)
        floating.addWidget(self.video_preview_state)
        # Minimal player: controls live BELOW the image, never cover video/subtitles.
        controls.setParent(preview)
        controls.setStyleSheet(preview_transport_style(self.preferences['theme'], self.preferences.get('custom_theme')))
        right.addWidget(self.video_widget, 1)
        self.video_external_controls = controls
        right.addWidget(controls, 0)
        # Subtitle is rendered directly over the video; no duplicate preview/canvas.
        xy = QFormLayout()
        xy.setContentsMargins(2, 2, 2, 2); xy.setSpacing(5)
        xy.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        xy.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.video_x = QSpinBox(); self.video_x.setRange(0,1920); self.video_x.setValue(960)
        self.video_y = QSpinBox(); self.video_y.setRange(0,1080); self.video_y.setValue(970)
        for control in (self.video_x, self.video_y):
            control.setMinimumWidth(0)
            control.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        xy.addRow('X', self.video_x)
        xy.addRow('Y', self.video_y)
        self.video_position_margin = QSpinBox(); self.video_position_margin.setRange(0,20); self.video_position_margin.setValue(6); self.video_position_margin.setSuffix('%')
        self.video_position_scope = QComboBox()
        self.video_position_scope.addItem('Dòng hiện tại', 'current')
        self.video_position_scope.addItem('Các dòng đã chọn', 'selected')
        self.video_position_scope.addItem('Toàn bộ phụ đề', 'all')
        self.video_position_scope.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.video_position_scope.setMinimumContentsLength(8)
        xy.addRow('Phạm vi', self.video_position_scope)
        apply_pos = QPushButton('Áp dụng X/Y'); apply_pos.clicked.connect(self._video_apply_position)
        xy.addRow(apply_pos)
        xy.addRow('Lề an toàn', self.video_position_margin)
        safe_pos = QPushButton('Đưa vào vùng an toàn')
        safe_pos.setToolTip('Chỉ chỉnh những câu vượt vùng an toàn; giữ vị trí riêng của mỗi câu khi có thể.')
        safe_pos.clicked.connect(lambda checked=False: self._video_apply_position(safe_only=True))
        xy.addRow(safe_pos)
        self.video_safe_guides = QCheckBox('Hiện vùng an toàn')
        self.video_snap_guides = QCheckBox('Bắt dính khi kéo')
        xy.addRow(self.video_safe_guides)
        xy.addRow(self.video_snap_guides)

        self.video_safe_guides.setToolTip('Chỉ hiển thị trong Preview, không xuất vào video.')
        self.video_snap_guides.setToolTip('Bắt dính tâm hoặc mép vùng an toàn trong khoảng 8 pixel hiển thị khi kéo câu.')
        def update_position_guides(*_):
            margin = self.video_position_margin.value()
            self.video_widget.set_safe_guides(self.video_safe_guides.isChecked(), margin)
            self.video_overlay.snap_enabled = self.video_snap_guides.isChecked()
            self.video_overlay.snap_margin = margin
            self.video_overlay.snap_region = self._video_snap_region
        # Restore only editing preferences, never cue coordinates.
        try:
            self.video_position_margin.setValue(self._ui_settings.value('rc277_safe_margin', 6, type=int))
            self.video_safe_guides.setChecked(self._ui_settings.value('rc277_safe_guides', False, type=bool))
            self.video_snap_guides.setChecked(self._ui_settings.value('rc277_snap_guides', False, type=bool))
        except (TypeError, ValueError, RuntimeError):
            logging.warning('Invalid saved caption guide preferences')
        self.video_safe_guides.toggled.connect(lambda value: self._ui_settings.setValue('rc277_safe_guides', value))
        self.video_snap_guides.toggled.connect(lambda value: self._ui_settings.setValue('rc277_snap_guides', value))
        self.video_position_margin.valueChanged.connect(lambda value: self._ui_settings.setValue('rc277_safe_margin', value))
        self.video_safe_guides.toggled.connect(update_position_guides)
        self.video_snap_guides.toggled.connect(update_position_guides)
        self.video_position_margin.valueChanged.connect(update_position_guides)
        update_position_guides()
        self.video_caption_edit = QPlainTextEdit(); self.video_caption_edit.setMaximumHeight(76)
        self.video_caption_edit.setPlaceholderText('Sửa nội dung phụ đề của hàng đang chọn')
        inspector_box = QFrame(); inspector_box.setObjectName('videoInspectorSurface')
        inspector_layout = QVBoxLayout(inspector_box); inspector_layout.setContentsMargins(8,6,8,6)
        inspector_layout.setSpacing(6)
        self.video_cue_inspector = QLabel('Chọn đối tượng trên Timeline')
        self.video_cue_inspector.setWordWrap(True)
        self.video_cue_inspector.setTextFormat(Qt.PlainText)
        inspector_layout.addWidget(self.video_cue_inspector)
        self._video_cue_fields = QWidget(inspector_box)
        fields = QVBoxLayout(self._video_cue_fields); fields.setContentsMargins(0,0,0,0); fields.setSpacing(6)
        self._video_original_label = QLabel('Nguyên ngữ (đã liên kết)')
        self._video_original_text = QPlainTextEdit(); self._video_original_text.setReadOnly(True); self._video_original_text.setMaximumHeight(62)
        fields.addWidget(self._video_original_label); fields.addWidget(self._video_original_text)
        self._video_original_label.hide(); self._video_original_text.hide()
        self._video_current_label = QLabel('Nội dung phụ đề')
        fields.addWidget(self._video_current_label); fields.addWidget(self.video_caption_edit)
        times = QFormLayout(); times.setSpacing(4)
        times.setRowWrapPolicy(QFormLayout.WrapLongRows)
        times.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.video_start = QLineEdit(); self.video_start.setPlaceholderText('00:00:00,000'); self.video_start.setMinimumWidth(0)
        self.video_end = QLineEdit(); self.video_end.setPlaceholderText('00:00:03,000'); self.video_end.setMinimumWidth(0)
        times.addRow('Bắt đầu', self.video_start); times.addRow('Kết thúc', self.video_end)
        fields.addLayout(times)
        # Explicit save is necessary: editing fields does not commit the cue.
        # Audition and regeneration already exist in the timeline context menu.
        save_cue = QPushButton('Lưu nội dung / thời gian')
        save_cue.setToolTip('Lưu nội dung và timecode của câu đang chọn')
        save_cue.clicked.connect(self._video_apply_text)
        save_cue.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        fields.addWidget(save_cue)
        position_toggle = QToolButton(self._video_cue_fields)
        position_toggle.setText('Vị trí phụ đề'); position_toggle.setCheckable(True)
        position_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); position_toggle.setArrowType(Qt.RightArrow)
        position_panel = QWidget(self._video_cue_fields); position_panel.setLayout(xy)
        position_panel.hide()
        position_toggle.toggled.connect(position_panel.setVisible)
        position_toggle.toggled.connect(lambda opened: position_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow))
        inspector_tabs = QTabWidget(inspector_box)
        inspector_tabs.setDocumentMode(True)
        inspector_tabs.tabBar().setExpanding(False)
        inspector_tabs.tabBar().setStyleSheet("QTabBar::tab { min-height: 24px; min-width: 82px; padding: 3px 8px; margin: 0px 3px 0px 0px; }")
        inspector_layout.addWidget(inspector_tabs, 1)
        cue_page = QWidget(); cue_page_layout = QVBoxLayout(cue_page)
        cue_page_layout.setContentsMargins(0, 0, 0, 0)
        cue_scroll = QScrollArea(); cue_scroll.setWidgetResizable(True)
        cue_scroll.setFrameShape(QFrame.NoFrame); cue_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        fields.setSizeConstraint(QLayout.SetMinimumSize)
        cue_scroll.setWidget(self._video_cue_fields)
        self._video_cue_scroll = cue_scroll
        cue_page_layout.addWidget(cue_scroll, 1); cue_scroll.hide()
        self._video_cue_fields.hide()
        inspector_tabs.addTab(cue_page, 'Nội dung')
        subtitle_page = QWidget(); subtitle_layout = QVBoxLayout(subtitle_page)
        subtitle_layout.setContentsMargins(4, 4, 4, 4); subtitle_layout.setSpacing(6)
        position_toggle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        position_toggle.setMinimumHeight(28)
        subtitle_scroll = QScrollArea(); subtitle_scroll.setWidgetResizable(True)
        subtitle_scroll.setFrameShape(QFrame.NoFrame); subtitle_scroll.setWidget(subtitle_page)
        subtitle_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        subtitle_layout.setSizeConstraint(QLayout.SetMinimumSize)
        subtitle_scroll.setMinimumHeight(0)
        inspector_tabs.addTab(subtitle_scroll, 'Kiểu chữ')
        self._video_inspector_tabs = inspector_tabs
        fields.addWidget(position_toggle); fields.addWidget(position_panel)
        fields.addStretch(1)
        position_toggle.setChecked(False)
        position_panel.setToolTip('Chọn câu đang hiển thị, kéo trực tiếp chữ trong Preview. Phạm vi áp dụng theo lựa chọn bên dưới.')
        self._video_track_fields = QScrollArea(inspector_box)
        self._video_track_fields.setWidgetResizable(True)
        self._video_track_fields.setFrameShape(QFrame.NoFrame)
        self._video_track_fields.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        track_body = QWidget(); self._video_track_fields.setWidget(track_body)
        track_fields = QVBoxLayout(track_body); track_fields.setContentsMargins(4,4,4,4); track_fields.setSpacing(5)
        track_fields.setSizeConstraint(QLayout.SetMinimumSize)
        self._video_track_detail = QLabel(); self._video_track_detail.setWordWrap(True); self._video_track_detail.setTextFormat(Qt.PlainText)
        track_fields.addWidget(self._video_track_detail)
        self._video_speech_summary = QGroupBox('Tổng quan hội thoại')
        summary_layout = QVBoxLayout(self._video_speech_summary)
        summary_layout.setContentsMargins(8, 10, 8, 8); summary_layout.setSpacing(5)
        metrics = QGridLayout(); metrics.setHorizontalSpacing(8); metrics.setVerticalSpacing(3)
        self._video_speech_total = QLabel('—'); self._video_speech_missing = QLabel('—')
        for column, (title, value) in enumerate((('Vùng lời nói', self._video_speech_total), ('Nghi thiếu phụ đề', self._video_speech_missing))):
            heading = QLabel(title); heading.setWordWrap(True)
            value.setWordWrap(True)
            font = value.font(); font.setBold(True); value.setFont(font)
            metrics.addWidget(heading, 0, column); metrics.addWidget(value, 1, column)
            metrics.setColumnStretch(column, 1)
        summary_layout.addLayout(metrics)
        self._video_speech_coverage = QLabel('Độ phủ bằng chứng: —'); self._video_speech_coverage.setWordWrap(True)
        summary_layout.addWidget(self._video_speech_coverage)
        self._video_speech_bar = QProgressBar(); self._video_speech_bar.setRange(0, 1000)
        self._video_speech_bar.setTextVisible(False); self._video_speech_bar.setFixedHeight(7)
        summary_layout.addWidget(self._video_speech_bar)
        self._video_speech_note = QLabel('Xanh: lời nói · Vàng nâu: nghi thiếu. Độ phủ không phải độ chính xác ASR.')
        self._video_speech_note.setWordWrap(True); summary_layout.addWidget(self._video_speech_note)
        self._video_speech_selection = QLabel(); self._video_speech_selection.setWordWrap(True)
        self._video_speech_selection.setTextFormat(Qt.PlainText); summary_layout.addWidget(self._video_speech_selection)
        self._video_speech_selection.hide()
        track_fields.addWidget(self._video_speech_summary); self._video_speech_summary.hide()
        self._video_preview_volume = QWidget(track_body)
        volume_row = QHBoxLayout(self._video_preview_volume); volume_row.setContentsMargins(0,0,0,0)
        volume_row.addWidget(QLabel('Âm lượng xem'))
        volume_slider = QSlider(Qt.Horizontal); volume_slider.setRange(0,100); volume_slider.setValue(round(self.video_audio_output.volume()*100))
        volume_slider.valueChanged.connect(lambda value: self.video_audio_output.setVolume(value/100))
        self.video_audio_output.volumeChanged.connect(lambda value: volume_slider.setValue(round(value*100)))
        volume_row.addWidget(volume_slider, 1)
        volume_value = QLabel(); volume_value.setMinimumWidth(34)
        def update_preview_volume(*_):
            muted = self.video_audio_output.isMuted()
            volume_value.setText(f'{round(self.video_audio_output.volume()*100)}%')
            if getattr(self, '_video_context_kind', None) == 1:
                self._video_track_action_btn.setText('Bật tiếng xem' if muted else 'Tắt tiếng xem')
        volume_row.addWidget(volume_value); track_fields.addWidget(self._video_preview_volume)
        self.video_audio_output.volumeChanged.connect(update_preview_volume)
        self.video_audio_output.mutedChanged.connect(update_preview_volume)
        self._video_track_action_btn = QToolButton(); track_fields.addWidget(self._video_track_action_btn)
        update_preview_volume()
        self._video_track_action_btn.clicked.connect(self._video_context_action)
        self._video_gap_asr_btn = QToolButton(); self._video_gap_asr_btn.setText('Nhận dạng vùng này'); self._video_gap_asr_btn.clicked.connect(self._video_recognize_speech_gap)
        track_fields.addWidget(self._video_gap_asr_btn)
        self._video_gap_nav = QWidget(track_body)
        gap_nav = QHBoxLayout(self._video_gap_nav); gap_nav.setContentsMargins(0,0,0,0)
        gap_buttons = []
        for label, direction in (('‹ Trước', -1), ('Tiếp ›', 1)):
            button = QToolButton(); button.setText(label)
            button.setToolTip('Vùng nghi thiếu trước' if direction < 0 else 'Vùng nghi thiếu tiếp theo')
            button.clicked.connect(lambda checked=False, d=direction: self._video_navigate_gap(d))
            gap_buttons.append(button)
        gap_nav.addWidget(_CompactCommandBar(*gap_buttons))
        track_fields.addWidget(self._video_gap_nav); self._video_gap_nav.hide()
        self._video_gap_all_btn = QToolButton(); self._video_gap_all_btn.setText('Nhận dạng các vùng nghi thiếu')
        self._video_gap_all_btn.clicked.connect(self._video_recognize_all_missing)
        track_fields.addWidget(self._video_gap_all_btn); self._video_gap_all_btn.hide()
        for button in (self._video_track_action_btn, self._video_gap_asr_btn, self._video_gap_all_btn):
            button.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self._video_gap_all_btn.setText('Phục hồi vùng thiếu')
        self._video_gap_all_btn.setToolTip('Nhận dạng bổ sung các vùng nghi thiếu; duyệt kết quả trước khi thêm.')
        self._video_gap_asr_btn.setToolTip('Nhận dạng bổ sung vùng đang chọn.')
        track_fields.addStretch(1)
        cue_page_layout.addWidget(self._video_track_fields, 1); self._video_track_fields.hide()
        cue_page_layout.addStretch(0)
        self._video_context_kind = None; self._video_context_interval = None
        inspector_box.setMinimumWidth(240); inspector_box.setMaximumWidth(420)
        inspector_box.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        split.addWidget(preview)
        split.addWidget(inspector_box)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(6)
        split.setStretchFactor(0, 5)
        split.setStretchFactor(1, 2)
        self._video_browser_panel = editor
        self._video_inspector_panel = inspector_box
        self._video_editor_split = split
        panel_bar = QHBoxLayout()
        self.video_browser_toggle = QToolButton(w)
        self.video_browser_toggle.setText('Lời thoại')
        self.video_browser_toggle.setToolTip('Hiện hoặc ẩn danh sách lời thoại; chọn vị trí bằng nút Vị trí lời thoại')
        self.video_inspector_toggle = QToolButton(w)
        self.video_inspector_toggle.setText('Thuộc tính')
        for toggle in (self.video_browser_toggle, self.video_inspector_toggle):
            toggle.setCheckable(True)
            toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            panel_bar.addWidget(toggle)
        # Panel switches remain accessible even when the timeline is collapsed.
        layout.addWidget(split, 1)
        self._video_workspace_layout = layout
        # Keep the optional browser below the preview rather than squeezing it horizontally.
        editor.setParent(w)
        layout.addWidget(editor)
        editor.setMaximumHeight(260)
        editor.setMinimumWidth(0)
        def show_panel(toggle, panel, key, opened, persist=True):
            panel.setVisible(opened)
            toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)
            if persist and not getattr(self, '_rc100_switching_focus', False):
                self._ui_settings.setValue(key, opened)
        for toggle, panel, key, default in (
                (self.video_browser_toggle, editor, 'rc100_browser_open', True),
                (self.video_inspector_toggle, inspector_box, 'rc100_inspector_open', True)):
            toggle.setChecked(panel_open(key, default))
            show_panel(toggle, panel, key, toggle.isChecked(), persist=False)
            toggle.toggled.connect(lambda opened, t=toggle, p=panel, k=key: show_panel(t,p,k,opened))
        split.setSizes([760, 300])
        self._video_workspace_wide = None
        self._video_browser_preference = str(self._ui_settings.value('rc256_dialogue_position', 'left'))
        if self._video_browser_preference not in ('left', 'below', 'auto'):
            self._video_browser_preference = 'left'
        self._reflow_video_workspace()
        split.splitterMoved.connect(self._save_video_split_sizes)
        from .pro_timeline import ProTimeline
        self.pro_timeline=ProTimeline()
        self.pro_timeline.preview_refresh_requested.connect(self._schedule_timeline_refresh)
        # A single timeline toolbar: group infrequent commands in one menu.
        timeline_tools = self.pro_timeline.command_bar
        edit_menu = QMenu(commands); edit_menu.setObjectName('videoEditMenu')
        # Browser owns add/delete/search. Keep add/delete as a fallback only when hidden.
        add_action = edit_menu.addAction('Thêm câu tại vị trí phát', self._video_add_cue)
        delete_action = edit_menu.addAction('Xóa câu đang chọn', self._video_delete_cue)
        edit_menu.addSeparator()
        edit_menu.addMenu(timing_menu)
        recovery_menu = edit_menu.addMenu('Phục hồi lời thoại'); recovery_menu.setObjectName('videoEditMenu')
        recovery_menu.addAction('Hoàn thiện phụ đề…', self._video_subtitle_completion)
        recovery_menu.addAction('Nhận dạng vùng nghi thiếu…', self._video_recognize_all_missing)
        edit_menu.addMenu(menu).setText('Kiểm tra và xử lý')
        edit_menu.addSeparator()
        edit_menu.addAction('Liên kết phụ đề gốc…', self._video_link_original_subtitles)
        edit_menu.addAction('Xuất phụ đề…', self._video_export_subtitles)
        def refresh_edit_menu():
            browser_hidden = not editor.isVisible()
            add_action.setVisible(browser_hidden)
            delete_action.setVisible(browser_hidden)
            locked = self.pro_timeline.canvas.locked
            add_action.setEnabled(browser_hidden and not locked)
            delete_action.setEnabled(browser_hidden and not locked and self._video_selected_row() >= 0)
            recovery_menu.menuAction().setEnabled(
                not locked and not self._queue_active and not self.queue
                and bool(getattr(self, '_video_loaded_path', None))
                and getattr(self, '_alignment_translation_link', None) is None)
        edit_menu.aboutToShow.connect(refresh_edit_menu)
        commands.setText('Biên tập'); commands.setMenu(edit_menu)
        commands.setToolTip('Timecode, phục hồi lời thoại, kiểm tra và xuất phụ đề. Ctrl+F: tìm câu.')
        timeline_tools.insertWidget(0, commands)
        recovery_button = QToolButton(); recovery_button.setText('Nhận dạng tại điểm')
        recovery_button.setMinimumHeight(28)
        recovery_button.setToolTip('Trong câu thoại sẽ kiểm chứng nội dung. Ở khoảng trống sẽ tìm lời thoại mới.')
        recovery_button.clicked.connect(lambda: self._video_recognize_at_point(self.video_player.position()))
        timeline_tools.insertWidget(1, recovery_button)
        canvas = self.pro_timeline.canvas
        canvas.setContextMenuPolicy(Qt.CustomContextMenu)
        def cue_context(point):
            x, y = point.x(), point.y()
            if x < canvas.LEFT_WIDTH:
                return
            on_subtitle = canvas.SUBTITLE_TRACK_INDEX not in canvas.hidden_tracks and canvas.subtitle_band() <= y < canvas.subtitle_band() + canvas.ROW_HEIGHT - 8
            on_audio = canvas.row_y(1) <= y < canvas.row_y(1) + canvas.ROW_HEIGHT - 8 and 1 not in canvas.hidden_tracks
            if not (on_subtitle or on_audio): return
            position = canvas.time(x)
            row = next((r for r,a,b,_,_ in reversed(canvas.visible_cues(position, position + 1)) if a <= position < b), None) if on_subtitle else None
            if row is None:
                context = QMenu(canvas)
                context.addAction('Nhận dạng lời thoại tại đây…', lambda: self._video_recognize_at_point(position))
                context.exec(canvas.mapToGlobal(point)); return
            self._video_context_cue_selected(row)
            context = QMenu(canvas)
            context.addAction('Sửa câu', self._video_focus_inspector)
            context.addAction('Nghe lời thoại gốc', self._video_listen_selected)
            context.addAction('Nhận dạng lại', self._video_recognize_region)
            context.addAction('Nhận dạng lời thoại tại đây…', lambda: self._video_recognize_at_point(position))
            context.addAction('Tạo lại giọng', self._video_regenerate_selected_dub)
            context.addSeparator()
            if not canvas.locked:
                context.addAction('Xóa câu', self._video_delete_cue)
            context.exec(canvas.mapToGlobal(point))
        canvas.customContextMenuRequested.connect(cue_context)

        self._editor_history=EditorHistory()
        self.video_source.textChanged.connect(lambda *_: self._editor_history.clear())
        self.video_srt.textChanged.connect(lambda *_: self._editor_history.clear())
        # Keep the timeline instance and its state; only collapse its presentation.
        self.timeline_toggle = QToolButton()
        self.timeline_toggle.setText('Dòng thời gian')
        self.timeline_toggle.setCheckable(True)
        self.timeline_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.timeline_toggle.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.timeline_toggle.setMinimumHeight(31)
        self.timeline_toggle.setProperty('studioRole', 'secondary')
        self.timeline_toggle.setChecked(panel_open('timeline_panel_open', True))
        def toggle_timeline(opened, persist=True):
            self._timeline_panel_open = bool(opened)
            self.pro_timeline.setVisible(opened)
            self.timeline_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)
            if persist and not getattr(self, '_rc100_switching_focus', False):
                self._ui_settings.setValue('timeline_panel_open', opened)
            if opened and hasattr(self, '_timeline_timer'):
                self._schedule_timeline_refresh()
        self.timeline_toggle.toggled.connect(toggle_timeline)
        panel_bar.insertWidget(0, self.timeline_toggle)
        focus_button = QToolButton(w); focus_button.setText('Tập trung Preview'); focus_button.setCheckable(True)
        def focus_preview(enabled):
            toggles = (self.video_browser_toggle, self.video_inspector_toggle, self.timeline_toggle)
            self._rc100_switching_focus = True
            try:
                if enabled:
                    self._rc100_panel_snapshot = tuple(toggle.isChecked() for toggle in toggles)
                    for toggle in toggles:
                        toggle.setChecked(False)
                else:
                    for toggle, state in zip(toggles, getattr(self, '_rc100_panel_snapshot', (True, True, True))):
                        toggle.setChecked(state)
            finally:
                self._rc100_switching_focus = False
        focus_button.toggled.connect(focus_preview)
        panel_bar.addWidget(focus_button)
        reset_button = QToolButton(w); reset_button.setText('Khôi phục bố cục')
        def reset_workspace():
            focus_button.setChecked(False)
            for toggle in (self.video_browser_toggle, self.video_inspector_toggle, self.timeline_toggle):
                toggle.setChecked(True)
            self._video_browser_preference = 'left'
            self._ui_settings.setValue('rc256_dialogue_position', 'left')
            for key in ('left', 'below_horizontal', 'below_vertical'):
                self._ui_settings.remove('rc257_split_' + key)
            self._reflow_video_workspace()
            split.setSizes([380, 650, 300] if self._video_workspace_wide else [760, 300])
        reset_button.clicked.connect(reset_workspace); panel_bar.addWidget(reset_button)
        position_button = QToolButton(w); position_button.setText('Vị trí lời thoại')
        position_button.setPopupMode(QToolButton.InstantPopup)
        position_menu = QMenu(position_button); position_menu.setObjectName('videoEditMenu')
        def select_position(value):
            self._video_browser_preference = value
            self._ui_settings.setValue('rc256_dialogue_position', value)
            self._reflow_video_workspace()
        position_actions = {}
        for title, value in (('Bên trái (ưu tiên)', 'left'), ('Bên dưới', 'below'), ('Tự động theo chiều rộng', 'auto')):
            action = position_menu.addAction(title)
            action.setCheckable(True)
            action.triggered.connect(lambda checked=False, v=value: select_position(v))
            position_actions[value] = action
        position_menu.aboutToShow.connect(lambda: [a.setChecked(k == self._video_browser_preference) for k,a in position_actions.items()])
        position_button.setMenu(position_menu); panel_bar.addWidget(position_button)
        panel_bar.addStretch(1)
        layout.insertLayout(layout.indexOf(split), panel_bar)
        layout.addWidget(self.pro_timeline)
        toggle_timeline(self.timeline_toggle.isChecked(), persist=False)
        self.pro_timeline.canvas.seek.connect(self._video_seek_to)
        self.pro_timeline.canvas.track_action.connect(self._video_timeline_track_action)
        self.video_audio_output.mutedChanged.connect(lambda muted: self.pro_timeline.canvas.track_buttons[1].setIcon(studio_preview_icon('muted' if muted else 'volume')))
        self.video_cc_button.toggled.connect(lambda visible: self.pro_timeline.canvas.track_buttons[2].setStyleSheet('' if visible else 'QToolButton { background: #643d41; }'))
        self.pro_timeline.canvas.select.connect(self._video_context_cue_selected)
        self.pro_timeline.canvas.inspect_track.connect(self._video_inspect_track)
        self.pro_timeline.canvas.inspect_speech.connect(self._video_inspect_speech)
        self.pro_timeline.canvas.drag_finished.connect(self._timeline_drag_finished)
        self.pro_timeline.canvas.drag_preview.connect(self._timeline_drag_preview)
        self.pro_timeline.canvas.edit.connect(self._timeline_edit)
        self.pro_timeline.canvas.group_edit.connect(self._video_shift_selection)
        self.pro_timeline.inspect_cue.connect(self._video_focus_inspector)
        # Keep the browser and inspector in sync with the existing Timeline lock.
        original_edit_triggers = self.video_cues.editTriggers()
        def sync_manual_edit_lock(locked):
            self.video_cues.setEditTriggers(QAbstractItemView.NoEditTriggers if locked else original_edit_triggers)
            for field in (self.video_caption_edit, self.video_start, self.video_end):
                field.setReadOnly(locked)
            for button in (save_cue, apply_pos, safe_pos):
                button.setEnabled(not locked)
        self.pro_timeline.lock_action.toggled.connect(sync_manual_edit_lock)
        sync_manual_edit_lock(self.pro_timeline.canvas.locked)
        self.pro_timeline.undo.connect(lambda:self._timeline_replay(False))
        self.pro_timeline.redo.connect(lambda:self._timeline_replay(True))
        self.video_player.positionChanged.connect(self.pro_timeline.set_playback_position)
        self.video_player.durationChanged.connect(self._timeline_refresh)
        self.video_player.durationChanged.connect(self._video_duration_ready)
        self.video_player.seekableChanged.connect(lambda _: self._video_apply_pending_seek())
        self.video_player.mediaStatusChanged.connect(self._video_media_status)
        self.video_player.errorOccurred.connect(self._video_media_error)
        self._timeline_timer=QTimer(self); self._timeline_timer.setSingleShot(True); self._timeline_timer.setInterval(80); self._timeline_timer.timeout.connect(self._timeline_refresh)
        self._connect_timeline_updates()
        # Keep existing options accessible without consuming timeline space by default.
        opts = QGroupBox(w)
        settings_layout = QVBoxLayout(opts)
        settings_layout.setContentsMargins(8, 8, 8, 8)
        settings_layout.setSpacing(6)
        settings_layout.setAlignment(Qt.AlignTop)
        # Only the active page participates in layout geometry. Unlike a stacked
        # widget, hidden pages do not impose their minimum height on the timeline.
        workspace_tabs = QTabBar(opts)
        workspace_tabs.setExpanding(False)
        workspace_tabs.setUsesScrollButtons(False)
        workspace_tabs.setDrawBase(False)
        workspace_tabs.setDocumentMode(True)
        workspace_tabs.setStyleSheet("QTabBar::tab { min-height: 26px; padding: 4px 14px; margin: 0px 2px; }")
        workspace_tabs.setAccessibleName('Thiết lập video')
        self._video_workspace_tabs = workspace_tabs
        settings_layout.addWidget(workspace_tabs)
        workspace_tabs.setAccessibleName('Không gian xử lý video')
        settings_header = QHBoxLayout()
        settings_title = QLabel(''); settings_title.hide(); settings_header.addWidget(settings_title, 1)
        self._video_settings_title = settings_title
        settings_close = QToolButton(opts); settings_close.setText('Đóng'); settings_close.hide(); settings_header.addWidget(settings_close)
        settings_layout.addLayout(settings_header)
        workspace_pages = []
        def workspace_page(title):
            panel = QWidget(opts)
            form = QFormLayout(panel)
            form.setContentsMargins(6, 6, 6, 6)
            form.setSpacing(6)
            form.setRowWrapPolicy(QFormLayout.WrapLongRows)
            form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
            workspace_pages.append(panel)
            workspace_tabs.addTab(title)
            settings_layout.addWidget(panel)
            return form
        def select_workspace(index):
            for i, panel in enumerate(workspace_pages):
                panel.setVisible(i == index)
            if 0 <= index < workspace_tabs.count():
                settings_title.setText(workspace_tabs.tabText(index))
            opts.updateGeometry()
        workspace_page('Biên tập')
        options = workspace_page('Âm thanh')
        audio_options = options
        self.video_audio_mode = QComboBox()
        self.video_audio_mode.addItem('Thay âm thanh gốc bằng thuyết minh', 'replace')
        self.video_audio_mode.addItem('Trộn âm thanh gốc + thuyết minh', 'mix')
        self.video_audio_mode.addItem('Giữ nguyên âm thanh gốc', 'original')

        audio_basic = QGroupBox('Âm thanh đầu ra')
        audio_basic_layout = QGridLayout(audio_basic)
        audio_basic_layout.setContentsMargins(10, 8, 10, 8)
        audio_basic_layout.setHorizontalSpacing(12)
        audio_basic_layout.setVerticalSpacing(6)
        audio_basic_layout.setAlignment(Qt.AlignTop)
        audio_basic_layout.addWidget(QLabel('Chế độ âm thanh'), 0, 0)
        self.video_audio_mode.setMaximumWidth(480)
        audio_basic_layout.addWidget(self.video_audio_mode, 0, 1, 1, 3, Qt.AlignLeft)
        self.video_original_volume = QSpinBox()
        self.video_original_volume.setRange(0, 200)
        self.video_original_volume.setValue(100)
        self.video_original_volume.setSuffix('%')
        self.video_original_volume.setMinimumHeight(34); self.video_original_volume.setMinimumWidth(96)
        self.video_original_volume.setMaximumWidth(110)
        self.video_original_volume.setToolTip('Âm lượng âm thanh video gốc khi xuất, kể cả khi thiếu thuyết minh.')
        self.video_narration_volume = QSpinBox()
        self.video_narration_volume.setRange(0, 200)
        self.video_narration_volume.setValue(100)
        self.video_narration_volume.setSuffix('%')
        self.video_narration_volume.setMinimumHeight(34); self.video_narration_volume.setMinimumWidth(96)
        self.video_narration_volume.setMaximumWidth(110)
        self.video_narration_volume.setToolTip('Âm lượng track lồng tiếng khi xuất')
        self._mix_original_label = QLabel('Video gốc')
        self._mix_narration_label = QLabel('Lồng tiếng')

        volumes = QHBoxLayout()
        volumes.setContentsMargins(0, 0, 0, 0)
        volumes.addWidget(self._mix_original_label)
        volumes.addWidget(self.video_original_volume)
        volumes.addSpacing(12)
        volumes.addWidget(self._mix_narration_label)
        volumes.addWidget(self.video_narration_volume)
        volumes.addStretch(1)
        self._mix_volume_row = QWidget(); self._mix_volume_row.setLayout(volumes)
        audio_basic_layout.addWidget(self._mix_volume_row, 1, 0, 1, 4)
        audio_basic_layout.setColumnStretch(1, 1)
        audio_basic_layout.setColumnStretch(3, 1)

        self.video_pro_mix = StudioCheckBox('Bật Mixer Pro')
        self.video_pro_mix.setToolTip('Tùy chọn nâng cao cho chế độ trộn: ducking, LUFS, limiter, nhạc nền và Mute/Solo.')

        self.video_mix_panel = QGroupBox('Mixer Pro')
        self.video_mix_panel.setFlat(True)
        mix_panel = QVBoxLayout(self.video_mix_panel)
        mix_panel.setContentsMargins(0, 0, 0, 0)
        mix_panel.setSpacing(6)

        self.video_mix_music = QLineEdit(); self.video_mix_music.setPlaceholderText('Nhạc nền tùy chọn')
        music_row = QHBoxLayout()
        music_row.setContentsMargins(0, 0, 0, 0)
        music_row.addWidget(QLabel('Nhạc nền'))
        music_row.addWidget(self.video_mix_music, 1)
        music_browse = QPushButton('…'); music_browse.setFixedWidth(36)
        music_browse.clicked.connect(lambda: self._mix_browse(self.video_mix_music))
        music_row.addWidget(music_browse)
        self.video_mix_music_gain = QSpinBox(); self.video_mix_music_gain.setRange(0,200); self.video_mix_music_gain.setValue(15); self.video_mix_music_gain.setSuffix('%')
        self.video_mix_music_gain.setMinimumHeight(34); self.video_mix_music_gain.setMinimumWidth(96)
        self.video_mix_music_gain.setToolTip('Âm lượng nhạc nền khi dùng Mixer Pro')
        mix_panel.addLayout(music_row)
        self.video_mix_music_status = QLabel(); self.video_mix_music_status.setWordWrap(True)
        mix_panel.addWidget(self.video_mix_music_status)
        self.video_mix_music.textChanged.connect(self._refresh_video_mix_music)
        self._refresh_video_mix_music()

        mix_grid = QGridLayout()
        mix_grid.setContentsMargins(0, 0, 0, 0)
        mix_grid.setHorizontalSpacing(12)
        mix_grid.setVerticalSpacing(4)
        track_header = QLabel('Track'); track_header.setToolTip('Nguồn âm thanh áp dụng trong Mixer Pro')
        mix_grid.addWidget(track_header, 0, 0)
        mix_grid.addWidget(QLabel('Âm lượng'), 0, 1)
        mix_grid.addWidget(QLabel('Tắt'), 0, 2, alignment=Qt.AlignCenter)
        mix_grid.addWidget(QLabel('Solo'), 0, 3, alignment=Qt.AlignCenter)
        self.video_mix_tracks = {}
        for row, (key, title) in enumerate((('original_volume','Gốc'), ('narration_volume','Thuyết minh'), ('music_gain','Nhạc nền')), start=1):
            mute = StudioCheckBox(''); solo = StudioCheckBox('')
            mute.setAccessibleName(title + ' · Tắt tiếng'); solo.setAccessibleName(title + ' · Solo')
            mute.setFixedWidth(26); solo.setFixedWidth(26)
            self.video_mix_tracks[key] = (mute, solo)
            mix_grid.addWidget(QLabel(title), row, 0)
            mix_grid.addWidget(mute, row, 2, alignment=Qt.AlignCenter)
            mix_grid.addWidget(solo, row, 3, alignment=Qt.AlignCenter)
            for control in (mute, solo):
                control.setToolTip('Áp dụng khi nghe thử hoặc xuất bằng Mixer Pro; không đổi âm lượng đã đặt.')
        self._mix_basic_volumes = volumes
        self._mix_track_grid = mix_grid
        mix_grid.addWidget(self.video_mix_music_gain, 3, 1)
        mix_grid.setAlignment(Qt.AlignLeft)
        mix_panel.addLayout(mix_grid)
        mastering = QFormLayout()
        mastering.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.video_mix_duck = StudioCheckBox('Giảm nền khi có lời thoại'); self.video_mix_duck.setChecked(True)
        self.video_mix_normalize = StudioCheckBox('Chuẩn hóa -16 LUFS'); self.video_mix_normalize.setChecked(True)
        self.video_mix_duck.setToolTip("Giảm nền theo giọng lồng tiếng; giảm 20 ms, phục hồi 300 ms. Không tách giọng gốc.")
        self.video_mix_normalize.setToolTip("Mục tiêu -16 LUFS cho bản phối cuối; có thêm lượt phân tích âm lượng.")
        mastering.addRow(self.video_mix_duck); mastering.addRow(self.video_mix_normalize)
        self.video_mix_fade_in = QDoubleSpinBox(); self.video_mix_fade_out = QDoubleSpinBox()
        for control in (self.video_mix_fade_in, self.video_mix_fade_out):
            control.setMaximumWidth(120); control.setRange(0, 30); control.setDecimals(1); control.setSingleStep(.1); control.setSuffix(' s')
        self.video_mix_fade_in.setToolTip("Tăng dần âm lượng bản phối từ đầu. 0 = tắt.")
        self.video_mix_fade_out.setToolTip("Giảm dần âm lượng bản phối ở cuối. 0 = tắt.")
        mastering.addRow('Fade đầu', self.video_mix_fade_in); mastering.addRow('Fade cuối', self.video_mix_fade_out)
        mix_panel.addLayout(mastering)

        mix_actions = QHBoxLayout()
        mix_actions.setContentsMargins(0, 0, 0, 0)
        mix_actions.addStretch(1)
        self.video_mix_audition_btn = QPushButton('Nghe thử bản trộn')
        self.video_mix_audition_btn.setToolTip('Tạo video xem thử đồng bộ bằng cùng bộ trộn khi xuất; không phải trộn trực tiếp thời gian thực.')
        self.video_mix_audition_btn.clicked.connect(self._video_mix_audition)
        mix_actions.addWidget(self.video_mix_audition_btn)
        self.video_live_mix_btn=QPushButton('Trộn trực tiếp')
        self.video_live_mix_btn.setCheckable(True)
        self.video_live_mix_btn.setToolTip('Nghe gain/mute/solo, fade và ducking RMS gần đúng; dùng bản nghe thử để kiểm tra mastering đầy đủ.')
        from .live_mix import LiveMix
        self._live_mix=LiveMix(self,self.video_player,self.video_audio_output)
        self.video_live_mix_btn.toggled.connect(self._video_live_toggle)
        for control in (self.video_original_volume,self.video_narration_volume,self.video_mix_music_gain):control.valueChanged.connect(self._live_mix.sync)
        for m,s in self.video_mix_tracks.values():
            m.toggled.connect(self._live_mix.sync);s.toggled.connect(self._live_mix.sync)
        for control in (self.video_narration,self.video_mix_music):control.textChanged.connect(lambda *_:self.video_live_mix_btn.setChecked(False))
        self.video_player.sourceChanged.connect(lambda *_:self.video_live_mix_btn.setChecked(False))
        self.video_pro_mix.toggled.connect(lambda *_:self.video_live_mix_btn.setChecked(False))
        self.video_audio_mode.currentIndexChanged.connect(lambda *_:self.video_live_mix_btn.setChecked(False))
        mix_actions.addWidget(self.video_live_mix_btn)
        mix_panel.addLayout(mix_actions)

        self.video_audio_mode.currentIndexChanged.connect(self._update_video_mix_controls)
        self.video_pro_mix.toggled.connect(self._update_video_mix_controls)
        self._update_video_mix_controls()

        dub_group = QGroupBox('Lồng tiếng và đồng bộ')
        dub_group_layout = QGridLayout(dub_group)
        dub_group_layout.setContentsMargins(10, 8, 10, 8)
        dub_group_layout.setHorizontalSpacing(12)
        dub_group_layout.setVerticalSpacing(6)
        dub_group_layout.setAlignment(Qt.AlignTop)
        self.video_dub_voice = QComboBox()
        self.video_dub_voice.setMaximumWidth(320)
        self.video_dub_voice.addItem('Giọng mặc định', '')
        for voice in list_voices():
            try:
                name = voice['name']
                self.video_dub_voice.addItem(name, name)
            except (KeyError, TypeError): pass
        self.video_dub_rate = QDoubleSpinBox()
        self.video_dub_rate.setRange(0.6, 1.6)
        self.video_dub_rate.setSingleStep(0.05)
        self.video_dub_rate.setValue(1.0)
        self.video_dub_rate.setToolTip('Tốc độ lồng tiếng, 1.0 là tốc độ gốc')
        self.video_dub_alignment = QComboBox()
        self.video_dub_alignment.addItem('Thông minh · tự cân bằng câu dài (≤ 3×)', 'adaptive')
        self.video_dub_alignment.addItem('An toàn nghiêm ngặt (≤ 1.30×)', 'safe')
        self.video_dub_alignment.addItem('Tùy chỉnh giới hạn', 'custom')
        self.video_dub_alignment.addItem('Giọng tự nhiên · không chồng giọng', 'natural_no_overlap')
        self.video_dub_alignment.addItem('Tắt căn khớp (có thể chồng giọng)', 'off')
        self.video_dub_alignment.addItem('Ưu tiên timecode tuyệt đối (cảnh báo biến dạng)', 'strict')
        self.video_dub_alignment.setCurrentIndex(self.video_dub_alignment.findData('natural_no_overlap'))
        self.video_dub_alignment.setToolTip('Thông minh: rút khoảng lặng, thử phục hồi câu rồi tăng tốc từng câu tối đa 3× nếu cần (có thể giảm tự nhiên); tự cân bằng mốc audio tối đa ±350 ms khi quá giới hạn, không đổi phụ đề, không cắt lời. An toàn: ≤1.30×; Tùy chỉnh: giới hạn chọn; Giọng tự nhiên: giữ tốc độ, rút đệm số cuối câu khi cần, dời câu sau nếu vẫn thiếu khung, từ chối nếu vượt cuối video; Tắt: giữ tốc độ, có thể chồng giọng; Timecode tuyệt đối: tăng tốc theo từng mốc, có thể giảm tự nhiên.')
        self.video_dub_fit_limit = QDoubleSpinBox()
        self.video_dub_fit_limit.setRange(1.0, 4.0)
        self.video_dub_fit_limit.setValue(1.50)
        self.video_dub_fit_limit.setSingleStep(0.05)
        self.video_dub_fit_limit.setSuffix('×')
        self.video_dub_fit_limit.setToolTip('Chỉ áp dụng ở chế độ Tùy chỉnh.')
        self.video_dub_fit_limit.setEnabled(False)
        self.video_dub_alignment.currentIndexChanged.connect(lambda: self._refresh_dub_limit())
        self.video_dub_limit_label=QLabel('Giới hạn')
        self._refresh_dub_limit()
        self.video_dub_rate.setMaximumWidth(120)
        self.video_dub_fit_limit.setMaximumWidth(120)
        voice_fields = QWidget()
        voice_form = QFormLayout(voice_fields)
        voice_form.setContentsMargins(0, 0, 0, 0); voice_form.setSpacing(5)
        voice_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        voice_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.video_dub_use_cast = StudioCheckBox('Sử dụng giọng phân vai')
        self.video_dub_use_cast.setChecked(self._ui_settings.value('dub_use_cast_voices', True, type=bool))
        self.video_dub_use_cast.setToolTip('Bật: dùng giọng đã gán cho nhân vật. Tắt: dùng duy nhất Giọng đọc cho mọi câu, không xóa phân vai.')
        self.video_dub_use_cast.toggled.connect(lambda checked: self._ui_settings.setValue('dub_use_cast_voices', checked))
        voice_form.addRow(self.video_dub_use_cast)
        voice_form.addRow('Giọng đọc', self.video_dub_voice)
        voice_form.addRow('Tốc độ', self.video_dub_rate)
        dub_group_layout.addWidget(voice_fields, 0, 0, 1, 6)
        fit_row = QHBoxLayout()
        self.video_dub_alignment.setMaximumWidth(420)
        fit_row.addWidget(self.video_dub_alignment)
        fit_row.addWidget(self.video_dub_limit_label)
        fit_row.addWidget(self.video_dub_fit_limit)
        fit_row.addStretch(1)
        dub_group_layout.addWidget(QLabel('Căn khớp timecode'), 1, 0, 1, 6)
        dub_group_layout.addLayout(fit_row, 2, 0, 1, 6)
        self.video_dub_btn = QPushButton('🎙 Tạo lồng tiếng từ phụ đề')
        self.video_dub_btn.clicked.connect(lambda: self._video_generate_dubbing())
        self.video_dub_review_btn=QPushButton('Kiểm tra thời lượng TTS'); self.video_dub_review_btn.setProperty('studioRole', 'secondary')
        self.video_dub_review_btn.clicked.connect(lambda: self._video_generate_dubbing(review_only=True))
        dub_group_layout.addWidget(self.video_dub_review_btn, 4, 0, 1, 3)
        dub_group_layout.addWidget(self.video_dub_btn, 4, 3, 1, 3)
        self.video_dub_quality = StudioCheckBox('Đối chứng nội dung TTS bằng Whisper')
        self.video_dub_quality.setToolTip('Nhận dạng lại tiếng Việt trước căn khớp. Khi xuất, dừng nếu có câu cần rà soát; sai khác ASR không chứng minh lỗi TTS. Tắt để xuất sau khi đã nghe kiểm tra.')
        dub_group_layout.addWidget(self.video_dub_quality, 3, 0, 1, 3)
        self.video_dub_pronunciation = StudioCheckBox('Cách đọc tiếng Việt')
        self.video_dub_pronunciation.setToolTip('Chuẩn hóa ngày, giờ và đơn vị rõ nghĩa khi tạo giọng; không sửa phụ đề gốc.')
        dub_group_layout.addWidget(self.video_dub_pronunciation, 3, 3, 1, 3)
        self._audio_columns = _WorkspaceColumns(audio_basic, dub_group, compact=True)
        options.addRow(self._audio_columns)
        audio_basic_layout.addWidget(self.video_pro_mix, 2, 0, 1, 4)
        audio_basic_layout.addWidget(self.video_mix_panel, 3, 0, 1, 4)
        audio_basic_layout.setRowStretch(4, 1)
        self.video_mix_panel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        self.video_pro_mix.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.video_burn = StudioCheckBox('Ghi cứng phụ đề')
        self.video_burn.setChecked(True)
        self.video_burn.setToolTip('Bỏ chọn: không ghi cứng và không nhúng track phụ đề vào MP4.\nCác track phụ đề có sẵn trong video nguồn cũng không được sao chép.')
        self.video_source_hardsub = StudioCheckBox('Nguồn có phụ đề cứng')
        self.video_source_hardsub.setToolTip('Không thể loại bỏ chữ đã ghi cứng bằng cách tắt track phụ đề.')
        logging.info("Startup: video subtitle workspace")
        subtitle_basic = QGroupBox('Thiết lập cơ bản')
        subtitle_basic_layout = QVBoxLayout(subtitle_basic)
        subtitle_basic_layout.setContentsMargins(10, 8, 10, 8)
        subtitle_basic_layout.setSpacing(4)
        basic_row = QHBoxLayout()
        basic_row.setSpacing(12)
        basic_row.addWidget(self.video_burn)
        basic_row.addStretch(1)
        subtitle_basic_layout.addLayout(basic_row)
        subtitle_basic_layout.addWidget(self.video_source_hardsub)
        subtitle_basic.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        self.video_font = QSpinBox(); self.video_font.setRange(16,120); self.video_font.setValue(54)
        self.video_color = QLineEdit('#FFFFFF'); self.video_color.setMaximumWidth(110)
        self.video_font_name = _BoundedFontCombo()
        self.video_font_name.setCurrentFont(QFont('Arial'))
        self.video_font_name.setToolTip('Chọn font chữ đã cài đặt trên hệ thống.')
        self.video_palette = QComboBox()
        self.video_palette.setMaximumWidth(140)
        for name, value in [('Trắng', '#FFFFFF'), ('Vàng', '#FFD700'), ('Xanh dương', '#38BDF8'), ('Hồng', '#F472B6'), ('Xanh lá', '#4ADE80'), ('Đỏ', '#FB7185')]:
            self.video_palette.addItem(name, value)
        self.video_palette.currentIndexChanged.connect(lambda _: self._video_set_palette())
        def color_picker(field, default):
            button = QPushButton('Chọn…')
            button.setToolTip('Chọn màu hoặc nhập mã #RRGGBB; mã sai trở về màu mặc định.')
            def sync(value):
                valid = caption_color(value, default)
                pixmap = QPixmap(16, 16); pixmap.fill(QColor(valid))
                button.setIcon(QIcon(pixmap))
            def choose():
                selected = QColorDialog.getColor(QColor(caption_color(field.text(), default)), self, 'Chọn màu phụ đề')
                if selected.isValid(): field.setText(selected.name().upper())
            field.textChanged.connect(sync)
            field.editingFinished.connect(lambda: field.setText(caption_color(field.text(), default)))
            button.clicked.connect(choose)
            sync(field.text())
            return button
        pick = color_picker(self.video_color, '#FFFFFF')
        typography = QGroupBox('Chữ và bố cục dòng')
        self._subtitle_style_group = typography
        typography_layout = QFormLayout(typography)
        typography_layout.setContentsMargins(10, 8, 10, 8)
        typography_layout.setHorizontalSpacing(10)
        typography_layout.setVerticalSpacing(5)
        typography_layout.setRowWrapPolicy(QFormLayout.WrapLongRows)
        typography_layout.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        typography_layout.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
        typography_layout.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        def compact_row(*controls):
            row = QWidget()
            box = QHBoxLayout(row)
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(6)
            box.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            for control in controls:
                box.addWidget(control)
            row.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
            return row
        self.video_font_name.setMinimumWidth(100)
        self.video_font_name.setMaximumWidth(240)
        self.video_font_name.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.video_font.setFixedWidth(86)
        typography_layout.addRow('Font chữ', self.video_font_name)
        typography_layout.addRow('Cỡ chữ', self.video_font)
        self.video_portrait_auto_fit = StudioCheckBox('Tự thu nhỏ chữ ngang trên video dọc')
        self.video_portrait_auto_fit.setChecked(self._ui_settings.value('rc786_portrait_auto_fit', True, type=bool))
        self.video_portrait_auto_fit.setToolTip('Tắt để giữ cỡ chữ đã chọn; phụ đề dài có thể vượt vùng an toàn.')
        typography_layout.addRow(self.video_portrait_auto_fit)
        self.video_portrait_safe = QComboBox()
        for label,key in [('Video ngắn · chừa nút tương tác','social'),('Cân bằng · viền đều','balanced'),('Rộng · gần toàn khung','wide')]:
            self.video_portrait_safe.addItem(label,key)
        self.video_portrait_safe.setCurrentIndex(max(0,self.video_portrait_safe.findData(self._ui_settings.value('rc786_portrait_safe','social'))))
        typography_layout.addRow('Vùng chữ video dọc',self.video_portrait_safe)
        def update_portrait_preferences(*_):
            preset = self.video_portrait_safe.currentData()
            self._ui_settings.setValue('rc786_portrait_safe',preset)
            self._ui_settings.setValue('rc786_portrait_auto_fit',self.video_portrait_auto_fit.isChecked())
            self.video_widget._portrait_safe_preset = preset
            self.video_widget.viewport().update()
            self._video_update_style_preview()
        self.video_widget._portrait_safe_preset = self.video_portrait_safe.currentData()
        self.video_portrait_safe.currentIndexChanged.connect(update_portrait_preferences)
        self.video_portrait_auto_fit.toggled.connect(update_portrait_preferences)

        self.video_palette.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.video_color.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        pick.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        typography_layout.addRow('Màu mẫu', self.video_palette)
        typography_layout.addRow('Màu chữ', compact_row(self.video_color, pick))
        self.video_wrap_mode = QComboBox()
        self.video_wrap_mode.addItem('Tự động thông minh', 'smart')
        self.video_wrap_mode.addItem('Giữ nguyên dòng', 'keep')
        self.video_wrap_mode.addItem('Ưu tiên một dòng', 'one')
        self.video_wrap_mode.addItem('Ưu tiên 2 dòng', 'balance2')
        self.video_wrap_mode.addItem('Ưu tiên 3 dòng', 'balance3')
        self.video_wrap_mode.addItem('Chữ dọc · từ trên xuống dưới', 'vertical')
        self.video_wrap_mode.setToolTip('Chữ dọc tự giữ nguyên từ tiếng Việt, xếp chữ Hán theo ký tự từ trên xuống dưới, dùng cho mọi tỷ lệ video. ASS và video ghi cứng giữ bố cục; SRT/VTT/LRC giữ văn bản gốc.')
        self.video_wrap_limit = QSpinBox(); self.video_wrap_limit.setRange(35, 100); self.video_wrap_limit.setValue(85)
        self.video_wrap_limit.setSuffix('%')
        self.video_wrap_limit.setToolTip('Chiều rộng tối đa theo phần trăm khung video; chữ dọc dùng để ước tính vừa khung.')
        self.video_wrap_lines = QSpinBox(); self.video_wrap_lines.setRange(1, 4); self.video_wrap_lines.setValue(2)
        self.video_wrap_lines.setToolTip('Số dòng tối đa cho chế độ tự động.')
        self.video_wrap_punctuation = StudioCheckBox('Ưu tiên ngắt ở dấu câu')
        self.video_wrap_punctuation.setChecked(True)
        typography_layout.addRow('Kiểu trình bày', self.video_wrap_mode)
        typography_layout.addRow('Rộng vùng chữ', self.video_wrap_limit)
        typography_layout.addRow('Tối đa số dòng', self.video_wrap_lines)
        typography_layout.addRow(self.video_wrap_punctuation)
        self.video_vertical_unit = QComboBox()
        for label, value in [('Tự động · từ Việt / chữ Hán', 'auto'), ('Theo từ (khoảng trắng)', 'word'), ('Theo ký tự', 'character')]:
            self.video_vertical_unit.addItem(label, value)
        typography_layout.addRow('Đơn vị chữ dọc', self.video_vertical_unit)
        self.video_vertical_columns = QComboBox()
        for label, value in [('Một cột', 1), ('Tự động · tối đa 2 cột', 2), ('Tự động · tối đa 3 cột', 3)]:
            self.video_vertical_columns.addItem(label, value)
        self.video_vertical_columns.setCurrentIndex(2)
        self.video_vertical_rows = QSpinBox(); self.video_vertical_rows.setRange(4, 40); self.video_vertical_rows.setValue(12)
        self.video_vertical_rows.setToolTip('Số đơn vị chữ mục tiêu mỗi cột; phần mềm giảm ngưỡng theo cỡ chữ. Không cắt bỏ chữ.')
        self.video_vertical_direction = QComboBox()
        self.video_vertical_direction.addItem('Phải sang trái', 'rtl')
        self.video_vertical_direction.addItem('Trái sang phải', 'ltr')
        self.video_vertical_gap = QSpinBox(); self.video_vertical_gap.setRange(-50, 100); self.video_vertical_gap.setValue(0); self.video_vertical_gap.setSuffix('%')
        self.video_vertical_gap.setToolTip('Giá trị âm giảm theo tỷ lệ bước cột; giảm quá mức có thể chạm chữ.')
        for label, widget in [('Số cột', self.video_vertical_columns), ('Đơn vị/cột', self.video_vertical_rows),
                              ('Thứ tự đọc', self.video_vertical_direction)]:
            typography_layout.addRow(label, widget)
        self.video_vertical_align = QComboBox()
        for label, value in [('Căn đầu cột', 'top'), ('Căn giữa cột', 'middle'), ('Căn cuối cột', 'bottom')]:
            self.video_vertical_align.addItem(label, value)
        self.video_vertical_align.setCurrentIndex(1)
        self.video_vertical_align.setToolTip('Căn các cột dài ngắn khác nhau theo cùng một mép hoặc tâm.')
        typography_layout.addRow('Căn cột', self.video_vertical_align)
        self.video_vertical_row_gap = QSpinBox(); self.video_vertical_row_gap.setRange(-70, 100); self.video_vertical_row_gap.setValue(-30); self.video_vertical_row_gap.setSuffix('%')
        self.video_vertical_row_gap.setToolTip('Giá trị âm thu gần các hàng; 0% giữ bố cục cũ. Giảm quá mức có thể chạm chữ.')
        self.video_vertical_row_gap.setFixedWidth(86)
        self.video_vertical_gap.setFixedWidth(86)
        vertical_column_label = QLabel('Cột')
        vertical_row_label = QLabel('Hàng')
        vertical_spacing_row = compact_row(vertical_row_label, self.video_vertical_row_gap,
                                           vertical_column_label, self.video_vertical_gap)
        typography_layout.addRow('Khoảng cách', vertical_spacing_row)
        self.video_vertical_break = QComboBox()
        self.video_vertical_break.addItem('Cân bằng', 'balanced')
        self.video_vertical_break.addItem('Ưu tiên dấu câu', 'punctuation')
        typography_layout.addRow('Ngắt cột', self.video_vertical_break)
        self.video_vertical_fit = StudioCheckBox('Tự giảm cỡ chữ khi vượt vùng chữ')
        self.video_vertical_fit.setChecked(True)
        self.video_vertical_height = QSpinBox(); self.video_vertical_height.setRange(30, 100); self.video_vertical_height.setValue(88); self.video_vertical_height.setSuffix('%')
        self.video_vertical_height.setToolTip('Chiều cao tối đa ước tính của khối chữ theo khung ASS; không thay đổi tọa độ.')
        typography_layout.addRow(self.video_vertical_fit)
        typography_layout.addRow('Chiều cao vùng chữ', self.video_vertical_height)
        self.video_vertical_fit.setToolTip('Tự chia cột, vừa vùng chữ; không đổi nội dung hoặc tọa độ. Karaoke chữ dọc chưa hỗ trợ.')
        self.video_vertical_summary = QLabel('Chưa chọn câu phụ đề')
        self.video_vertical_summary.setWordWrap(False)
        self.video_vertical_summary.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        typography_layout.addRow(self.video_vertical_summary)
        self.video_outline = QSpinBox(); self.video_outline.setRange(0,10); self.video_outline.setValue(3)
        self.video_shadow = QSpinBox(); self.video_shadow.setRange(0,10); self.video_shadow.setValue(1)
        self.video_outline_color = QLineEdit('#000000'); self.video_outline_color.setMaximumWidth(105)
        self.video_outline_color.setToolTip('Màu viền chữ (HEX)')
        self.video_outline.setToolTip('Độ dày viền chữ')
        self.video_shadow.setToolTip('Độ dày bóng chữ')
        self.video_karaoke = StudioCheckBox('Karaoke theo từng từ')
        self.video_karaoke_effect = QComboBox()
        self.video_karaoke_effect.addItem('Tô từng từ', 'step')
        self.video_karaoke_effect.setToolTip('Karaoke ước tính theo trọng số từ như ASS; để chính xác cần thời gian từng từ từ ASR.')
        self.video_karaoke_effect.addItem('Quét màu', 'sweep')
        from .caption_motion import MOTIONS
        from .caption_surface import SURFACES
        self.video_surface = QComboBox()
        for key, (label, hint) in SURFACES.items():
            self.video_surface.addItem(label, key)
            self.video_surface.setItemData(self.video_surface.count()-1, hint, Qt.ToolTipRole)
        self.video_surface.setToolTip("Bề mặt chữ độc lập với chuyển động.")
        self.video_surface_color = QLineEdit("#55CCFF"); self.video_surface_color.setMaximumWidth(110)
        self.video_surface_color.setToolTip("Màu ánh sáng hoặc chiều sâu (HEX).")
        self.video_surface_color.setEnabled(False)
        self.video_surface.currentIndexChanged.connect(lambda: self.video_surface_color.setEnabled(self.video_surface.currentData() in ("neon", "depth", "halo")))
        self.video_motion = QComboBox()
        for key, (label, _) in MOTIONS.items(): self.video_motion.addItem(label, key)
        self.video_motion.setToolTip('Chuyển động nhiều giai đoạn, tự bỏ qua câu dưới 300 ms.')
        self.video_motion_strength = QSpinBox(); self.video_motion_strength.setRange(0,100); self.video_motion_strength.setValue(100); self.video_motion_strength.setSuffix('%')
        self.video_motion_strength.setToolTip('Mức độ chuyển động và độ mờ.')
        self.video_motion_strength.setEnabled(False)
        self.video_motion.currentIndexChanged.connect(lambda: self.video_motion_strength.setEnabled(self.video_motion.currentData() != "none"))
        self.video_highlight = QLineEdit('#FFD700'); self.video_highlight.setMaximumWidth(110)
        for control in (self.video_outline, self.video_shadow):
            control.setFixedWidth(82)
        effects = QGroupBox('Viền, bóng và hiệu ứng')
        self._subtitle_effects_group = effects
        effects_layout = QFormLayout(effects)
        effects_layout.setContentsMargins(10, 8, 10, 8)
        effects_layout.setSpacing(5)
        effects_layout.setRowWrapPolicy(QFormLayout.WrapLongRows)
        effects_layout.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        effects_layout.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
        effects_layout.addRow('Viền', self.video_outline)
        effects_layout.addRow('Màu viền', compact_row(self.video_outline_color, color_picker(self.video_outline_color, '#000000')))
        effects_layout.addRow('Bóng', compact_row(self.video_shadow))
        karaoke_color = compact_row(self.video_highlight, color_picker(self.video_highlight, '#FFD700'))
        self._subtitle_karaoke_color = karaoke_color
        effects_layout.addRow('Bề mặt', self.video_surface)
        surface_color_row = compact_row(self.video_surface_color, color_picker(self.video_surface_color, '#55CCFF'))
        effects_layout.addRow('Màu hiệu ứng', surface_color_row)
        effects_layout.addRow('Chuyển động', self.video_motion)
        effects_layout.addRow('Cường độ', self.video_motion_strength)
        effects_layout.addRow(self.video_karaoke)
        effects_layout.addRow(self.video_karaoke_effect)
        self.video_karaoke_effect.setVisible(self.video_karaoke.isChecked())
        effects_layout.addRow('Màu karaoke', karaoke_color)
        def refresh_effect_rows(*_):
            effects_layout.setRowVisible(surface_color_row, self.video_surface.currentData() in ('neon', 'depth', 'halo'))
            effects_layout.setRowVisible(self.video_motion_strength, self.video_motion.currentData() != 'none')
            effects_layout.setRowVisible(karaoke_color, self.video_karaoke.isChecked() and self.video_wrap_mode.currentData() != 'vertical')
            effects_layout.setRowVisible(self.video_karaoke_effect, self.video_karaoke.isChecked() and self.video_wrap_mode.currentData() != 'vertical')
        self.video_surface.currentIndexChanged.connect(refresh_effect_rows)
        self.video_motion.currentIndexChanged.connect(refresh_effect_rows)
        self.video_karaoke.toggled.connect(refresh_effect_rows)
        def refresh_vertical_rows(*_):
            vertical = self.video_wrap_mode.currentData() == 'vertical'
            for widget in (self.video_wrap_lines, self.video_wrap_punctuation):
                typography_layout.setRowVisible(widget, not vertical)
            for widget in (self.video_vertical_unit, self.video_vertical_columns, self.video_vertical_rows, self.video_vertical_direction, vertical_spacing_row, self.video_vertical_align, self.video_vertical_break, self.video_vertical_fit, self.video_vertical_height):
                typography_layout.setRowVisible(widget, vertical)
            typography_layout.setRowVisible(self.video_portrait_auto_fit, not vertical)
            typography_layout.setRowVisible(self.video_portrait_safe, not vertical)
            multi = vertical and self.video_vertical_columns.currentData() > 1
            for widget in (self.video_vertical_direction, self.video_vertical_align, self.video_vertical_break, self.video_vertical_rows):
                typography_layout.setRowVisible(widget, multi)
            vertical_column_label.setVisible(multi)
            self.video_vertical_gap.setVisible(multi)
            self.video_karaoke.setEnabled(not vertical)
            typography_layout.setRowVisible(self.video_vertical_summary, vertical)
            refresh_effect_rows()
        self.video_wrap_mode.currentIndexChanged.connect(refresh_vertical_rows)
        self.video_vertical_columns.currentIndexChanged.connect(refresh_vertical_rows)
        refresh_vertical_rows()
        self._subtitle_columns = _WorkspaceColumns(typography, effects, compact=True)
        subtitle_layout.addWidget(self._subtitle_columns)
        subtitle_layout.addWidget(subtitle_basic)
        subtitle_layout.addStretch(1)
        logging.info("Startup: video subtitle workspace ready")
        for signal in (self.video_font.valueChanged, self.video_font_name.currentFontChanged,
                       self.video_color.textChanged, self.video_outline_color.textChanged,
                       self.video_outline.valueChanged, self.video_shadow.valueChanged,
                       self.video_caption_edit.textChanged, self.video_karaoke.toggled,
                       self.video_highlight.textChanged, self.video_karaoke_effect.currentIndexChanged,
                       self.video_surface.currentIndexChanged, self.video_surface_color.textChanged,
                       self.video_motion.currentIndexChanged, self.video_motion_strength.valueChanged,
                       self.video_wrap_mode.currentIndexChanged, self.video_wrap_limit.valueChanged,
                       self.video_wrap_lines.valueChanged, self.video_wrap_punctuation.toggled,
                       self.video_vertical_unit.currentIndexChanged, self.video_vertical_columns.currentIndexChanged, self.video_vertical_rows.valueChanged,
                       self.video_vertical_direction.currentIndexChanged, self.video_vertical_gap.valueChanged,
                       self.video_vertical_align.currentIndexChanged, self.video_vertical_row_gap.valueChanged, self.video_vertical_break.currentIndexChanged, self.video_vertical_fit.toggled, self.video_vertical_height.valueChanged):
            signal.connect(self._video_update_style_preview)
        self.video_x.valueChanged.connect(self._video_update_style_preview)
        self.video_y.valueChanged.connect(self._video_update_style_preview)
        self.video_karaoke.setToolTip('Karaoke cơ bản tô từng từ theo thời lượng ước tính. Hiệu ứng được bảo toàn tốt nhất với ASS hoặc ghi cứng.')
        # Audio controls are shown via a single long disclosure button below the editor.
        export_group = QWidget(w)
        export_outer = QVBoxLayout(export_group)
        export_outer.setContentsMargins(0, 0, 0, 0)
        export_outer.setSpacing(6)
        frame_group = QGroupBox('Khung hình và bố cục')
        output_group = QGroupBox('Đầu ra và tự động hóa')
        export_layout = QFormLayout(frame_group)
        output_layout = QFormLayout(output_group)
        output_layout.setContentsMargins(10, 8, 10, 8)
        output_layout.setSpacing(6)
        export_layout.setContentsMargins(10, 8, 10, 8)
        export_layout.setSpacing(6)
        self.video_output_frame = QComboBox()
        for label, value in [('Giữ kích thước nguồn', None), ('Dọc 9:16 · 720 × 1280', (720,1280)), ('Dọc 9:16 · 1080 × 1920', (1080,1920))]:
            self.video_output_frame.addItem(label,value)
        self.video_frame_fit = QComboBox()
        from .output_frame import FRAME_FIT_CHOICES
        for label, value in FRAME_FIT_CHOICES:
            self.video_frame_fit.addItem(label, value)
        self.video_frame_fit.setToolTip('Vị trí cắt: 0% là trái/trên, 100% là phải/dưới. Xem mẫu trước khi xuất.')
        export_layout.addRow('Khung xuất:',self.video_output_frame)
        export_layout.addRow('Cách đặt hình:',self.video_frame_fit)
        frame_layout_button=QPushButton('Xem bố cục khung hình')
        frame_layout_button.clicked.connect(self._video_show_output_layout)
        export_layout.addRow(_CompactCommandBar(frame_layout_button))
        self.video_frame_fit.setEnabled(False)
        self.video_output_frame.currentIndexChanged.connect(lambda: self.video_frame_fit.setEnabled(self.video_output_frame.currentData() is not None))
        self.video_output_frame.currentIndexChanged.connect(self._video_sync_output_preview)
        self.video_frame_fit.currentIndexChanged.connect(self._video_sync_output_preview)
        self.video_output = QLineEdit()
        self.video_output.setPlaceholderText("Tự đặt tên khi để trống")
        output_layout.addRow('File xuất:', self._video_path_row(self.video_output, 'save'))
        from .production_presets import load_production_preset
        self._video_auto_options = None
        self._video_auto_source_signature = None
        saved_production = load_production_preset('video')
        self.video_auto_summary = QLabel('Có mẫu cấu hình đã lưu · xác nhận trước khi chạy.' if saved_production else 'Quy trình tự động: chưa cấu hình · khi chạy sẽ hỏi cấu hình.')
        self.video_auto_summary.setWordWrap(True)
        self.video_auto_summary.setObjectName('videoAutoSummary')
        self.video_source.textChanged.connect(self._video_refresh_production_summary)
        auto_settings_button = QPushButton('Tùy chọn xử lý tự động…')
        auto_settings_button.setToolTip('Ghi nhớ mẫu cấu hình qua lần mở ứng dụng. Vùng xóa chữ cần xác nhận lại theo nguồn.')
        auto_settings_button.setProperty('studioRole', 'secondary')
        auto_settings_button.clicked.connect(self._video_configure_production)
        output_layout.addRow(_CompactCommandBar(auto_settings_button))
        output_layout.addRow(self.video_auto_summary)
        production_button = QPushButton('Xử lý tự động'); production_button.clicked.connect(self._video_start_production)
        export_button = QPushButton('Xuất video'); export_button.setObjectName('videoExportPrimary')
        export_button.clicked.connect(self._video_render)
        sample_button = QPushButton("Xem khung xuất 20s"); sample_button.clicked.connect(lambda: self._video_render(preview=True))
        export_outer.addWidget(_WorkspaceColumns(frame_group, output_group, compact=True))
        export_outer.addWidget(_CompactCommandBar(production_button, sample_button, export_button))
        export_toggle = QToolButton(w)
        export_toggle.setText('Xuất file')
        export_toggle.setCheckable(True)
        export_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        export_toggle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        export_toggle.setMinimumHeight(31)
        export_toggle.setProperty('studioRole', 'secondary')
        self._video_export_toggle = export_toggle
        def toggle_export(opened, persist=True):
            export_group.setVisible(opened)
            export_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)
            if persist: self._ui_settings.setValue('export_panel_open', opened)
        export_toggle.toggled.connect(toggle_export)
        export_open = panel_open('export_panel_open', False)
        export_toggle.setChecked(export_open)
        toggle_export(export_open, persist=False)

        options_toggle=QToolButton(w); options_toggle.setText('Âm thanh'); options_toggle.setCheckable(True)
        self._video_options_toggle = options_toggle
        options_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        options_toggle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        options_toggle.setMinimumHeight(31)
        options_toggle.setProperty('studioRole', 'secondary')
        options_toggle.setArrowType(Qt.RightArrow)
        options_toggle.setChecked(False)
        def toggle_design(opened, persist=True):
            opts.setVisible(opened)
            options_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)
            if persist:
                self._ui_settings.setValue('audio_panel_open', opened)
        opts.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        options_toggle.toggled.connect(toggle_design)
        settings_close.hide()
        settings_title.hide()
        workspace_tabs.hide()
        # Keep only the audio page visible inside the collapsible section.
        for i, panel in enumerate(workspace_pages):
            panel.setVisible(i == 1)
        editor_surface = QWidget(w)
        editor_layout = QVBoxLayout(editor_surface)
        editor_layout.setContentsMargins(0, 0, 0, 0); editor_layout.setSpacing(6)
        layout.removeItem(panel_bar); editor_layout.addLayout(panel_bar)
        layout.removeWidget(split); editor_layout.addWidget(split, 1)
        if layout.indexOf(editor) >= 0:
            layout.removeWidget(editor); editor_layout.addWidget(editor)
        layout.removeWidget(self.pro_timeline); editor_layout.addWidget(self.pro_timeline)
        # Explicit ownership and order: never use indexOf(opts) before insertion.
        self.video_status = QLabel('FFmpeg: ' + ('Đã phát hiện' if ffmpeg_available() else 'Chưa tìm thấy trong PATH'))
        self.video_status.setWordWrap(True)
        self.video_status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        editor_layout.addWidget(self.video_status)
        layout.addWidget(editor_surface, 1)
        layout.addWidget(options_toggle)
        layout.addWidget(opts)
        layout.addWidget(export_toggle)
        layout.addWidget(export_group)
        self._video_workspace_layout = editor_layout
        self._video_editor_surface = editor_surface
        self._show_video_workspace = lambda index=0: options_toggle.setChecked(True) if index == 1 else None
        opened = panel_open('audio_panel_open', False)
        options_toggle.setChecked(opened)
        toggle_design(opened, persist=False)
        editor_surface.setVisible(True)
        editor.setVisible(self.video_browser_toggle.isChecked())
        inspector_box.setVisible(self.video_inspector_toggle.isChecked())
        self.pro_timeline.setVisible(self.timeline_toggle.isChecked())
        return w

    def _video_split_key(self):
        if self._video_workspace_wide:
            return 'rc257_split_left'
        return 'rc257_split_below_vertical' if self._video_editor_split.orientation() == Qt.Vertical else 'rc257_split_below_horizontal'

    def _save_video_split_sizes(self, *_):
        sizes = self._video_editor_split.sizes()
        from .composer_layout_state import valid_splitter_sizes
        if valid_splitter_sizes(sizes, 3 if self._video_workspace_wide else 2, 32768):
            self._ui_settings.setValue(self._video_split_key(), ','.join(map(str, sizes)))

    def _restore_video_split_sizes(self, defaults):
        from .workspace_core import workspace_split_sizes
        sizes = workspace_split_sizes('' if os.getenv('VNVOICE_SAFE_START') == '1' else self._ui_settings.value(self._video_split_key(), ''), defaults)
        self._video_editor_split.setSizes(sizes)

    def _reflow_video_workspace(self):
        """Move the existing browser, never duplicate the authoritative table."""
        split = self._video_editor_split
        editor = self._video_browser_panel
        layout = self._video_workspace_layout
        from .workspace_core import dialogue_browser_left
        page = layout.parentWidget()
        ancestor = page.parentWidget()
        while ancestor is not None and not isinstance(ancestor, QScrollArea):
            ancestor = ancestor.parentWidget()
        available = ancestor.viewport().width() if ancestor is not None and ancestor.isVisible() else max(0, self.width() - (self.nav.width() if hasattr(self, 'nav') else 150) - 24)
        wide = dialogue_browser_left(available, self._video_browser_preference, bool(getattr(self, '_video_workspace_wide', False)))
        orientation = Qt.Vertical if available < (820 if split.orientation() == Qt.Vertical else 720) and not wide else Qt.Horizontal
        if getattr(self, '_video_workspace_wide', None) == wide and split.orientation() == orientation:
            return
        self._video_workspace_wide = wide
        split.setOrientation(orientation)
        self._video_inspector_panel.setMaximumWidth(420 if orientation == Qt.Horizontal else 16777215)
        visible = self.video_browser_toggle.isChecked()
        if wide:
            editor.setMaximumHeight(16777215)
            editor.setMaximumWidth(560)
            editor.setMinimumWidth(230)
            self.video_cues.horizontalHeader().setSectionResizeMode(2, QHeaderView.Interactive)
            self.video_cues.setColumnWidth(2, max(180, self.video_cues.fontMetrics().horizontalAdvance("Nội dung phụ đề") + 24))
            split.insertWidget(0, editor)
            split.setStretchFactor(0, 2); split.setStretchFactor(1, 5); split.setStretchFactor(2, 2)
            self._restore_video_split_sizes([380, 650, 300])
        else:
            editor.setParent(layout.parentWidget())
            editor.setMinimumWidth(0)
            self.video_cues.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
            editor.setMaximumWidth(16777215); editor.setMaximumHeight(260)
            layout.insertWidget(layout.indexOf(split)+1, editor)
            split.setStretchFactor(0, 5); split.setStretchFactor(1, 2)
            self._restore_video_split_sizes([760, 300])
        editor.setVisible(visible)
        if ancestor is not None:
            ancestor.horizontalScrollBar().setValue(0)

    def _video_listen_selected(self):
        from .cue_audition import CueAudition
        try:
            row = self._video_selected_row()
            source = getattr(self, '_video_loaded_path', None)
            if (row < 0 or not source or not Path(source).is_file()
                    or Path(self.video_source.text().strip()).resolve() != Path(source).resolve()):
                raise ValueError('Chọn một câu trên Timeline và mở đúng video nguồn.')
            cue = self._video_collect_cues()[row]
            if cue.start_ms < 0 or cue.end_ms <= cue.start_ms:
                raise ValueError('Timecode của câu không hợp lệ.')
        except (ValueError, IndexError) as exc:
            QMessageBox.warning(self, 'Nghe câu gốc', str(exc)); return
        self._video_listen_interval(source, cue.start_ms, cue.end_ms, cue.text)

    def _video_listen_interval(self, source, start, end, text=''):
        from .cue_audition import CueAudition
        self.video_player.pause()
        dialog = QDialog(self)
        dialog.setWindowTitle('Nghe lời thoại gốc')
        layout = QVBoxLayout(dialog)
        label = QLabel(f'{srt_time(start)} → {srt_time(end)}')
        layout.addWidget(label)
        content = QLabel(text); content.setTextFormat(Qt.PlainText); content.setWordWrap(True); layout.addWidget(content)
        player = CueAudition(dialog, source)
        player.errorOccurred.connect(lambda *_: label.setText(player.errorString()))
        buttons = QHBoxLayout()
        for name, callback in [('Nghe lại', lambda: player.listen(start, end)),
                               ('Dừng', player.finish), ('Đóng', dialog.accept)]:
            button = QPushButton(name); button.clicked.connect(callback); buttons.addWidget(button)
        layout.addLayout(buttons)
        try:
            player.listen(start, end)
            dialog.exec()
        finally:
            player.finish()
            dialog.deleteLater()

    def _video_context_cue_selected(self, row):
        # Explicit timeline selection must also work when the same row is
        # selected while inspecting a different track. Refresh only once.
        table = self.video_cues
        if not 0 <= row < table.rowCount():
            return
        blocked = table.blockSignals(True)
        try:
            table.selectRow(row)
        finally:
            table.blockSignals(blocked)
        self._video_select_cue()

    def _video_inspect_track(self, track, *, focus=True):
        if focus:
            self.video_inspector_toggle.setChecked(True)
        if focus or self._video_context_kind != track:
            self._video_inspector_tabs.setCurrentIndex(0)
            self._video_inspector_tabs.setTabText(0, 'Thông tin')
            self._video_inspector_tabs.setTabVisible(1, False)
        self._video_cue_fields.hide(); self._video_cue_scroll.hide(); self._video_track_fields.show()
        self.video_cue_inspector.setToolTip('')
        self._video_context_kind = track; self._video_context_interval = None
        self._video_gap_asr_btn.hide()
        self._video_gap_nav.hide(); self._video_gap_all_btn.hide()
        self._video_preview_volume.setVisible(track == 1)
        self._video_speech_summary.setVisible(track == 5)
        self._video_track_detail.setVisible(track != 5)
        self._video_speech_selection.hide()
        source = self.video_source.text().strip()
        if track == 0:
            self.video_cue_inspector.setText('Video nguồn')
            size = self.video_widget.video_item.nativeSize()
            if getattr(self,'_video_proxy_active',False) and self._video_proxy_session:
                size = QSizeF(self._video_proxy_session.source_width,self._video_proxy_session.source_height)
            self._video_track_detail.setText((Path(source).name if source else 'Chưa chọn video') +
                (f'\n{int(size.width())} × {int(size.height())} · {srt_time(self._video_project_duration())}' if size.isValid() else ''))
            self._video_track_action_btn.setText('Chọn nguồn'); self._video_track_action_btn.show()
        elif track == 1:
            self.video_cue_inspector.setText('Âm thanh gốc')
            self._video_track_detail.setText(Path(source).name if source else 'Chưa chọn video')
            self._video_track_action_btn.setText('Bật tiếng xem' if self.video_audio_output.isMuted() else 'Tắt tiếng xem'); self._video_track_action_btn.show()
        elif track == 3:
            self.video_cue_inspector.setText('Thuyết minh')
            narration = self.video_narration.text().strip()
            from .workspace_core import narration_inspector
            detail, playable = narration_inspector(narration)
            self._video_track_detail.setText(detail)
            self._video_track_action_btn.setText('Nghe thuyết minh'); self._video_track_action_btn.setVisible(playable)
        elif track == 5:
            music_map=(getattr(self,'_speech_map_stamp',None) or {}).get('mode')=='music_gap_scan'
            self.video_cue_inspector.setText('Vùng âm thanh nghi thiếu' if music_map else 'Lời nói VAD / Sherpa')
            canvas = self.pro_timeline.canvas
            from .speech_workspace import inspector_summary
            summary = inspector_summary(canvas.speech_spans, canvas.speech_gaps)
            self._video_speech_total.setText(f"{summary['speech_count']} vùng\n{summary['speech_ms']/1000:.1f} giây")
            self._video_speech_missing.setText(f"{summary['gap_count']} vùng\n{summary['missing_ms']/1000:.1f} giây")
            coverage = summary['coverage']
            self._video_speech_coverage.setText('Độ phủ bằng chứng: —' if coverage is None else f'Độ phủ bằng chứng: {coverage:.1f}%')
            self._video_speech_bar.setVisible(coverage is not None)
            self._video_speech_bar.setValue(0 if coverage is None else round(coverage*10))
            self._video_speech_note.setText('Ca nhạc: vùng có tín hiệu, có thể chỉ là nhạc nền; độ phủ không phải tỷ lệ lời hát.' if music_map else ('Chưa có bằng chứng lời nói. Hãy quét để kiểm tra.' if coverage is None else 'Xanh: lời nói · Vàng nâu: nghi thiếu. Độ phủ không phải độ chính xác ASR.'))
            self._video_gap_nav.setVisible(bool(canvas.speech_gaps)); self._video_gap_all_btn.setVisible(bool(canvas.speech_gaps))
            self._video_track_action_btn.setText('Nhận dạng vùng nghi thiếu'); self._video_track_action_btn.show()
        else:
            self.video_cue_inspector.setText('Phụ đề' if track == 2 else 'Vai theo câu')
            self._video_track_detail.setText(f'{self.video_cues.rowCount()} câu. Chọn block để sửa.')
            self._video_track_action_btn.hide()

    def _video_inspect_speech(self, start, end, *, focus=True):
        self._video_inspect_track(5, focus=focus)
        self._video_context_interval = (start,end)
        self.video_cue_inspector.setText('Nghi thiếu phụ đề' if (start,end) in self.pro_timeline.canvas.speech_gaps else 'Vùng lời nói · cần đối chiếu')
        gaps = self.pro_timeline.canvas.speech_gaps
        is_gap = (start,end) in gaps
        prefix = f'Vùng nghi thiếu {gaps.index((start,end))+1}/{len(gaps)}' if is_gap else 'Vùng lời nói đã chọn'
        self._video_speech_selection.setText(f'{prefix}\n{srt_time(start)} → {srt_time(end)} · {(end-start)/1000:.2f}s')
        self._video_speech_selection.show()
        self._video_track_action_btn.setText('Nghe vùng gốc'); self._video_track_action_btn.show()
        self._video_gap_asr_btn.setVisible((start,end) in self.pro_timeline.canvas.speech_gaps and end-start >= 100)

    def _video_navigate_gap(self, direction):
        from .speech_workspace import navigate_gap, validated_spans, uncovered_ms, coverage_rows
        source = self.video_source.text().strip()
        spans = validated_spans(getattr(self,'_speech_map_stamp',None), source, self._video_project_duration())
        try:
            cues = self._video_collect_cues()
        except ValueError as exc:
            self.video_status.setText(str(exc)); return
        gaps = uncovered_ms(spans, coverage_rows(cues), minimum=100)
        target = navigate_gap(gaps, self.video_player.position(), direction, self._video_context_interval)
        if target is None:
            self._video_inspect_track(5); self.video_status.setText('Không còn vùng nghi thiếu hợp lệ.'); return
        self.pro_timeline.set_track_visible(5, True)
        self._timeline_refresh()
        if target not in self.pro_timeline.canvas.speech_gaps:
            self.video_status.setText('Dữ liệu vùng lời nói đã thay đổi.'); return
        self.video_player.pause()
        self._video_seek_to(target[0]); self.pro_timeline.reveal_time(target[0])
        self._video_inspect_speech(*target)

    def _video_context_action(self):
        kind = self._video_context_kind
        if kind == 0:
            self.source_toggle.setChecked(True)
        elif kind in (1,3):
            self._video_timeline_track_action(kind)
        elif kind == 5 and not self._video_context_interval:
            self._video_recognize_all_missing()
        elif kind == 5 and self._video_context_interval:
            from .speech_workspace import validated_spans
            source = self.video_source.text().strip(); start,end = self._video_context_interval
            spans = validated_spans(getattr(self,'_speech_map_stamp',None),source,self._video_project_duration())
            if source and any(a <= start < end <= b for a,b in spans):
                self._video_listen_interval(source,start,end)
            else:
                self.video_status.setText('Bản đồ lời nói không còn khớp nguồn.')

    def _video_focus_inspector(self):
        self._video_workspace_tabs.setCurrentIndex(0)
        self.video_inspector_toggle.setChecked(True)
        if getattr(self, '_video_context_kind', None) is not None: self._video_select_cue()
        self._video_inspector_tabs.setCurrentIndex(0)
        if self._video_selected_row() >= 0:
            self.video_caption_edit.setFocus()

    def _open_video_options(self, title):
        if title == 'Phụ đề':
            self._video_workspace_tabs.setCurrentIndex(0)
            self.video_inspector_toggle.setChecked(True)
            self._video_inspector_tabs.setTabVisible(1, True)
            self._video_inspector_tabs.setCurrentIndex(1)
            return
        tabs = self._video_workspace_tabs
        for i in range(tabs.count()):
            if tabs.tabText(i) == title:
                tabs.setCurrentIndex(i)
                self._show_video_workspace(i)
                break

    def _video_find_cue(self):
        from .workspace_core import find_dialogue_row
        query, ok = QInputDialog.getText(self, 'Tìm câu thoại', 'Nhập nội dung hoặc #số câu:')
        if not ok or not query.strip():
            return
        table = self.video_cues
        rows = [table.item(i, 2).text() if table.item(i, 2) else '' for i in range(table.rowCount())]
        row = find_dialogue_row(rows, query, self._video_selected_row())
        if row is None:
            QMessageBox.information(self, 'Tìm câu thoại', 'Không tìm thấy câu phù hợp.')
            return
        table.selectRow(row)
        self._video_focus_inspector()

    def _video_ai_tab(self):
        """Dedicated speech recognition and subtitle translation workspace, shared with video editor."""
        w = QWidget()
        w.setObjectName('recognitionWorkspace')
        self.recognition_workspace = w
        outer = QHBoxLayout(w)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        content = QWidget(w)
        self.recognition_content = content
        content.setMinimumWidth(0)
        content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        outer.addWidget(content, 1)
        layout = QVBoxLayout(content)
        layout.setSpacing(8)
        layout.setContentsMargins(0, 0, 0, 0)
        w.setStyleSheet(_recognition_style(self.preferences.get('theme', 'dark'), custom=self.preferences.get('custom_theme')))
        def role(button, primary=False):
            button.setProperty('recognitionRole', 'primary' if primary else 'secondary')
            return button
        def actions(*buttons):
            return _RecognitionActions(*buttons)
        def panel_group(title, layout_type):
            panel = QGroupBox(title)
            panel.setProperty('recognitionGroup', True)
            box = layout_type(panel)
            box.setContentsMargins(12, 12, 12, 9)
            box.setSpacing(6)
            return panel, box
        def disclosure(caption, panel):
            toggle = QToolButton()
            toggle.setText(caption); toggle.setCheckable(True)
            toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            toggle.setArrowType(Qt.RightArrow)
            toggle.setProperty('recognitionDisclosure', True)
            toggle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            panel.hide()
            toggle.toggled.connect(panel.setVisible)
            toggle.toggled.connect(lambda opened: toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow))
            return toggle
        self.ai_sections = {}
        # Only one workflow body is open; old independent settings are ignored.
        active_section = self._ui_settings.value("recognition_active_section", "asr", type=str)
        if active_section not in ("asr", "speaker", "translation", ""):
            active_section = "asr"
        def section(key, caption, body, opened=False):
            toggle = QToolButton()
            toggle.setText(caption)
            toggle.setCheckable(True)
            toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            toggle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            toggle.setProperty('recognitionSection', True)
            toggle.setMinimumHeight(max(31, toggle.fontMetrics().height()+14))
            def update(visible):
                if visible:
                    for other_key, (other, _) in self.ai_sections.items():
                        if other_key != key and other.isChecked():
                            other.setChecked(False)
                    self._ui_settings.setValue("recognition_active_section", key)
                elif self._ui_settings.value("recognition_active_section", "asr", type=str) == key:
                    self._ui_settings.setValue("recognition_active_section", "")
                body.setVisible(visible)
                toggle.setArrowType(Qt.DownArrow if visible else Qt.RightArrow)
            toggle.setChecked(active_section == key)
            toggle.toggled.connect(update)
            layout.addWidget(toggle)
            layout.addWidget(body)
            update(toggle.isChecked())
            self.ai_sections[key] = (toggle, body)
        title = QLabel('Nhận dạng & Dịch')
        title.setObjectName('recognitionTitle')
        layout.addWidget(title)
        explanation = QLabel('Âm thanh → Phụ đề → Phân vai → Dịch')
        explanation.setProperty('recognitionMuted', True)
        explanation.setWordWrap(True)
        layout.addWidget(explanation)
        # 9.9: Separate ASR, speaker diarization and diagnostics into compact sections.
        group = QFrame()
        group.setProperty('recognitionCard', True)
        group_layout = QVBoxLayout(group)
        group_layout.setSpacing(6)
        group_layout.setContentsMargins(12, 9, 12, 9)
        primary_form = QFormLayout()
        asr_signal_group, whisper_form = panel_group('Âm thanh và timecode', QFormLayout)
        asr_recovery_group, recovery_form = panel_group('Phục hồi và kiểm chứng', QFormLayout)
        self._asr_signal_form = whisper_form
        self._asr_recovery_form = recovery_form
        for form in (primary_form, whisper_form, recovery_form):
            form.setRowWrapPolicy(QFormLayout.WrapLongRows)
            form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
            form.setHorizontalSpacing(10)
            form.setVerticalSpacing(8)
        self.video_source_lang = QLineEdit('auto')
        self.video_source_lang.setPlaceholderText('auto / vi / en / zh / ja')
        self.video_source_lang.setToolTip('auto: tự nhận dạng ngôn ngữ trong âm thanh.')
        self.video_asr_model = QComboBox()
        for name, description in (
            ('tiny', 'Tiny · nhanh nhất'),
            ('base', 'Base · nhẹ'),
            ('small', 'Small · cân bằng'),
            ('medium', 'Medium · chất lượng cao'),
            ('large-v3-turbo', 'Large-v3 Turbo · CPU INT8'),
            ('large-v3', 'Large-v3 · chất lượng cao, chậm'),
            ('paraformer-zh', 'Paraformer-zh · ONNX (thử nghiệm)'),
            ('sensevoice', 'SenseVoiceSmall · ONNX (thử nghiệm)'),
        ):
            self.video_asr_model.addItem(description.split(' · ')[0], name)
            self.video_asr_model.setItemData(self.video_asr_model.count()-1, description, Qt.ToolTipRole)
        from .model_manager import inspect_model
        preferred = next((name for name in ('medium','small','base','tiny','large-v3-turbo','large-v3') if inspect_model(name)['ready']), 'small')
        self.video_asr_model.setCurrentIndex(self.video_asr_model.findData(preferred))
        self.video_asr_model.setToolTip('Whisper: models/whisper. Paraformer: Trung/Anh, nhẹ, không có timestamp gốc. SenseVoice: Trung/Anh/Nhật/Hàn/Quảng Đông. Cả hai dùng vùng VAD cho timecode; chưa nghiệm thu model thật.')
        primary_form.addRow('Model', self.video_asr_model)
        from .music_subtitles import CONTENT_CHOICES
        self.video_asr_content = QComboBox()
        for label, value in CONTENT_CHOICES: self.video_asr_content.addItem(label,value)
        self.video_asr_content.setToolTip('Ca nhạc/Hỗn hợp: Whisper không VAD; tùy chọn Demucs CPU.')
        primary_form.addRow('Loại nội dung', self.video_asr_content)
        self.video_music_enhance = StudioCheckBox('Lọc nhẹ khi phục hồi lời hát')
        self.video_music_enhance.setChecked(True)
        self.video_music_enhance.setToolTip('Chỉ thử dải giọng khi lượt âm thanh gốc không có đề xuất. Không phải tách giọng hát.')
        primary_form.addRow(self.video_music_enhance)
        self.video_music_lrc = StudioCheckBox('Xuất Karaoke LRC + VTT · mốc ASR')
        self.video_music_lrc.setToolTip('Xuất LRC và WebVTT sau nhận dạng. VTT giữ mốc mili giây và thời lượng câu; dòng thiếu bằng chứng chỉ có mốc câu.')
        primary_form.addRow(self.video_music_lrc)
        self.video_music_reference = QPushButton('Đối chiếu lời bài hát TXT…')
        self.video_music_reference.setToolTip('Dùng mốc phụ đề hiện có, duyệt lời tham chiếu và xuất SRT riêng; không tự tạo mốc thiếu.')
        self.video_music_reference.clicked.connect(self._video_align_reference_lyrics)
        primary_form.addRow(self.video_music_reference)
        self.video_music_auto = StudioCheckBox('Tự động tách giọng hát · Demucs CPU (thử nghiệm)')
        self.video_music_auto.setToolTip('Cần chạy INSTALL_VOCAL.bat trước. Không tự tải model khi nhận dạng.')
        primary_form.addRow(self.video_music_auto)
        self.video_music_verify = StudioCheckBox('Đối chứng vocal với âm thanh gốc')
        self.video_music_verify.setToolTip('Chỉ kiểm tra vùng chưa có lời hát; duyệt trước khi bổ sung. Có thể tăng thời gian xử lý.')
        primary_form.addRow(self.video_music_verify)
        self.video_music_stem = QLineEdit()
        self.video_music_stem.setPlaceholderText('Tùy chọn · file vocal đã tách')
        self.video_music_stem.setClearButtonEnabled(True)
        self.video_music_stem.setToolTip('Chỉ dùng cho nhận dạng chính; phải cùng timecode và số mẫu với video. Phục hồi dùng âm thanh gốc để đối chứng.')
        stem_browse=QPushButton('Chọn…')
        def browse_stem():
            path,_=QFileDialog.getOpenFileName(self,'Chọn file giọng hát đã tách','','Âm thanh (*.wav *.flac *.mp3 *.m4a *.ogg);;Tất cả (*)')
            if path: self.video_music_stem.setText(path)
        stem_browse.clicked.connect(browse_stem)
        self.video_music_stem_row=QWidget()
        stem_layout=QHBoxLayout(self.video_music_stem_row); stem_layout.setContentsMargins(0,0,0,0)
        stem_layout.addWidget(self.video_music_stem,1); stem_layout.addWidget(stem_browse)
        primary_form.addRow('Vocal đã tách',self.video_music_stem_row)
        self.video_music_auto.toggled.connect(lambda enabled: self.video_music_stem_row.setEnabled(not enabled))
        self.video_source.textChanged.connect(lambda *_: self.video_music_stem.clear())
        self.video_asr_beam = QSpinBox()
        self.video_asr_beam.setRange(1, 10)
        self.video_asr_beam.setValue(3)
        self.video_asr_beam.setToolTip('Số hướng tìm kiếm; càng cao càng tốn CPU.')
        whisper_form.addRow('Beam', self.video_asr_beam)
        self.video_asr_sensitivity = QComboBox()
        self.video_asr_sensitivity.addItem('Cân bằng', 'balanced')
        self.video_asr_sensitivity.addItem('Cao · giọng nhỏ/ngắn', 'sensitive')
        self.video_asr_sensitivity.addItem('Giảm nhiễu', 'noisy')
        self.video_asr_sensitivity.setToolTip('Cao: nhạy với giọng nhỏ nhưng dễ nhận nhầm tiếng động; giảm nhiễu có thể bỏ sót lời nhỏ.')
        whisper_form.addRow('Độ nhạy', self.video_asr_sensitivity)
        self.video_asr_enhancement = QComboBox()
        self.video_asr_enhancement.addItem('Tự động · kiểm chứng theo vùng', 'recall_auto')
        self.video_asr_enhancement.addItem('Giữ nguyên', 'off')
        self.video_asr_enhancement.addItem('Lọc dải giọng · nhạc nền', 'speech_band')
        self.video_asr_enhancement.addItem('Giảm nhiễu nhẹ · tiếng ồn đều', 'noise_light')
        self.video_asr_enhancement.setToolTip('Thông minh/Cân bằng: một hàng đợi vùng nghi vấn, tối đa 4 lượt Whisper bổ sung mỗi phút nguồn (tối đa 120), lọc cục bộ. Chính xác/Speech-First: kiểm tra mở rộng, có thể rất chậm. Nhanh không chạy phủ lời.')
        whisper_form.addRow('Tiền xử lý audio', self.video_asr_enhancement)
        self.video_asr_alignment = QComboBox()
        self.video_asr_alignment.addItem('Nhanh · Whisper', 'fast')
        self.video_asr_alignment.addItem('Cân bằng · kiểm tra âm thanh', 'balanced')
        self.video_asr_alignment.addItem('Chính xác · hai đầu câu + CTC chọn lọc', 'precise')
        self.video_asr_alignment.addItem('CTC tiếng Trung · model cục bộ (thử nghiệm)', 'ctc')
        self.video_asr_alignment.setCurrentIndex(2)
        self.video_asr_alignment.setToolTip('Cân bằng kiểm tra biên đầu bằng PCM và biên cuối ngắn bằng VAD + PCM khi có bản đồ lời nói. Chính xác thêm cắt đuôi PCM bằng 0 và CTC chọn lọc tiếng Trung nếu có model tương thích. Vùng chưa đủ bằng chứng cần đối chứng. CTC đầy đủ cần model ONNX trong models/alignment/zh.')
        whisper_form.addRow('Đồng bộ lời thoại', self.video_asr_alignment)
        self.video_asr_mode = QComboBox()
        from .recognition_workspace import QUALITY_CHOICES
        for label, value in QUALITY_CHOICES:
            self.video_asr_mode.addItem(label, value)
        self.video_asr_mode.setCurrentIndex(self.video_asr_mode.findData("adaptive"))
        self.video_asr_mode.setToolTip('Thông minh: khi bật phủ lời, dò bổ sung vùng giọng nhỏ và tăng Beam cho cụm khó; kiểm chứng chọn lọc. Nhanh không chạy đối chứng phủ lời. Chuyên sâu phân vùng lời thoại và kiểm chứng mở rộng khi bật. Luôn giữ model đã chọn.')
        self.video_asr_beam.setEnabled(False)
        whisper_form.insertRow(0, 'Chế độ ASR', self.video_asr_mode)
        self.asr_profile = QComboBox()
        for label, key, hint in (
            ('Tùy chỉnh', '', 'Thông số hiện tại chưa khớp cấu hình đã áp dụng trong phiên này.'),
            ('Thông minh', 'smart',
             'Giữ model và ngôn ngữ; kiểm chứng theo vùng, quét bù lời thiếu, căn timecode chính xác và bật cache.'),
            ('Cân bằng CPU', 'cpu',
             'Giữ ngôn ngữ; ưu tiên Medium/Small đã cài, kiểm chứng chọn lọc và căn timecode cân bằng.'),
            ('Chuyên sâu tiếng Trung', 'precision',
             'Đặt ngôn ngữ là zh, ưu tiên Large-v3 đã cài và mở rộng kiểm chứng lời thoại.'),
        ):
            self.asr_profile.addItem(label, key)
            self.asr_profile.setItemData(self.asr_profile.count()-1, hint, Qt.ToolTipRole)
        self.asr_profile.setToolTip('Hiển thị cấu hình đã áp dụng. Đổi thông số sẽ hiển thị Tùy chỉnh; chọn lại cấu hình để áp dụng.')
        self.asr_profile.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.asr_profile.setMinimumContentsLength(16)
        self.asr_profile.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.asr_primary_pair = _RecognitionPair((QLabel('Ngôn ngữ nguồn'), self.video_source_lang), (QLabel('Cấu hình nhận dạng'), self.asr_profile))
        primary_form.addRow(self.asr_primary_pair)
        self.video_asr_glossary = QLineEdit()
        self.video_asr_glossary.setPlaceholderText("Tên riêng, thuật ngữ (ngăn bằng dấu phẩy)")
        self.video_asr_glossary.setToolTip("Gợi ý Whisper; không ép nhận dạng. Không áp dụng Sherpa.")
        whisper_form.addRow('Từ khóa', self.video_asr_glossary)
        self.video_asr_gap = StudioCheckBox("Kiểm tra lời thoại bị bỏ sót")
        self.video_asr_gap.setChecked(True)
        recovery_form.addRow(self.video_asr_gap)
        self.video_asr_gap_rescan = StudioCheckBox('Quét bù vùng trống · VAD nhạy cao')
        self.video_asr_gap_rescan.setChecked(True)
        self.video_asr_gap_rescan.setToolTip('Khi dùng phủ lời tự động hoặc Speech-First: quét bổ sung âm thanh chưa có bằng chứng sau ASR. Không nhận dạng lại toàn video. Với chế độ chọn lọc, tăng ngân sách phục hồi, kiểm tra vùng VAD 120–600 ms bằng ngữ cảnh và từ có timecode gốc; có thể lâu hơn.')
        recovery_form.addRow(self.video_asr_gap_rescan)

        self.video_asr_gap_verifier = QComboBox()
        for label, value in [("Whisper · hai cấu hình", "none"), ("Paraformer-zh · độc lập", "paraformer-zh"), ("SenseVoice · độc lập", "sensevoice"), ("Zipformer VI · độc lập", "zipformer-vi")]:
            self.video_asr_gap_verifier.addItem(label, value)
        self.video_asr_gap_verifier.setToolTip("Kiểm chứng đoạn phục hồi. Thông minh/Cân bằng chỉ chạy engine độc lập khi chọn rõ. Chế độ chuyên sâu có thể tự tìm model đã cài. Không thay đổi lời thoại đã có.")
        self.asr_verifier_status = QLabel(); self.asr_verifier_status.setWordWrap(True)
        self.asr_refresh_models = role(QPushButton('Làm mới trạng thái'))
        self.asr_refresh_models.setToolTip('Kiểm tra file model và ngôn ngữ hỗ trợ; không chạy suy luận.')
        self.asr_refresh_models.clicked.connect(self._refresh_asr_verifiers)
        recovery_form.addRow('Kiểm chứng vùng thiếu', self.video_asr_gap_verifier)
        self.video_asr_resume = StudioCheckBox("Dùng lại cache ASR và phân vai")
        self.video_asr_resume.setChecked(True)
        self.video_asr_resume.setToolTip("Tái sử dụng PCM, checkpoint Whisper/Sherpa và bằng chứng đối chứng đa engine trên ổ đĩa. Kiểm tra toàn vẹn, tự dọn cache cũ. Bỏ chọn để nhận dạng lại từ đầu.")
        recovery_form.addRow(self.video_asr_resume)
        self.video_asr_independent = StudioCheckBox('Báo cáo đối chứng SenseVoice')
        self.video_asr_independent.setToolTip('Whisper chính; cần SenseVoice đã cài, ngôn ngữ hỗ trợ. Lưu JSON, không tự ghi đè nội dung.')
        recovery_form.addRow(self.video_asr_independent)
        self.video_asr_consensus = StudioCheckBox("Tự sửa có đối chứng (tiếng Trung)")
        self.video_asr_consensus.setToolTip("Cần SenseVoice và Paraformer. Chỉ gọi Paraformer cho câu đủ điều kiện đối chứng từ SenseVoice; chỉ sửa khi hai engine đồng ý. Lưu bản gốc và lý do bỏ qua trong JSON.")
        recovery_form.addRow(self.video_asr_consensus)
        for combo in (self.video_asr_model, self.video_asr_mode, self.video_asr_alignment,
                      self.video_asr_sensitivity, self.video_asr_enhancement, self.video_asr_gap_verifier):
            combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(12)
            combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        group_layout.addLayout(primary_form)
        plan_hint = QLabel(); plan_hint.setWordWrap(True); plan_hint.setProperty('recognitionMuted', True)
        def update_plan_hint(*args):
            from .recognition_director import build_plan
            model = self.video_asr_model.currentData()
            if hasattr(self, 'recognition_source_mode') and self.recognition_source_mode.currentData() == 'soft':
                plan_hint.setText('Trích luồng văn bản · không chạy model AI'); return
            if self._recognition_content() != 'dialogue':
                plan_hint.setText('Whisper trực tiếp · giữ lời hát lặp · quét vùng chưa có phụ đề sau ASR'); return
            if model in ('paraformer-zh','sensevoice'):
                plan_hint.setText('ONNX · nhận dạng theo vùng VAD'); return
            mode = self.video_asr_mode.currentData()
            plan = build_plan(mode, model, self.video_asr_beam.value(), self.video_asr_enhancement.currentData()=='recall_auto', self.video_asr_gap.isChecked())
            beam = plan['options']['beam_size']
            text = f'{self.video_asr_mode.currentText()} · Beam {beam} · ' + ('Phân vùng + VAD thích ứng' if mode=='adaptive' and plan['speech_first'] else 'Phân vùng lời thoại' if plan['speech_first'] else 'ASR trực tiếp')
            text += ' · ' + ('Một hàng đợi · giới hạn lượt Whisper' if plan['audit'] and plan['selective'] else 'Đối chứng chuyên sâu' if plan['audit'] else 'Không phủ lời mở rộng')
            if mode == 'speech_first_speaker':
                text += ' · Thêm lượt Sherpa xác định ranh giới người nói'
            if mode == 'manual':
                text += ' · Beam tự chọn'
            if mode == 'fast': text += ' · Timecode nhanh · không đối chứng độc lập'
            plan_hint.setText(text)
        for control in (self.video_asr_model, self.video_asr_enhancement, self.video_asr_content):
            control.currentIndexChanged.connect(update_plan_hint)
        self.video_asr_gap.toggled.connect(update_plan_hint)
        self.video_asr_beam.valueChanged.connect(update_plan_hint)
        group_layout.addWidget(plan_hint)
        self.asr_advanced_panel = _WorkspaceColumns(asr_signal_group, asr_recovery_group, compact=True, column_minimum=320)
        self.asr_advanced_toggle = QToolButton(group)
        tuning = self.asr_advanced_toggle
        tuning.setText('Tùy chỉnh nâng cao'); tuning.setCheckable(True)
        tuning.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); tuning.setArrowType(Qt.RightArrow)
        tuning.setProperty('recognitionDisclosure', True)
        tuning.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        group_layout.addWidget(tuning)
        group_layout.addWidget(self.asr_advanced_panel)
        self.asr_advanced_panel.hide()
        tuning.toggled.connect(self._toggle_asr_advanced)

        self.recognition_source_mode = QComboBox(group)
        for label, value in [('Lời thoại · ASR', 'asr'), ('Phụ đề cứng + lời thoại · Hybrid (Trung)', 'hybrid'), ('Trích phụ đề mềm có sẵn', 'soft')]:
            self.recognition_source_mode.addItem(label, value)
        self.recognition_source_mode.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.recognition_source_mode.setMinimumContentsLength(14)
        self.recognition_source_mode.setToolTip('ASR: lời thoại có tiếng. Hybrid: phụ đề cứng tiếng Trung và lời thoại. Phụ đề mềm: trích luồng văn bản có sẵn. Không tự suy đoán phụ đề cứng từ metadata.')
        primary_form.insertRow(0, 'Nguồn nhận dạng', self.recognition_source_mode)
        self.video_ocr_foreground = StudioCheckBox('OCR theo nét chữ trắng viền tối (thử nghiệm)')
        self.video_ocr_foreground.setToolTip('Hybrid Thông minh: chỉ tái sử dụng mẫu trong sự kiện ngắn khi hai đầu cùng kết quả OCR tin cậy. Chữ màu hoặc nền sáng nên tắt. Không thay đổi ASR.')
        primary_form.addRow(self.video_ocr_foreground)
        self.video_ocr_foreground.setVisible(False)
        recognize = role(QPushButton('Bắt đầu nhận dạng'), True)
        def start_selected():
            mode = self.recognition_source_mode.currentData()
            if mode == 'soft':
                self._visual_extract_soft()
            else:
                self._video_recognize(hybrid=mode == 'hybrid')
        recognize.clicked.connect(start_selected)
        ai_review = role(QPushButton("AI kiểm chứng…"))
        ai_review.setToolTip("Kiểm tra phụ đề hiện có; không nhận dạng lại âm thanh hoặc đổi timecode.")
        ai_review.clicked.connect(self._video_ai_text_review)
        self.asr_actions = _CompactCommandBar(recognize, ai_review)
        group_layout.addWidget(self.asr_actions)
        self.video_ai_review_resume = StudioCheckBox('Khôi phục kiểm chứng AI đã lưu')
        self.video_ai_review_resume.setChecked(True)
        self.video_ai_review_resume.setToolTip('Lưu đề xuất văn bản trên máy. Bỏ chọn để kiểm tra mới, không đọc hoặc ghi checkpoint AI.')
        group_layout.addWidget(self.video_ai_review_resume)
        report_hint = QLabel('Nhật ký hiệu năng: projects/recognition_reports')
        report_hint.setProperty('recognitionMuted', True)
        report_hint.setToolTip(str(PROJECT_DIR / 'recognition_reports'))
        report_hint.setWordWrap(True)
        group_layout.addWidget(report_hint)
        self.asr_model_panel = QWidget()
        model_actions = QVBoxLayout(self.asr_model_panel)
        model_actions.setContentsMargins(0, 2, 0, 2)
        model_actions.addWidget(self.asr_verifier_status)
        self.asr_install_models = role(QPushButton('Tải / kiểm tra ONNX'))
        self.asr_install_models.setToolTip('Paraformer / SenseVoice: tải model hoặc thử suy luận offline.')
        self.asr_install_models.clicked.connect(lambda: self._prepare_local_asr())
        model_actions.addWidget(_CompactCommandBar(self.asr_refresh_models, self.asr_install_models))
        model_settings_link = role(QPushButton('Quản lý model…'))
        model_settings_link.setToolTip('Mở Cài đặt để cài và kiểm tra model.')
        model_settings_link.clicked.connect(self._open_model_center)
        group_layout.addWidget(_CompactCommandBar(model_settings_link))
        self.video_asr_model.currentIndexChanged.connect(self._refresh_asr_verifiers)
        self.video_asr_gap.toggled.connect(self._refresh_asr_verifiers)
        self.video_asr_enhancement.currentIndexChanged.connect(self._refresh_asr_verifiers)
        self._asr_refresh_timer = QTimer(self)
        self._asr_refresh_timer.setSingleShot(True)
        self._asr_refresh_timer.setInterval(250)
        self._asr_refresh_timer.timeout.connect(self._refresh_asr_verifiers)
        self.video_source_lang.textChanged.connect(lambda *_: self._asr_refresh_timer.start())
        self._refresh_asr_verifiers()
        def source_mode_changed(*_):
            soft_mode = self.recognition_source_mode.currentData() == 'soft'
            self.video_ocr_foreground.setVisible(self.recognition_source_mode.currentData()=='hybrid' and self.video_asr_mode.currentData() in ('adaptive','batch'))
            primary_form.setRowVisible(self.video_asr_model, not soft_mode)
            primary_form.setRowVisible(self.asr_primary_pair, not soft_mode)
            primary_form.setRowVisible(self.video_asr_content, self.recognition_source_mode.currentData()=='asr')
            primary_form.setRowVisible(self.video_music_enhance, self._recognition_content()!='dialogue')
            primary_form.setRowVisible(self.video_music_lrc, self._recognition_content()!='dialogue')
            primary_form.setRowVisible(self.video_music_reference, self._recognition_content()!='dialogue')
            primary_form.setRowVisible(self.video_music_auto, self._recognition_content()!='dialogue')
            primary_form.setRowVisible(self.video_music_verify, self._recognition_content()!='dialogue')
            primary_form.setRowVisible(self.video_music_stem_row, self._recognition_content()!='dialogue')
            self._refresh_asr_verifiers()
            tuning.setVisible(not soft_mode)
            self.asr_advanced_panel.setVisible(not soft_mode and tuning.isChecked())
            model_settings_link.setVisible(not soft_mode)
            update_plan_hint()
        self.recognition_source_mode.currentIndexChanged.connect(source_mode_changed)
        self.video_asr_content.currentIndexChanged.connect(source_mode_changed)
        self.video_asr_mode.currentIndexChanged.connect(source_mode_changed)
        from .preset_display import PresetDisplay
        profile_combos = (self.video_asr_model, self.video_asr_mode, self.video_asr_alignment,
                          self.video_asr_sensitivity, self.video_asr_gap_verifier, self.video_asr_enhancement,
                          self.recognition_source_mode, self.video_asr_content)
        profile_checks = (self.video_asr_gap, self.video_asr_resume, self.video_asr_independent,
                          self.video_asr_consensus, self.video_asr_gap_rescan)
        asr_display = PresetDisplay(self.asr_profile,
            [c.currentData for c in profile_combos] + [c.isChecked for c in profile_checks]
            + [self.video_source_lang.text, self.video_asr_glossary.text, self.video_asr_beam.value],
            [c.currentIndexChanged for c in profile_combos] + [c.toggled for c in profile_checks]
            + [self.video_source_lang.textChanged, self.video_asr_glossary.textChanged, self.video_asr_beam.valueChanged])
        def apply_asr_profile(kind):
            if not self._apply_recognition_preset(kind):
                return False
            source_mode_changed()
            return True
        self.asr_profile.activated.connect(lambda index: asr_display.activate(self.asr_profile.itemData(index), apply_asr_profile))
        source_mode_changed()
        section("asr", "1 · Nhận dạng lời thoại · ASR", group, True)

        speaker_group = QFrame()
        speaker_group.setProperty('recognitionCard', True)
        speaker_layout = QVBoxLayout(speaker_group)
        speaker_layout.setSpacing(6)
        speaker_layout.setContentsMargins(12, 9, 12, 9)
        speaker_setup, setup_layout = panel_group('Thiết lập phân vai', QVBoxLayout)
        speaker_results, results_layout = panel_group('Tiến độ và rà soát', QVBoxLayout)
        self.speaker_columns = _WorkspaceColumns(speaker_setup, speaker_results, compact=True, column_minimum=320)
        speaker_layout.addWidget(self.speaker_columns)
        preset = QComboBox()
        self.speaker_profile = preset
        preset.addItem('Tùy chỉnh', '')
        preset.addItem('Chỉ phân vai', 'fast')
        preset.addItem('Phân vai và gợi ý giọng TTS', 'balanced')
        preset.addItem('Phân vai và mở kiểm chứng', 'deep')
        preset.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        preset.setMinimumContentsLength(16)
        preset.setToolTip('Các cấu hình dùng chế độ Từng người nói và giữ số người nói. Chạy bằng nút Phân vai.')
        setup_layout.addWidget(preset)
        self.video_speaker_count = QSpinBox()
        self.video_speaker_count.setRange(0, 12)
        self.video_speaker_count.setSpecialValueText('Tự động')
        self.video_speaker_count.setToolTip('0: tự xác định số người nói; nhập số khi đã biết.')
        try:
            saved_count = int(self._ui_settings.value('speaker_count', 0, type=int))
        except (TypeError, ValueError, RuntimeError):
            saved_count = 0
        self.video_speaker_count.setValue(max(0, min(12, saved_count)))
        self.video_speaker_count.valueChanged.connect(lambda value: self._ui_settings.setValue('speaker_count', value))
        speaker_count_label = QLabel('Số người nói')
        self.video_speaker_engine = QComboBox()
        self.video_speaker_engine.addItem('Sherpa-ONNX · CPU Offline', 'sherpa_onnx')
        self.video_speaker_engine.setToolTip('Sherpa-ONNX: phân vai toàn audio bằng model ONNX cục bộ.')
        self.video_speaker_mode = QComboBox()
        self.video_speaker_mode.addItem('Từng người nói · Speaker 1, 2…', 'speaker')
        self.video_speaker_mode.addItem('Chỉ nhóm giọng Nam / Nữ', 'gender')
        self.video_speaker_mode.addItem('Người nói + nhóm giọng Nam / Nữ', 'combined')
        self.video_speaker_mode.setToolTip(
            'Nam/Nữ là ước lượng đặc điểm âm học của giọng, KHÔNG xác định giới tính thật. '
            'Giọng không đủ rõ được giữ là Chưa xác định. Chế độ Nam/Nữ kiểm tra từng câu bằng ONNX; Sherpa hỗ trợ phát hiện câu có nhiều người nói, không ép nhãn theo cụm.')
        saved_mode = str(self._ui_settings.value('speaker_mode', 'speaker'))
        mode_index = self.video_speaker_mode.findData(saved_mode)
        self.video_speaker_mode.setCurrentIndex(max(0, mode_index))
        self.video_speaker_mode.currentIndexChanged.connect(
            lambda: self._ui_settings.setValue('speaker_mode', self.video_speaker_mode.currentData()))
        self.video_speaker_mode.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.video_speaker_mode.setMinimumContentsLength(14)
        self.speaker_pair = _RecognitionPair((QLabel('Chế độ'), self.video_speaker_mode),
                                             (speaker_count_label, self.video_speaker_count))
        self.video_speaker_count.setMaximumWidth(150)
        setup_layout.addWidget(self.speaker_pair)
        self.video_classifier_variant = QComboBox()
        self.video_classifier_variant.addItem('Q8 v1 · ổn định', 'v1')
        self.video_classifier_variant.addItem('Q8 v2 · thử nghiệm', 'v2')
        # Experimental classifier selection is session-local; old settings cannot opt in.
        self.video_classifier_variant.setCurrentIndex(0)
        self.video_classifier_variant.setToolTip('Q8 v1 mặc định. Q8 v2 chỉ dùng khi chọn lại trong phiên này; chưa nghiệm thu trên video thực tế.')
        self.video_speaker_engine.setParent(speaker_group)
        self.video_speaker_engine.hide()  # single supported backend; retain API for workers
        self.video_split_clusters = StudioCheckBox('Sửa cụm người nói (thử nghiệm)')
        # Never restore an experimental clustering flag from historical GUI settings.
        self.video_split_clusters.setChecked(False)
        self.video_split_clusters.setToolTip('Chỉ áp dụng khi số người nói Tự động (0); bật thủ công trong phiên này. Chưa nghiệm thu trên video thực tế.')
        def refresh_split_option(value):
            if value != 0:
                self.video_split_clusters.setChecked(False)
            self.video_split_clusters.setEnabled(value == 0)
            self.video_split_clusters.setVisible(value == 0)
        self.video_speaker_count.valueChanged.connect(refresh_split_option)
        speaker_settings = QWidget(speaker_group)
        speaker_settings_layout = QVBoxLayout(speaker_settings)
        speaker_settings_layout.setContentsMargins(0, 0, 0, 0)
        classifier_pair = _RecognitionPair((QLabel('Model chất giọng'), self.video_classifier_variant))
        speaker_settings_layout.addWidget(classifier_pair)
        speaker_settings_layout.addWidget(self.video_split_clusters)
        settings_toggle = disclosure('Cấu hình nâng cao', speaker_settings)
        setup_layout.addWidget(settings_toggle)
        setup_layout.addWidget(speaker_settings)
        refresh_split_option(self.video_speaker_count.value())
        speaker_btn = role(QPushButton('Phân vai'), True)
        speaker_btn.setToolTip('Chạy engine đã chọn trong tiến trình riêng; không chạy tự động sau Whisper.')
        speaker_btn.clicked.connect(self._video_diarize)
        report_btn = role(QPushButton('Báo cáo'))
        report_btn.clicked.connect(self._video_speaker_report)
        speaker_strip = _CompactCommandBar(speaker_btn)
        setup_layout.addWidget(speaker_strip)
        # Real per-stage progress, sourced from the existing worker signals.
        progress_panel = QFrame(speaker_group)
        progress_layout = QVBoxLayout(progress_panel)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(3)
        self._speaker_stage_label = QLabel('Sẵn sàng')
        self._speaker_stage_label.setWordWrap(True)
        self._speaker_stage_label.setTextFormat(Qt.PlainText)
        progress_header = QHBoxLayout()
        progress_header.setSpacing(6)
        progress_header.addWidget(self._speaker_stage_label, 1)
        self._speaker_stage_bar = QProgressBar()
        self._speaker_stage_bar.setProperty('speakerProgress', True)
        self._speaker_stage_bar.setTextVisible(False)
        self._speaker_stage_bar.setRange(0, 1000)
        self._speaker_stage_bar.setValue(0)
        self._speaker_stage_bar.setFormat('Tiến độ từng bước')
        self._speaker_stop_button = role(QPushButton('Dừng tác vụ'))
        self._speaker_stop_button.setToolTip('Chỉ dừng tác vụ phân vai hoặc kiểm chứng đang chạy, tại điểm an toàn.')
        self._speaker_stop_button.clicked.connect(self._request_speaker_cancel)
        progress_header.addWidget(self._speaker_stop_button)
        progress_layout.addLayout(progress_header)
        progress_layout.addWidget(self._speaker_stage_bar)
        results_layout.addWidget(progress_panel)
        # Live label coverage, not inferred accuracy or number of real people.
        self._speaker_metric_values = []
        metric_cards = []
        for caption in ('Nhãn vai', 'Đã gán', 'Chưa rõ'):
            card = QFrame(); card.setProperty('speakerMetric', True)
            metric_layout = QVBoxLayout(card)
            metric_layout.setContentsMargins(8, 5, 8, 5); metric_layout.setSpacing(2)
            value = QLabel('0'); value.setProperty('speakerMetricValue', True)
            value.setAlignment(Qt.AlignCenter)
            label = QLabel(caption); label.setProperty('recognitionMuted', True)
            label.setAlignment(Qt.AlignCenter); label.setWordWrap(True)
            metric_layout.addWidget(value); metric_layout.addWidget(label)
            card.setToolTip('Thống kê nhãn phụ đề hiện tại, không phải độ chính xác hoặc số người thật.')
            self._speaker_metric_values.append(value); metric_cards.append(card)
        results_layout.addWidget(_WorkspaceColumns(*metric_cards, compact=True))
        report_strip = _CompactCommandBar(report_btn)
        results_layout.addWidget(report_strip)
        review_panel = QWidget(speaker_group)
        review_layout = QVBoxLayout(review_panel)
        review_layout.setContentsMargins(0, 0, 0, 0); review_layout.setSpacing(4)
        unified_btn = role(QPushButton('Đối chứng tổng hợp'))
        unified_btn.setToolTip('Thử nghiệm: hình ảnh, giọng và SFace; không tự đổi vai.')
        unified_btn.clicked.connect(self._video_unified_speaker_review)
        review_methods = role(QPushButton('Phương thức khác'))
        review_menu = QMenu(review_methods)
        review_menu.addAction('Giọng · tìm câu nghi sai (cần mẫu)', self._video_auto_acoustic_review)
        review_menu.addAction('Giọng · đối chứng câu đã chọn', self._video_selected_acoustic_review)
        review_menu.addAction('Hình ảnh · YuNet / Light-ASD', self._video_visual_speaker_review)
        review_menu.addAction('AI ngữ cảnh', self._video_speaker_context_review)
        review_menu.addSeparator()
        undo_av = review_menu.addAction('Hoàn tác đối chứng gần nhất', self._video_undo_av_resolution)
        review_menu.aboutToShow.connect(lambda: undo_av.setEnabled(getattr(self, '_av_resolution_history', None) is not None))
        review_methods.setMenu(review_menu)
        review_layout.addWidget(_CompactCommandBar(unified_btn, review_methods))
        review_toggle = disclosure('Công cụ kiểm chứng · thử nghiệm', review_panel)
        results_layout.addWidget(review_toggle)
        results_layout.addWidget(review_panel)
        speaker_note = QLabel()
        speaker_note.setProperty('recognitionMuted', True)
        speaker_note.setWordWrap(True)
        speaker_note.setToolTip('Thiếu mô hình không được tự động tải trong lúc phân vai; hãy cấu hình và thử lại.')
        setup_layout.addWidget(speaker_note)
        section("speaker", "2 · Phân vai & gán giọng", speaker_group)

        casting_options = QGroupBox('Tùy chọn kết quả')
        casting_layout = QVBoxLayout(casting_options)
        casting_layout.setContentsMargins(8, 8, 8, 5)
        casting_layout.setSpacing(2)
        self.video_voice_classify = StudioCheckBox('Phân tích chất giọng')
        self.video_voice_classify.setChecked(True)
        self.video_auto_cast = StudioCheckBox('Gợi ý giọng TTS')
        self.video_auto_cast.setChecked(True)
        self.video_cast_review = StudioCheckBox('Đánh dấu câu cần kiểm tra')
        self.video_cast_review.setChecked(True)
        casting_strip = actions(self.video_voice_classify, self.video_auto_cast, self.video_cast_review)
        casting_layout.addWidget(casting_strip)
        casting_options.setToolTip('Nhãn chất giọng không xác định giới tính thật.')
        speaker_settings_layout.addWidget(casting_options)
        cast_panel = QWidget(speaker_group)
        bindings_layout = QVBoxLayout(cast_panel)
        bindings_layout.setContentsMargins(0, 0, 0, 0)
        bindings_layout.setSpacing(5)
        self.video_voice_bindings = QTableWidget(0, 4)
        self.video_voice_bindings.setHorizontalHeaderLabels(['Nhân vật / Speaker', 'Giọng từ thư viện', 'Số câu', 'Thời lượng'])
        self.video_voice_bindings.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.video_voice_bindings.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for column in (2, 3):
            self.video_voice_bindings.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeToContents)
        self.video_voice_bindings.setMinimumHeight(120)
        self.video_voice_bindings.setMaximumHeight(240)
        self.video_voice_bindings.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.video_voice_bindings.setAlternatingRowColors(True)
        self.video_voice_bindings.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._speaker_binding_search = QLineEdit()
        self._speaker_binding_search.setPlaceholderText('Tìm tên vai…')
        self._speaker_binding_filter = QComboBox()
        for label, key in [('Tất cả vai', 'all'), ('Chưa chọn giọng TTS', 'unbound'), ('Nhãn chưa rõ', 'unknown')]:
            self._speaker_binding_filter.addItem(label, key)
        bindings_layout.addWidget(actions(self._speaker_binding_search, self._speaker_binding_filter))
        self._speaker_binding_search.textChanged.connect(self._video_filter_speaker_bindings)
        self._speaker_binding_filter.currentIndexChanged.connect(self._video_filter_speaker_bindings)
        bindings_layout.addWidget(self.video_voice_bindings)
        bindings_hint = QLabel('')
        self._casting_summary = bindings_hint
        bindings_hint.setWordWrap(True)
        bindings_hint.setProperty('recognitionMuted', True)
        bindings_layout.addWidget(bindings_hint)
        auto_cast_btn = role(QPushButton('Gán giọng'))
        auto_cast_btn.setToolTip('Tự động gợi ý và gán giọng TTS cho các vai.')
        auto_cast_btn.clicked.connect(self._video_auto_bind_pro)
        approve_btn = role(QPushButton('Duyệt & khóa'))
        approve_btn.clicked.connect(self._video_review_roles)
        listen_btn = role(QPushButton('Nghe thử'))
        listen_menu = QMenu(listen_btn)
        listen_menu.addAction('Lời thoại gốc của vai', self._video_preview_role_source)
        listen_menu.addAction('Mẫu giọng TTS đã gán', self._video_preview_cast_pro)
        listen_btn.setMenu(listen_menu)
        jump_role = role(QPushButton('Câu tiếp'))
        jump_role.setToolTip('Chọn câu tiếp theo của nhân vật đang chọn.')
        jump_role.clicked.connect(self._video_next_role_cue)
        manage_btn = role(QPushButton('Quản lý vai'))
        manage_menu = QMenu(manage_btn)
        manage_menu.addAction('Đổi tên / gộp vai', self._video_director_pro)
        manage_menu.addAction('Khôi phục vai', self._video_restore_pro)
        manage_menu.addSeparator()
        manage_menu.addAction('Khóa câu đã chọn', lambda: self._video_edit_speaker_locks(True))
        manage_menu.addAction('Mở khóa câu đã chọn', lambda: self._video_edit_speaker_locks(False))
        manage_menu.addSeparator()
        manage_menu.addAction('Lưu hồ sơ nhân vật', lambda: self._video_character_memory(True))
        manage_menu.addAction('Đối chứng hồ sơ giọng', lambda: self._video_character_memory(False))
        manage_menu.addSeparator()
        manage_menu.addAction('Đồng bộ nhân vật và giọng', self._video_refresh_speaker_voices)
        manage_menu.addAction('Quét lại thư viện giọng', lambda: self.refresh_voices())
        manage_btn.setMenu(manage_menu)
        bindings_layout.addWidget(_CompactCommandBar(auto_cast_btn, approve_btn, listen_btn, jump_role, manage_btn))
        role_table = self.video_voice_bindings
        def sync_role_actions():
            from shiboken6 import isValid
            controls = (role_table, listen_btn, jump_role, auto_cast_btn, approve_btn)
            if getattr(self, '_closing_window', False) or not all(isValid(obj) for obj in controls):
                return
            row = role_table.currentRow()
            selected = (0 <= row < role_table.rowCount() and not role_table.isRowHidden(row)
                        and role_table.item(row, 0) is not None)
            has_roles = role_table.rowCount() > 0
            auto_cast_btn.setEnabled(has_roles)
            approve_btn.setEnabled(has_roles)
            listen_btn.setEnabled(selected)
            jump_role.setEnabled(selected)
        self.video_voice_bindings.currentCellChanged.connect(lambda *_: sync_role_actions())
        role_model = self.video_voice_bindings.model()
        role_model.modelReset.connect(sync_role_actions)
        role_model.rowsInserted.connect(lambda *_: sync_role_actions())
        role_model.rowsRemoved.connect(lambda *_: sync_role_actions())
        self._speaker_binding_search.textChanged.connect(lambda *_: sync_role_actions())
        self._speaker_binding_filter.currentIndexChanged.connect(lambda *_: sync_role_actions())
        sync_role_actions()

        management_toggle = disclosure('Quản lý người nói & giọng TTS', cast_panel)
        speaker_layout.addWidget(management_toggle)
        speaker_layout.addWidget(cast_panel)
        # Disable containers rather than individual conditional children: the
        # gender-only retry button and split-cluster restrictions stay intact.
        self._speaker_busy_controls = (preset, self.video_speaker_mode,
            self.speaker_pair, speaker_settings, speaker_strip, report_strip, review_panel, cast_panel)
        self._sync_speaker_controls()
        def apply_speaker_values(kind):
            from .speaker_workspace import preset_options
            selected = preset_options(kind)
            if selected is None: return False
            if self._queue_active or self.queue:
                self.video_ai_status.setText('Chờ tác vụ hiện tại hoàn tất trước khi đổi cấu hình phân vai.')
                return False
            self.video_speaker_mode.setCurrentIndex(self.video_speaker_mode.findData('speaker'))
            self.video_voice_classify.setChecked(selected['classify'])
            self.video_auto_cast.setChecked(selected['cast'])
            self.video_cast_review.setChecked(selected['review'])
            self.video_split_clusters.setChecked(False)
            self.video_classifier_variant.setCurrentIndex(0)
            review_toggle.setChecked(selected['open_review'])
            return True
        speaker_combos = (self.video_speaker_mode, self.video_classifier_variant, self.video_speaker_engine)
        speaker_checks = (self.video_voice_classify, self.video_auto_cast, self.video_cast_review, self.video_split_clusters)
        speaker_display = PresetDisplay(preset,
            [c.currentData for c in speaker_combos] + [c.isChecked for c in speaker_checks] + [self.video_speaker_count.value],
            [c.currentIndexChanged for c in speaker_combos] + [c.toggled for c in speaker_checks] + [self.video_speaker_count.valueChanged])
        def apply_speaker_preset(index):
            speaker_display.activate(preset.itemData(index), apply_speaker_values)
        preset.activated.connect(apply_speaker_preset)
        # Coalesce row insertion/edit/reset bursts; never infer or query the voice DB here.
        self._speaker_metrics_timer = QTimer(speaker_group)
        self._speaker_metrics_timer.setSingleShot(True)
        self._speaker_metrics_timer.setInterval(80)
        self._speaker_metrics_timer.timeout.connect(self._refresh_speaker_metrics)
        model = self.video_cues.model()
        metrics_timer = self._speaker_metrics_timer
        def schedule_speaker_metrics(*_):
            from shiboken6 import isValid
            if not getattr(self, '_closing_window', False) and isValid(metrics_timer):
                metrics_timer.start()
        def speaker_label_changed(first, last, *_):
            if first.column() <= 4 <= last.column():
                schedule_speaker_metrics()
        model.dataChanged.connect(speaker_label_changed)
        for signal in (model.rowsInserted, model.rowsRemoved, model.modelReset):
            signal.connect(schedule_speaker_metrics)
        self._refresh_speaker_metrics()
        def refresh_speaker_mode(*_):
            gender = self.video_speaker_mode.currentData() == 'gender'
            self.video_speaker_count.setEnabled(True)
            self.video_speaker_engine.setEnabled(True)
            self.speaker_pair.setVisible(True)
            self.video_voice_classify.setVisible(self.video_speaker_mode.currentData() == 'speaker')
            classifier_needed = self.video_speaker_mode.currentData() != 'speaker' or self.video_voice_classify.isChecked()
            if not classifier_needed:
                self.video_classifier_variant.setCurrentIndex(0)
            classifier_pair.setVisible(classifier_needed)
            self.video_classifier_variant.setEnabled(classifier_needed)
            self.video_auto_cast.setVisible(not gender and self.video_speaker_mode.currentData() != 'combined')
            speaker_note.setText('Sherpa + ONNX · Nhóm giọng, không xác định giới tính thật.' if gender else 'Sherpa-ONNX · CPU offline')
            speaker_strip.reflow()
            casting_strip.reflow()
        self.video_speaker_mode.currentIndexChanged.connect(refresh_speaker_mode)
        self.video_voice_classify.toggled.connect(refresh_speaker_mode)
        refresh_speaker_mode()
        casting_options.setToolTip('Chỉ áp dụng sau khi bạn nhấn nút Phân vai. Nhận dạng Whisper không tự kích hoạt phân vai.')
        translate_group = QFrame()
        translate_group.setProperty('recognitionCard', True)
        translation = QVBoxLayout(translate_group)
        translation.setContentsMargins(12, 9, 12, 9)
        translation.setSpacing(6)
        self.video_translate_mode = QComboBox()
        self.video_translate_mode.addItem('Gemini · Dịch theo ngữ cảnh', 'gemini')
        self.video_translate_mode.addItem('Qwen · Offline CPU (thử nghiệm)', 'local')
        self.video_translate_mode.addItem('HY-MT · Offline CPU (thử nghiệm)', 'hymt')
        self.video_translate_mode.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.video_translate_mode.setMinimumContentsLength(16)
        self.video_translate_mode.setParent(translate_group)
        heading = QLabel("Bộ dịch phụ đề")
        heading.setProperty("recognitionMuted", True)
        translation.addWidget(heading)
        translation.addWidget(self.video_translate_mode)
        self.video_translation_source = QComboBox()
        self.video_translation_source.setEditable(True)
        languages = [('Tự động', 'auto'), ('Tiếng Trung', 'zh'), ('Tiếng Việt', 'vi'), ('Tiếng Anh', 'en'), ('Tiếng Nhật', 'ja'), ('Tiếng Hàn', 'ko'), ('Tiếng Thái', 'th'), ('Tiếng Pháp', 'fr'), ('Tiếng Đức', 'de'), ('Tiếng Tây Ban Nha', 'es'), ('Tiếng Nga', 'ru'), ('Tiếng Indonesia', 'id')]
        for name, code in languages: self.video_translation_source.addItem(name, code)
        self.video_translation_source.setToolTip('Ngôn ngữ của phụ đề cần dịch, độc lập với nhận dạng Whisper.')
        self.video_target_lang = QComboBox(); self.video_target_lang.setEditable(True)
        for name, code in languages[1:]: self.video_target_lang.addItem(name, code)
        self.video_target_lang.setCurrentIndex(self.video_target_lang.findData('vi'))
        translate = role(QPushButton('Dịch phụ đề'), True)
        translate.clicked.connect(self._video_translate)
        self.translation_language_pair = _RecognitionPair((QLabel('Ngôn ngữ nguồn'), self.video_translation_source), (QLabel('Ngôn ngữ đích'), self.video_target_lang))
        translation.addWidget(self.translation_language_pair)
        self.video_translation_strategy = QComboBox()
        self.video_translation_strategy.addItem('Tự động · ưu tiên toàn bộ nội dung', 'auto')
        self.video_translation_strategy.addItem('Toàn bộ nội dung · kiểm tra ngân sách', 'full')
        self.video_translation_strategy.addItem('Phân lô · tối đa 80 câu/lô', 'batch')
        self.video_translation_strategy.setMaximumWidth(440)
        self.video_translation_strategy.setToolTip('Tự động gửi lô lớn nhất phù hợp ngân sách token; chỉ dịch lại ID bị thiếu.')
        translation_advanced = QWidget(translate_group)
        translation_advanced_layout = QVBoxLayout(translation_advanced)
        translation_advanced_layout.setContentsMargins(0, 0, 0, 0)
        translation_advanced_layout.setSpacing(4)
        self._gemini_strategy_label = QLabel('Phương thức API')
        translation_advanced_layout.addWidget(self._gemini_strategy_label)
        translation_advanced_layout.addWidget(self.video_translation_strategy)
        self.video_gemini_model = QComboBox()
        self.video_gemini_model.setEditable(True)
        self.video_gemini_model.addItems(['gemini-2.5-flash', 'gemini-2.5-flash-lite'])
        gemini_model_label = QLabel('Model Gemini')
        self.video_gemini_model.setToolTip('Có thể nhập tên model Gemini khác.')
        discover = role(QPushButton('Cập nhật model'))
        discover.clicked.connect(self._discover_gemini_models)
        api_toggle = QToolButton(); api_toggle.setText('Cấu hình API Gemini'); api_toggle.setCheckable(True)
        api_toggle.setArrowType(Qt.RightArrow)
        api_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        api_toggle.setProperty('recognitionDisclosure', True)
        api_toggle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        api_panel = QFrame(); api_panel.setProperty("recognitionCard", True); api_layout = QVBoxLayout(api_panel); api_layout.setContentsMargins(8, 6, 8, 6); api_layout.setSpacing(4)
        api_panel.setVisible(False)
        api_toggle.toggled.connect(api_panel.setVisible)
        api_toggle.toggled.connect(lambda checked: api_toggle.setArrowType(Qt.DownArrow if checked else Qt.RightArrow))
        self.video_gemini_key = QLineEdit()
        self.video_gemini_key.setEchoMode(QLineEdit.Password)
        self.video_gemini_key.setPlaceholderText('Gemini API key (để trống nếu đã lưu)')
        key_row = QHBoxLayout()
        key_row.addWidget(self.video_gemini_key, 1)
        key_save = role(QPushButton('Lưu key'))
        key_save.setToolTip('Lưu vào Windows Credential Manager')
        key_save.clicked.connect(self._save_gemini_key)

        key_delete = role(QPushButton('Xóa key'))
        key_delete.clicked.connect(self._delete_gemini_key)

        api_layout.addLayout(key_row)
        self._gemini_key_status = QLabel('Đã lưu API key' if self._load_gemini_key() else 'Chưa lưu API key')
        self._gemini_key_status.setWordWrap(True)
        self._gemini_key_status.setProperty("recognitionMuted", True)
        api_layout.addWidget(_CompactCommandBar(key_save, key_delete))
        api_layout.addWidget(self._gemini_key_status)
        quota_button = role(QPushButton('Hạn mức API'))
        quota_button.clicked.connect(self._gemini_quota_settings)
        usage_button = role(QPushButton('Thống kê token'))
        usage_button.clicked.connect(self._gemini_usage_summary)
        api_layout.addWidget(_CompactCommandBar(discover, quota_button, usage_button))

        self.video_translation_preset = QComboBox()
        self.video_translation_preset.addItem('Phim · Hội thoại tự nhiên', 'film')
        self.video_translation_preset.addItem('Lời bài hát · Giữ cảm xúc', 'lyrics')
        self.video_translation_preset.addItem('Cổ trang · Xưng hô phù hợp', 'historical')
        self.video_translation_preset.addItem('Tài liệu · Chính xác', 'documentary')
        self.video_translation_preset.addItem('Tiên hiệp · Huyền huyễn', 'fantasy')
        self.video_translation_preset.addItem('Lồng tiếng · Dịch theo thời lượng', 'dubbing')
        self.video_translation_preset.addItem('Tùy chỉnh', 'custom')
        gemini_style_label = QLabel('Phong cách dịch')
        self.gemini_pair = _RecognitionPair((gemini_model_label, self.video_gemini_model), (gemini_style_label, self.video_translation_preset))
        translation.addWidget(self.gemini_pair)
        self.video_translation_reuse = QCheckBox("Tái sử dụng bản dịch đã hoàn thành")
        self.video_translation_reuse.setToolTip("Tùy chọn: giữ bản dịch cục bộ để dùng lại trong 7 ngày nếu nguồn, model và prompt giống hệt. HY-MT còn có thể dùng lại câu nguồn giống hệt, cùng vai và khối ngữ cảnh trong tác vụ nếu không có cảnh báo. Không lưu API key. File cache có thể tồn tại lâu hơn cho đến khi xóa thủ công.")
        translation_advanced_layout.addWidget(self.video_translation_reuse)
        translation.addWidget(disclosure('Tùy chỉnh phương thức dịch', translation_advanced))
        translation.addWidget(translation_advanced)
        self.video_translation_prompt = QPlainTextEdit()
        self.video_translation_prompt.setPlaceholderText('Prompt riêng, ví dụ: Dịch phim cổ trang; giữ tên riêng và xưng hô nhất quán. Không dịch máy móc.')
        self.video_translation_prompt.setMaximumHeight(115)
        prompt_toggle = QToolButton(); prompt_toggle.setText('Prompt riêng'); prompt_toggle.setCheckable(True)
        prompt_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        prompt_toggle.setArrowType(Qt.RightArrow)
        prompt_toggle.setProperty('recognitionDisclosure', True)
        prompt_toggle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        prompt_toggle.toggled.connect(lambda opened: prompt_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow))
        prompt_toggle.toggled.connect(self.video_translation_prompt.setVisible)
        self.video_translation_prompt.setVisible(False)
        self.video_translation_preset.currentIndexChanged.connect(lambda: prompt_toggle.setChecked(True) if self.video_translation_preset.currentData() == 'custom' else None)
        self._gemini_prompt_toggle = prompt_toggle
        self._gemini_api_panel = api_panel; self._gemini_api_toggle = api_toggle
        self.video_translate_mode.currentIndexChanged.connect(self._video_translation_mode_changed)
        check_engine = role(QPushButton('Kiểm tra kết nối'))
        check_engine.clicked.connect(self._video_check_translate)
        self.translation_actions = _CompactCommandBar(translate, check_engine)
        translation.addWidget(self.translation_actions)
        web_export = role(QPushButton('Xuất file Web'))
        web_open = role(QPushButton('Mở Gemini Web'))
        web_import = role(QPushButton('Nhập bản dịch'))
        web_export.clicked.connect(self._video_web_translation_export)
        web_open.clicked.connect(lambda: QDesktopServices.openUrl(QUrl('https://gemini.google.com/')))
        web_import.clicked.connect(self._video_web_translation_import)
        web_export.setToolTip('Xuất JSON có ID hoặc ASS có timecode; sao chép prompt vào clipboard. Không gửi API.')
        web_import.setToolTip('Đối chiếu toàn bộ ID hoặc timecode; giữ nguyên metadata hiện tại.')
        self._gemini_web_actions = _CompactCommandBar(web_export, web_open, web_import)
        translation.addWidget(self._gemini_web_actions)
        self.gemini_tools = actions(api_toggle, prompt_toggle)
        self.gemini_tools.actions.setAlignment(Qt.AlignTop)
        for button in (api_toggle, prompt_toggle):
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        for i in range(2): self.gemini_tools.actions.setStretch(i, 1)
        translation.addWidget(self.gemini_tools)
        translation.addWidget(api_panel)
        translation.addWidget(self.video_translation_prompt)
        self.video_translate_diagnostic = QLabel('Chưa kiểm tra Gemini. Nhập API key rồi chọn Kiểm tra kết nối.')
        self.video_translate_diagnostic.setProperty('recognitionMuted', True)
        self.video_translate_diagnostic.setWordWrap(True)
        translation.addWidget(self.video_translate_diagnostic)
        self._gemini_translation_widgets = [self.gemini_pair, self.gemini_tools]
        self._video_translation_mode_changed()
        section("translation", "3 · Dịch phụ đề", translate_group)
        self.video_ai_status = QLabel('Sẵn sàng. Phụ đề và video được chia sẻ với tab Video & Lồng tiếng.')
        self.video_ai_status.setProperty('recognitionMuted', True)
        self.video_ai_status.setWordWrap(True)
        layout.addWidget(self.video_ai_status)
        layout.addStretch(1)
        return w

    def _toggle_asr_advanced(self, opened):
        self.asr_advanced_panel.setVisible(bool(opened))
        self.asr_advanced_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)

    def _apply_recognition_preset(self, kind):
        from .recognition_presets import recognition_preset
        from .model_manager import inspect_model
        from .chinese_asr import inspect_asr
        from PySide6.QtCore import QSignalBlocker
        from contextlib import ExitStack
        plan = recognition_preset(kind, inspect_model, inspect_asr, current_model=self.video_asr_model.currentData())
        if plan is None:
            QMessageBox.information(self, 'Nhận dạng', 'Hãy chọn hoặc cài model Whisper trước.')
            return False
        controls = [(self.video_asr_model, plan['model']), (self.video_asr_mode, plan['mode']),
                    (self.video_asr_alignment, plan['alignment']), (self.video_asr_sensitivity, 'balanced'),
                    (self.video_asr_gap_verifier, 'none'), (self.video_asr_enhancement, 'recall_auto')]
        indexes = [(control, control.findData(value)) for control, value in controls]
        if any(index < 0 for _, index in indexes):
            QMessageBox.warning(self, 'Nhận dạng', 'Cấu hình này không tương thích với tùy chọn hiện tại.')
            return False
        checks = [(self.video_asr_gap, True), (self.video_asr_resume, True),
                  (self.video_asr_independent, False), (self.video_asr_consensus, False),
                  (self.video_asr_gap_rescan, kind != 'cpu')]
        with ExitStack() as batch:
            for control, _ in indexes + checks:
                batch.enter_context(QSignalBlocker(control))
            batch.enter_context(QSignalBlocker(self.video_source_lang))
            if plan['language'] is not None and self._recognition_content() == 'dialogue':
                self.video_source_lang.setText(plan['language'])
            for control, index in indexes:
                control.setCurrentIndex(index)
            for control, checked in checks:
                control.setChecked(checked)
        self.video_status.setText(f"Đã áp dụng {plan['label']} · {plan['model']} · {self.video_source_lang.text() or 'auto'}")
        return True

    def _recognition_content(self):
        return self.video_asr_content.currentData() if hasattr(self,'video_asr_content') and (not hasattr(self,'recognition_source_mode') or self.recognition_source_mode.currentData()=='asr') else 'dialogue'

    def _refresh_asr_verifiers(self, *_):
        from .chinese_asr import MODELS, LANGUAGES, inspect_asr
        combo=self.video_asr_gap_verifier
        music=self._recognition_content()!='dialogue'
        language=self.video_source_lang.text().strip() or 'auto'
        from .recognition_workspace import QUALITY_CHOICES
        music_labels={'adaptive':'Cân bằng · ca nhạc','fast':'Nhanh · ca nhạc','speech_first':'Chính xác · Beam 6','speech_first_speaker':'Theo người nói · không dùng cho ca nhạc','manual':'Thủ công (Beam)'}
        quality=self.video_asr_mode
        for label,value in QUALITY_CHOICES:
            index=quality.findData(value)
            if index>=0:
                quality.setItemText(index,music_labels.get(value,label) if music else label)
                quality.model().item(index).setEnabled(not music or value!='speech_first_speaker')
        if music and quality.currentData()=='speech_first_speaker':
            quality.setCurrentIndex(quality.findData('speech_first'))
        active=(self.video_asr_model.currentData() not in MODELS and
                self.video_asr_mode.currentData() in ('adaptive','batch','precise','speech_first','speech_first_speaker') and self.video_asr_gap.isChecked())
        missing=[]
        inspected={}
        for index in range(1,combo.count()):
            key=combo.itemData(index)
            info=inspect_asr(key)
            inspected[key]=info
            available=info['ready'] and language in LANGUAGES[key]
            combo.model().item(index).setEnabled(available)
            combo.setItemData(index, info['path'] if not info['ready'] else 'Ngôn ngữ không hỗ trợ' if not available else 'Model cục bộ sẵn sàng', Qt.ToolTipRole)
            if not info['ready']: missing.append(key)
            if not available and combo.currentIndex()==index: combo.setCurrentIndex(0)
        primary=self.video_asr_model
        for index in range(primary.count()):
            key=primary.itemData(index)
            if key not in MODELS: continue
            info=inspected[key] if key in inspected else inspect_asr(key)
            available=not music and info["ready"] and language in LANGUAGES[key]
            primary.model().item(index).setEnabled(available)
            label="Paraformer-zh" if key=="paraformer-zh" else "SenseVoiceSmall"
            primary.setItemText(index,label)
            primary.setItemData(index, "ONNX · " + ("thử nghiệm" if available else "thiếu model" if not info["ready"] else "không hỗ trợ ngôn ngữ"), Qt.ToolTipRole)
            if not available and primary.currentIndex()==index:
                from .recognition_presets import recognition_preset
                from .model_manager import inspect_model
                fallback = recognition_preset('cpu', inspect_model, inspect_asr)
                primary.setCurrentIndex(primary.findData(fallback['model'] if fallback else 'small'))
        local = primary.currentData() in MODELS
        fast = self.video_asr_mode.currentData() == 'fast'
        from .recognition_workspace import review_availability
        report_ok, consensus_ok = review_availability(primary.currentData(), quality.currentData(), language, music, inspected)
        for control, enabled in ((self.video_asr_independent, report_ok), (self.video_asr_consensus, consensus_ok)):
            control.setEnabled(enabled)
            if not enabled: control.setChecked(False)
        if local and self.video_asr_alignment.currentData() == 'ctc':
            self.video_asr_alignment.setCurrentIndex(self.video_asr_alignment.findData('precise'))
        for form, controls in (
            (self._asr_signal_form, (self.video_asr_alignment, self.video_asr_sensitivity,
                                     self.video_asr_enhancement, self.video_asr_glossary)),
            (self._asr_recovery_form, (self.video_asr_gap, self.video_asr_gap_rescan, combo)),
        ):
            for control in controls:
                form.setRowVisible(control, not local)
                control.setEnabled(not local)
        for key, enabled in (('smart', not local and not music), ('precision', not music)):
            self.asr_profile.model().item(self.asr_profile.findData(key)).setEnabled(enabled)
        combo.setEnabled(active)
        manual_beam = not local and self.video_asr_mode.currentData() == 'manual'
        self.video_asr_beam.setEnabled(manual_beam)
        self._asr_signal_form.setRowVisible(self.video_asr_beam, manual_beam)
        self.video_asr_mode.setEnabled(not local)
        self.video_asr_gap.setEnabled(not local and not fast)
        use_map=self.video_asr_enhancement.currentData()=='recall_auto' or self.video_asr_mode.currentData() in ('speech_first','speech_first_speaker')
        self.video_asr_gap_rescan.setEnabled(not local and not fast and self.video_asr_gap.isChecked() and use_map)
        self.video_asr_alignment.setEnabled(not local and not fast)
        self.video_asr_mode.setToolTip("ONNX dùng phân đoạn tự động riêng." if local else "Thông minh: kiểm chứng chọn lọc. Nhanh: bỏ phủ lời mở rộng. Chuyên sâu: phân vùng và kiểm chứng mở rộng. Theo ranh giới người nói: thêm Sherpa, chậm hơn. Beam thủ công: tự chọn beam. Batch CPU chỉ dùng trong công cụ benchmark.")
        if music:
            for control in (self.video_asr_alignment,self.video_asr_sensitivity,self.video_asr_enhancement,self.video_asr_gap,self.video_asr_gap_rescan,combo,self.video_asr_independent,self.video_asr_consensus):
                control.setEnabled(False)
            self.video_asr_mode.setToolTip('Nhanh/Cân bằng/Chính xác thay đổi Beam; không tự tách giọng hát hoặc đối chứng lời thoại.')
            self.asr_verifier_status.setText('Ca nhạc/Hỗn hợp: chọn Whisper. Quét và duyệt vùng thiếu sau nhận dạng; chưa tách giọng bằng model.')
            return
        if local:
            self.asr_verifier_status.setText('ONNX: phân đoạn âm thanh tự động. ' + ('Thiếu: ' + ', '.join(missing) if missing else 'Đã tìm thấy file hai model.'))
            return
        self.asr_verifier_status.setText(('Chưa có model độc lập: '+', '.join(missing)+'. Có thể dùng Whisper · hai cấu hình.') if missing else 'Đã tìm thấy file model ONNX; chưa thử suy luận.')

    def _prepare_local_asr(self, name=None):
        from .asr_setup import prepare_asr
        from .chinese_asr import inspect_asr
        if name is None:
            labels=['Paraformer-zh · INT8','SenseVoiceSmall · INT8','Zipformer VI · INT8 (đối chứng)']
            choice,ok=QInputDialog.getItem(self,'Model ASR','Chọn model tải hoặc kiểm tra:',labels,0,False)
            if not ok: return
            name=('paraformer-zh','sensevoice','zipformer-vi')[labels.index(choice)]
        ready=inspect_asr(name)['ready']
        repair=False
        if ready:
            actions=['Kiểm tra offline','Tải lại và sửa model']
            action,ok=QInputDialog.getItem(self,'Model ASR','Chọn thao tác:',actions,0,False)
            if not ok: return
            repair=action==actions[1]
        if (not ready or repair) and QMessageBox.question(self,'Tải model ASR',f'Tải {name} từ GitHub Sherpa-ONNX? Chỉ cần Internet khi tải.',QMessageBox.Yes | QMessageBox.No)!=QMessageBox.Yes: return
        def done(info):
            self._refresh_asr_verifiers()
            QMessageBox.information(self,'Model ASR',f'{name}: kiểm tra suy luận trên tín hiệu im lặng thành công. Chưa đo độ chính xác lời thoại.')
        self._run_async(prepare_asr,name,allow_network=not ready or repair,repair=repair,success=done)

    def _video_fullscreen(self):
        """Reparent the scene and fit its actual viewport after fullscreen layout settles."""
        if getattr(self, '_fullscreen_dialog', None) is not None:
            self._fullscreen_dialog.accept()
            return
        dialog = QDialog(self)
        dialog.setAttribute(Qt.WA_QuitOnClose, False)
        self._fullscreen_dialog = dialog
        self.video_widget.on_play_pause = self._video_toggle_play
        self.video_widget.on_fullscreen_toggle = dialog.accept
        QShortcut(QKeySequence('Space'), dialog, activated=self._video_toggle_play)
        QShortcut(QKeySequence('Escape'), dialog, activated=dialog.accept)
        QShortcut(QKeySequence('Left'), dialog, activated=lambda: self.video_player.setPosition(max(0, self.video_player.position()-5000)))
        QShortcut(QKeySequence('Right'), dialog, activated=lambda: self.video_player.setPosition(min(self._video_project_duration(), self.video_player.position()+5000)))
        dialog.setWindowTitle('VNVoice · Video toàn màn hình')
        dialog.setObjectName('videoFullscreenDialog')
        dialog.setStyleSheet('QDialog#videoFullscreenDialog { background: black; }')
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(0, 0, 0, 0)
        old_layout = self.video_widget.parentWidget().layout()
        old_index = old_layout.indexOf(self.video_widget)
        old_layout.removeWidget(self.video_widget)
        old_layout.removeWidget(self.video_external_controls)
        self.video_external_controls.setParent(None)
        self.video_widget.setParent(None)
        self.video_widget._fullscreen_mode = True
        self.video_widget.setMinimumSize(0, 0)
        self.video_widget.setMaximumSize(16777215, 16777215)
        self.video_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.video_widget, 1)
        self.video_external_controls.setStyleSheet(preview_transport_style(self.preferences['theme'], self.preferences.get('custom_theme'), fullscreen=True))
        self.video_full_button.setIcon(studio_preview_icon('exit_fullscreen'))
        self.video_full_button.setToolTip('Thoát toàn màn hình (Esc)')
        self.video_widget.set_controls(self.video_external_controls)
        dialog.showFullScreen()
        # QGraphicsView fitInView must run AFTER the fullscreen viewport has its final size.
        QTimer.singleShot(0, lambda: self.video_widget.fitInView(
            self.video_widget.canvas.sceneRect(), Qt.KeepAspectRatio))
        try:
            dialog.exec()
        finally:
            self._fullscreen_dialog = None
            self.video_widget.on_fullscreen_toggle = self._video_fullscreen
            self.video_widget.detach_controls()
            layout.removeWidget(self.video_widget)
            self.video_widget.setParent(None)
            self.video_widget._fullscreen_mode = False
            self.video_widget.setMinimumSize(320, 180)
            self.video_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.video_external_controls.setMinimumWidth(0)
            self.video_external_controls.setMaximumWidth(16777215)
            self.video_external_controls.setStyleSheet(preview_transport_style(self.preferences['theme'], self.preferences.get('custom_theme')))
            self.video_full_button.setIcon(studio_preview_icon('fullscreen'))
            self.video_full_button.setToolTip('Toàn màn hình (Esc để thoát)')
            old_layout.insertWidget(old_index, self.video_widget, 0)
            old_layout.insertWidget(old_index + 1, self.video_external_controls, 0)
            self.video_external_controls.show()
            self.video_widget.show()
            dialog.deleteLater()  # The reusable video and controls have already been detached.
            QTimer.singleShot(0, self.video_widget._fit_height)
            QTimer.singleShot(0, lambda: self.video_widget.fitInView(
                self.video_widget.canvas.sceneRect(), Qt.KeepAspectRatio))

    def _video_snap_region(self):
        target=getattr(self.video_widget, '_output_target', None)
        if target and target[1]>target[0]:
            from .frame_preview_geometry import caption_guide
            return caption_guide(getattr(self.video_widget, '_portrait_safe_preset', 'social'))
        return None

    def _video_begin_overlay_drag(self):
        row = getattr(self, '_video_active_caption_row', -1)
        if self._queue_active or self.queue or row < 0 or row != self._video_selected_row() or self.pro_timeline.canvas.locked:
            self.video_status.setText('Chọn câu đang hiển thị và mở khóa Timeline để kéo phụ đề.')
            return False
        self.video_player.pause()
        return True

    def _video_begin_overlay_resize(self):
        if not self._video_begin_overlay_drag(): return None
        row = self._video_selected_row()
        return (self.video_font.value(), row, self.video_source.text(), self.video_cues.item(row, 2), self.video_cues.rowCount())

    @committed_edit
    def _video_finish_overlay_resize(self, state, size):
        original, row, source, item, count = state
        if (self._queue_active or self.queue or self.pro_timeline.canvas.locked
                or self.video_font.value() != original or self.video_source.text() != source
                or self.video_cues.rowCount() != count or self._video_selected_row() != row
                or getattr(self, '_video_active_caption_row', -1) != row
                or self.video_cues.item(row, 2) is not item):
            self._video_update_style_preview(); return False
        if size != original:
            self.video_font.setValue(size)
            self._video_autosave_session()
            self.video_status.setText(f'Đã đổi cỡ chữ chung toàn dự án: {size}.')
        self._video_update_style_preview()
        return True

    def _video_toggle_output_preview(self):
        if self._queue_active or self.queue: return
        combo=self.video_output_frame
        from .frame_preview_geometry import next_portrait_frame
        target=next_portrait_frame(combo.currentData(),getattr(self,'_last_portrait_frame',None))
        index=combo.findData(target)
        if index>=0: combo.setCurrentIndex(index)

    def _video_sync_output_preview(self,*_):
        target=self.video_output_frame.currentData(); fit=self.video_frame_fit.currentData()
        if target is not None: self._last_portrait_frame=tuple(target)
        self.video_frame_fit.setEnabled(target is not None)
        self.video_widget.set_output_frame(target,fit)
        self.video_layout_button.setText('9:16' if target is None else 'Nguồn')
        self.video_layout_button.setToolTip('Chuyển sang 9:16' if target is None else 'Trở về khung nguồn')
        self._video_update_style_preview()
        self._video_autosave_session()

    def _video_show_output_layout(self):
        if self._queue_active or self.queue:
            self.video_status.setText('Dừng tác vụ trước khi chỉnh bố cục.'); return
        from .frame_preview_dialog import show_frame_preview
        from .frame_preview_geometry import caption_scope_rows
        row=self._video_selected_row(); caption=None; apply_position=None; scopes=None
        if row>=0 and not self.pro_timeline.canvas.locked and self.video_wrap_mode.currentData()!='vertical':
            item=self.video_cues.item(row,2); pos=self.video_cues.item(row,3)
            if item is not None and pos is not None:
                try:
                    x,y=map(int,pos.text().split(',')); start_ms=parse_time(self.video_cues.item(row,0).text()); end_ms=parse_time(self.video_cues.item(row,1).text()); duration=end_ms-start_ms
                    caption=dict(text=item.text(),landscape_text=self._video_format_caption_lines(item.text()),position=(x,y),style=self._video_style(),duration=max(0,(end_ms//10-(start_ms+9)//10)*10))
                    table=self.video_cues; count=table.rowCount(); source=self.video_source.text()
                    selected={i.row() for i in table.selectedItems()}
                    groups={key:caption_scope_rows(row,selected,count,key) for key in ('current','selected','all')}
                    snapshot={r:(table.item(r,2),table.item(r,3),table.item(r,3).text() if table.item(r,3) else None) for r in groups['all']}
                    scopes=[(key,label,len(groups[key])) for key,label in [('current','Câu hiện tại'),('selected','Các câu đã chọn'),('all','Toàn bộ phụ đề')]]
                    original_size=self.video_font.value()
                    @committed_edit
                    def apply_position(owner,x,y,scope,size=None):
                        rows=groups[scope] if scope else ()
                        if (self._queue_active or self.queue or self.pro_timeline.canvas.locked or self.video_source.text()!=source or self.video_font.value()!=original_size or table.rowCount()!=count or any(table.item(r,2) is not snapshot[r][0] or table.item(r,3) is not snapshot[r][1] or table.item(r,3) is None or table.item(r,3).text()!=snapshot[r][2] for r in rows)):
                            QMessageBox.warning(self,'Bố cục phụ đề','Dữ liệu đã thay đổi hoặc Timeline bị khóa. Mở lại bố cục trước khi lưu.'); return False
                        for r in rows: table.item(r,3).setText(f'{x},{y}')
                        if rows: self.video_x.setValue(x); self.video_y.setValue(y)
                        if size is not None: self.video_font.setValue(size)
                        if rows and row in rows:
                            position=self.video_player.position()
                            if not start_ms <= position < end_ms:
                                self._video_seek_to(start_ms+(end_ms-start_ms)//2)
                        self._video_update_style_preview(); self._video_autosave_session()
                        self.video_status.setText(f'Đã đồng bộ vị trí {len(rows)} câu' + (' và cỡ chữ chung.' if size is not None else '.'))
                        return True
                    commit_position = apply_position
                    apply_position = lambda x,y,scope,size=None: commit_position(self,x,y,scope,size)
                except (ValueError,AttributeError): pass
        target=self.video_output_frame.currentData()
        show_frame_preview(self,self.video_player,target,self.video_frame_fit,True,size_combo=self.video_output_frame,caption=caption,on_position=apply_position,scopes=scopes,on_applied=self._video_sync_output_preview)

    def _video_overlay_moved(self, x, y):
        if not hasattr(self, 'video_x'): return
        if getattr(self, '_video_active_caption_row', -1) != self._video_selected_row():
            self._video_refresh_caption_at(self.video_player.position())
            return  # Never apply an active overlay drag to a different selected cue.
        self.video_x.blockSignals(True); self.video_y.blockSignals(True)
        from .overlay_geometry import normalized_position
        scene_height = self.video_widget.canvas.sceneRect().height()
        nx, ny = normalized_position(x, y, scene_height)
        self.video_x.setValue(nx); self.video_y.setValue(ny)
        self.video_x.blockSignals(False); self.video_y.blockSignals(False)
        self._video_apply_position(scope_override='current')

    def _video_update_style_preview(self, *_):
        """Never reveal a selected cue outside its real media timestamp."""
        if not hasattr(self, 'video_overlay') or not hasattr(self, 'video_player'):
            return
        self._video_refresh_caption_at(self.video_player.position())

    def _video_refresh_caption_at(self, position):
        """Only an active [start, end) cue may be drawn on the video."""
        row = -1
        timeline = getattr(self, 'pro_timeline', None)
        drag = timeline.canvas.drag if timeline is not None else None
        group = getattr(timeline.canvas, 'group_drag', None) if timeline is not None else None
        indexed = False
        if drag or group:
            if hasattr(self, '_drag_caption_row'):
                row = self._drag_caption_row(position, drag, group)
                indexed = True
        elif hasattr(self, '_indexed_caption_row'):
            self._drag_index = None
            row = self._indexed_caption_row(position)
            indexed = True
        for i in range(0 if indexed else self.video_cues.rowCount()):
            try:
                start = parse_time(self.video_cues.item(i, 0).text())
                end = parse_time(self.video_cues.item(i, 1).text())
                if drag and i == drag[0]:
                    start, end = drag[5]
                elif group and i in group[0]:
                    start += group[3]; end += group[3]
                if start <= position < end:
                    row = i
                    break
            except (ValueError, AttributeError):
                continue
        self._video_active_caption_row = row
        if row < 0:
            self._video_draw_caption('')
            return
        item = self.video_cues.item(row, 2)
        if item is None:
            self._video_draw_caption('')
            return
        self._video_draw_caption(item.text(), row=row)


    def _video_caption_policy(self):
        policy = dict(width_percent=self.video_wrap_limit.value(), max_lines=self.video_wrap_lines.value(),
                      mode=self.video_wrap_mode.currentData(), punctuation=self.video_wrap_punctuation.isChecked())
        if policy['mode'] == 'vertical':
            policy.update(vertical_max_columns=self.video_vertical_columns.currentData(),
                          vertical_rows=self.video_vertical_rows.value(), vertical_direction=self.video_vertical_direction.currentData(),
                          vertical_gap=self.video_vertical_gap.value(), vertical_auto_fit=self.video_vertical_fit.isChecked(),
                          vertical_height_percent=self.video_vertical_height.value(),
                          vertical_unit=self.video_vertical_unit.currentData(),
                          vertical_align=self.video_vertical_align.currentData(),
                          vertical_row_gap=self.video_vertical_row_gap.value(), vertical_break=self.video_vertical_break.currentData())
        return policy

    def _video_format_caption_lines(self, text):
        from .production_caption import format_caption, qt_measure
        style = self._video_style()
        policy = self._video_caption_policy()
        key = (text, tuple(sorted(policy.items())), tuple(sorted(style.items())))
        cached = getattr(self, '_caption_presentation_cache', None)
        if cached is None:
            cached = self._caption_presentation_cache = {}
        if key not in cached:
            if len(cached) >= 256: cached.clear()
            cached[key] = format_caption(text, policy, style, None if policy['mode'] == 'vertical' else qt_measure(style))
        return cached[key]

    def _video_presentation_cues(self, cues, *, plain=False, portrait=False):
        if portrait and self.video_wrap_mode.currentData() != 'vertical':
            return list(cues)  # shared portrait wrap happens in write_ass
        if plain and self.video_wrap_mode.currentData() == 'vertical':
            return list(cues)
        from .production_caption import presentation_cues
        return presentation_cues(cues, self._video_caption_policy(), self._video_style())

    def _video_draw_caption(self, text, *, row=None):
        if not hasattr(self, 'video_overlay') or self.video_overlay.dragging: return
        policy = self._video_caption_policy()
        columns, pitch, row_step = (), 0, 0
        fitted_size = self.video_font.value()
        if policy['mode'] == 'vertical':
            from .production_caption import vertical_plan, vertical_row_capacity
            style = self._video_style()
            plan = vertical_plan(text, policy, style)
            columns, pitch, fitted_size = plan.columns, plan.pitch, plan.font_size
            row_step = plan.row_step
            lengths = [len(col.split('\n')) for col in columns]
            summary = f'{len(columns)} cột · cỡ {fitted_size}' if columns else 'Chưa có nội dung'
            detail = f'Đơn vị dài nhất/cột: {max(lengths, default=0)}. Cỡ chữ thiết lập: {style["font_size"]}.'
            if plan.overflow:
                summary = '⚠ Vượt vùng chữ'
                detail += ' Chia câu, giảm cỡ chữ hoặc tăng vùng chữ.'
            elif lengths and max(lengths) > vertical_row_capacity(policy, style):
                detail += ' Dài hơn mục tiêu mỗi cột.'
            if self.video_vertical_summary.text() != summary:
                self.video_vertical_summary.setText(summary)
            if self.video_vertical_summary.toolTip() != detail:
                self.video_vertical_summary.setToolTip(detail)
        else:
            target = getattr(self.video_widget, '_output_target', None)
            if target and target[1] > target[0]:
                from .portrait_caption import portrait_fit
                duration = 2000
                if row is not None and row >= 0:
                    try: duration = max(0, (parse_time(self.video_cues.item(row,1).text())//10-(parse_time(self.video_cues.item(row,0).text())+9)//10)*10)
                    except (ValueError, AttributeError): pass
                portrait_source_text = text
                text, fitted_size, _ = portrait_fit(text, self._video_style(), duration)
                portrait_duration = duration
            else:
                text = self._video_format_caption_lines(text)
        color = caption_color(self.video_color.text(), '#FFFFFF')
        font = self.video_font_name.currentFont()
        from .live_frame import position_scale
        target=getattr(self.video_widget,'_output_target',None)
        frame_scale=position_scale(target) if target else 1.
        font.setPixelSize(max(1,round(fitted_size*frame_scale)))
        if columns:
            pitch=round(pitch*frame_scale); row_step=round(row_step*frame_scale)
        font.setBold(False)  # Match the regular-weight ASS export style.
        progress = None
        motion_scale, motion_opacity = 1.0, 1.0
        motion_timing = None
        if text.strip() and (self.video_karaoke.isChecked() or self.video_motion.currentData() != "none"):
            row = self._video_selected_row() if row is None else row
            if row >= 0:
                try:
                    start = parse_time(self.video_cues.item(row,0).text())
                    end = parse_time(self.video_cues.item(row,1).text())
                    timeline = getattr(self, 'pro_timeline', None)
                    drag = getattr(timeline.canvas, 'drag', None) if timeline is not None else None
                    group = getattr(timeline.canvas, 'group_drag', None) if timeline is not None else None
                    if drag and row == drag[0]:
                        start, end = drag[5]
                    elif group and row in group[0]:
                        start += group[3]; end += group[3]
                    from .caption_motion import motion_at, ass_cue_bounds
                    motion_start, motion_end = ass_cue_bounds(start, end)
                    duration = max(0, motion_end-motion_start)
                    motion_elapsed = self.video_player.position()-motion_start
                    if self.video_karaoke.isChecked() and self.video_wrap_mode.currentData() != 'vertical':
                        from .karaoke_clock import karaoke_phase
                        progress = karaoke_phase(text, duration, motion_elapsed)
                    motion_scale, motion_opacity = motion_at(self.video_motion.currentData(), duration, motion_elapsed, self.video_motion_strength.value())
                    motion_timing = (duration, motion_elapsed)
                except (ValueError,AttributeError): pass
        x, y = self.video_x.value(), self.video_y.value()
        if row is not None and row >= 0:
            try: x,y = map(int,self.video_cues.item(row,3).text().split(','))
            except (ValueError,AttributeError): pass
        if target and self.video_wrap_mode.currentData()!='vertical':
            from .frame_preview_geometry import project_caption_position
            duration=motion_timing[0] if motion_timing else 2000
            if row is not None and row>=0 and not motion_timing:
                try: duration=max(0,parse_time(self.video_cues.item(row,1).text())-parse_time(self.video_cues.item(row,0).text()))
                except (ValueError,AttributeError): pass
            if target[1]>target[0]:
                duration=portrait_duration
            nx,ny=project_caption_position(x,y,target,portrait_source_text if target[1]>target[0] else text,self._video_style(),duration)
            x,y=nx*1920,ny*1080
        if motion_timing is not None:
            from .caption_motion import position_at
            motion_x_scale=1920/608 if target and target[1]>target[0] else 1.
            x, y = position_at(self.video_motion.currentData(), *motion_timing, x/motion_x_scale, y, self.video_motion_strength.value())
            x*=motion_x_scale
        scene_height = self.video_widget.canvas.sceneRect().height()
        self.video_overlay.set_caption(text, x, y * scene_height / 1080,
                                       font, color, self.video_outline.value()*frame_scale, self.video_shadow.value()*frame_scale,
                                       progress, caption_color(self.video_highlight.text(), '#FFD700'),
                                       self.video_karaoke_effect.currentData(), caption_color(self.video_outline_color.text(), '#000000'), motion_scale, motion_opacity,
                                       self.video_surface.currentData(), caption_color(self.video_surface_color.text(), '#55CCFF'),
                                       columns=columns, column_pitch=pitch, column_align=policy.get("vertical_align", "middle"), row_step=row_step)
        if hasattr(self, "video_cc_button") and not self.video_cc_button.isChecked():
            self.video_overlay.setVisible(False)

    def _video_autosave_session(self, *, strict=False):
        """Atomically persist editable video-session data, never API secrets."""
        if not hasattr(self, 'video_cues') or not hasattr(self, 'video_source'):
            return
        from .video_session_recovery import save_snapshot
        from datetime import datetime, timezone
        if getattr(self, "_video_recovering", False):
            if strict: raise ValueError('Đang khôi phục phiên; chưa thể lưu giao dịch.')
            return
        target = self._session_snapshot_file
        rows = []
        for r in range(self.video_cues.rowCount()):
            rows.append([self.video_cues.item(r, c).text() if self.video_cues.item(r, c) else ''
                         for c in range(self.video_cues.columnCount())])
        payload = {
            'schema': 1,
            'saved_at': datetime.now(timezone.utc).isoformat(),
            'video': self.video_source.text().strip(),
            'narration': self.video_narration.text().strip(),
            'subtitle_path': self.video_srt.text().strip(),
            'position_ms': int(self.video_player.position()),
            'rows': rows,
            'dialogue_ids': list(self._dialogue_ids()),
            'dubbing_provenance': getattr(self, '_production_dub_stamp', None),
            'speech_map': getattr(self, '_speech_map_stamp', None),
            'voice_bindings': getattr(self, '_video_saved_voice_bindings', {}),
            'dub_pronunciation': self.video_dub_pronunciation.isChecked(),
            'output_frame': self.video_output_frame.currentData() if hasattr(self, 'video_output_frame') else None,
            'frame_fit': self.video_frame_fit.currentData() if hasattr(self, 'video_frame_fit') else 'contain',
            'caption_font_size': self.video_font.value() if hasattr(self, 'video_font') else 54,
        }
        from .speaker_report import encode_session_evidence
        try:
            saved = getattr(self, '_speaker_report_snapshot', None)
            if saved:
                encoded = encode_session_evidence(payload['video'], self._video_collect_cues(), saved)
                if encoded: payload['speaker_diagnostics'] = encoded
        except (OSError, ValueError, TypeError, AttributeError): pass
        link=getattr(self,'_alignment_translation_link',None)
        if link:
            from .cue_alignment import encode_source_link
            try:
                encoded=encode_source_link(link,payload['video'],self._video_collect_cues())
                if encoded: payload['alignment_source']=encoded
            except (OSError,ValueError,TypeError,AttributeError): pass
        # Do not overwrite a useful previous session with a blank workspace.
        if not any((payload['video'], payload['narration'], payload['subtitle_path'], rows)):
            return
        try:
            save_snapshot(target, payload)
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            logging.warning('VNVoice session autosave failed: %s', exc)
            if strict: raise

    def _video_offer_recovery(self):
        """Offer recovery once after startup; do not silently replace the current project."""
        from .video_session_recovery import load_snapshot, backup_path
        if not hasattr(self, 'video_cues') or not any(p.is_file() for p in (self._session_snapshot_file, backup_path(self._session_snapshot_file))):
            self.statusBar().showMessage('Không có phiên video đã lưu.', 5000)
            return
        if any(field.text().strip() for field in (self.video_source, self.video_narration, self.video_srt)) or self.video_cues.rowCount():
            self.statusBar().showMessage('Hãy mở workspace video trống trước khi khôi phục.', 5000)
            return
        logging.info('Manual video session recovery requested')
        try:
            data, from_backup = load_snapshot(self._session_snapshot_file)
            if QMessageBox.question(self, 'Khôi phục phiên làm việc',
                ('Tìm thấy bản dự phòng hợp lệ. ' if from_backup else 'Tìm thấy bản tự lưu gần nhất. ') +
                'Khôi phục nội dung và timecode?\n'
                'Tác vụ AI đang chạy sẽ không tự tiếp tục.',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes) != QMessageBox.Yes:
                return
            self._video_recovering = True
            self.video_source.setText(str(data.get('video', '')))
            if data.get('still_image'):
                self.statusBar().showMessage('Phiên cũ có ảnh/slideshow: vui lòng mở tệp đó trong tab Ghép video & audio.', 8000)
            self._video_open_preview()
            self.video_narration.setText(str(data.get('narration', '')))
            self.video_srt.setText(str(data.get('subtitle_path', '')))
            rows = data.get('rows', [])
            ids = normalize_ids(data.get('dialogue_ids'), len(rows))
            self.video_cues.blockSignals(True)
            try:
                self.video_cues.setRowCount(0)
                for row, uid in zip(rows, ids):
                    if not isinstance(row, list):
                        continue
                    r = self.video_cues.rowCount()
                    self.video_cues.insertRow(r)
                    for c, value in enumerate(row[:self.video_cues.columnCount()]):
                        item = QTableWidgetItem(str(value))
                        if c == 0: item.setData(Qt.UserRole + 96, uid)
                        if c < 4: item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                        self.video_cues.setItem(r, c, item)
            finally:
                self.video_cues.blockSignals(False)
            self._invalidate_caption_index()
            from .cue_alignment import decode_source_link
            self._alignment_translation_link=decode_source_link(data.get('alignment_source'),self.video_source.text().strip(),self._video_collect_cues())
            from .speaker_report import decode_session_evidence
            self._speaker_report_snapshot = decode_session_evidence(
                self.video_source.text().strip(), self._video_collect_cues(), data.get('speaker_diagnostics'))
            self.video_dub_pronunciation.setChecked(data.get('dub_pronunciation', False))
            if 'output_frame' in data:
                value = data['output_frame']
                index = self.video_output_frame.findData(tuple(value) if value else None)
                if index >= 0: self.video_output_frame.setCurrentIndex(index)
            index = self.video_frame_fit.findData(data.get('frame_fit'))
            if index >= 0: self.video_frame_fit.setCurrentIndex(index)
            if type(data.get('caption_font_size')) is int:
                self.video_font.setValue(data['caption_font_size'])
            self._video_sync_output_preview()
            self._production_dub_stamp = data.get('dubbing_provenance')
            self._speech_map_stamp = data.get('speech_map')
            bindings = data.get('voice_bindings', {})
            if isinstance(bindings, dict):
                self._video_saved_voice_bindings = {k:v for k,v in bindings.items() if isinstance(k,str) and isinstance(v,str)}
            self._video_seek_to(max(0, int(data.get('position_ms', 0))))
            self._timeline_refresh()
            self._video_refresh_speaker_voices()
            self.video_status.setText(f'Đã khôi phục {len(rows)} dòng phụ đề từ ' + ('bản dự phòng.' if from_backup else 'bản tự lưu.'))
        except (OSError, ValueError, TypeError, KeyError) as exc:
            logging.warning('VNVoice session recovery failed: %s', exc)
            QMessageBox.warning(self, 'Khôi phục phiên', 'Không thể hoàn tất khôi phục phiên. Hãy kiểm tra nhật ký và bản dự phòng.')
        finally:
            self._video_recovering = False

    def _video_audit_source_audio(self):
        from .media_compatibility import audit_source_audio
        source = self.video_source.text().strip()
        if not Path(source).is_file():
            QMessageBox.warning(self, 'Kiểm tra audio', 'Chọn video nguồn trước.'); return
        def done(result):
            msg = ('Phát hiện cảnh báo SBR. Nên chuẩn hóa AAC-LC và nghe đối chứng.' if result['sbr_warning'] else ('Giải mã audio có cảnh báo; chưa thể xác nhận nguồn hoàn toàn hợp lệ.' if result['other_warning'] else 'Giải mã audio hoàn tất; không phát hiện cảnh báo Reserved SBR.'))
            warnings = result.get('aac_warnings', [])
            if warnings:
                msg = 'Phát hiện cảnh báo giải mã AAC: ' + ', '.join(warnings) + '. Nên kiểm tra bản AAC-LC và nghe đối chứng; không bảo đảm phục hồi lời đã mất.'
            if result['other_warning']: msg += '\nCó cảnh báo khác; xem chi tiết.'
            if result['diagnostic']: msg += '\n' + result['diagnostic']
            QMessageBox.information(self, 'Kiểm tra audio', msg)
        self.enqueue(audit_source_audio, source, cancel=self.cancel_event, progress=lambda a,b,c:self.progress_signal.emit(a,b,c), success=done)

    def _video_normalize_source_audio(self):
        from .media_compatibility import normalize_video_audio
        source = self.video_source.text().strip()
        if not Path(source).is_file():
            QMessageBox.warning(self, 'Tương thích âm thanh', 'Chọn video nguồn trước.'); return
        target, _ = QFileDialog.getSaveFileName(self, 'Lưu bản video tương thích', str(Path(source).with_name(Path(source).stem + '_AAC_LC.mp4')), 'Video MP4 (*.mp4)')
        if not target: return
        target = str(Path(target).with_suffix('.mp4'))
        def done(report):
            note = '\nNguồn có cảnh báo giải mã; nghe kiểm tra vì dữ liệu hỏng không thể phục hồi hoàn toàn.' if report['source_warning'] else ''
            QMessageBox.information(self, 'Tương thích âm thanh', 'Đã tạo: ' + report['path'] + note + '\nNạp file mới thủ công nếu muốn sử dụng; dự án hiện tại không bị đổi nguồn.')
        self.enqueue(normalize_video_audio, source, target, cancel=self.cancel_event, progress=lambda a,b,c:self.progress_signal.emit(a,b,c), success=done)

    def _video_project_duration(self):
        session = getattr(self, '_video_proxy_session', None)
        if getattr(self, '_video_proxy_active', False) and session:
            return session.duration_ms
        return self.video_player.duration()

    def _video_detach_proxy(self, clear=False):
        self._video_proxy_active = False
        if clear: self._video_proxy_session = None
        if hasattr(self, 'video_proxy_button'): self.video_proxy_button.setText('Proxy')

    def _video_switch_proxy(self, enabled):
        session = getattr(self, '_video_proxy_session', None)
        if not session: return False
        if enabled and not session.valid(self.video_source.text().strip()):
            self._video_detach_proxy(clear=True)
            QMessageBox.warning(self,'Proxy','Nguồn hoặc proxy đã thay đổi. Hãy tạo lại proxy.')
            return False
        pos = getattr(self,'_video_pending_seek',None)
        if pos is None: pos = self.video_player.position()
        self._video_proxy_active = enabled
        self.video_player.stop()
        self.video_proxy_button.setText('Proxy ✓' if enabled else 'Proxy')
        self.video_player.setSource(QUrl())
        self._video_pending_seek = pos
        self.video_player.setSource(QUrl.fromLocalFile(session.proxy if enabled else session.source))
        return True

    def _video_create_proxy(self):
        from .video_proxy import create_preview_proxy
        from .proxy_session import ProxySession
        source = self.video_source.text().strip()
        if not Path(source).is_file():
            QMessageBox.warning(self, 'Proxy', 'Chọn video nguồn trước.'); return
        if not self._video_open_preview(): return
        if self._video_proxy_active:
            self._video_switch_proxy(False); return
        if self._video_proxy_session and self._video_proxy_session.valid(source):
            self._video_switch_proxy(True); return
        source = str(Path(source).resolve())
        duration = self.video_player.duration()
        if duration <= 0:
            QMessageBox.information(self,'Proxy','Đợi video nguồn nạp xong trước khi tạo proxy.'); return
        quality, ok = QInputDialog.getItem(self, 'Chất lượng proxy', 'Độ phân giải tối đa:', ['360p – Nhẹ', '540p – Cân bằng', '720p – Chi tiết'], 1, False)
        if not ok: return
        resolution = int(quality[:3])
        target, _ = QFileDialog.getSaveFileName(self, 'Tạo proxy xem trước', str(Path(source).with_name(Path(source).stem+'_proxy.mp4')), 'Video MP4 (*.mp4)')
        if not target: return
        target = str(Path(target).with_suffix('.mp4'))
        def done(report):
            # A queued job may finish after the project changed. Never attach to a different project.
            if source != getattr(self,'_video_loaded_path',None) or source != str(Path(self.video_source.text().strip()).resolve()):
                QMessageBox.information(self,'Proxy','Đã tạo proxy riêng; dự án hiện tại đã thay đổi.'); return
            try: session = ProxySession.from_report(report, source, duration)
            except (OSError,ValueError,KeyError) as exc:
                QMessageBox.warning(self,'Proxy',str(exc)+' Proxy đã lưu nhưng không được gắn vào Timeline.')
                self._video_preview_proxy_file(report['path']); return
            self._video_proxy_session = session
            if QMessageBox.question(self,'Proxy thử nghiệm','Bật proxy trong Preview? Nguồn xuất và thumbnail vẫn dùng video gốc. Nhấn Proxy lần nữa để quay lại.') == QMessageBox.Yes:
                self._video_switch_proxy(True)
        self.enqueue(create_preview_proxy, source, target, resolution=resolution, cancel=self.cancel_event, progress=lambda a,b,c:self.progress_signal.emit(a,b,c), success=done)

    def _video_preview_proxy_file(self, path):
        self.video_player.pause(); self.player_panel.pause()
        dlg = QDialog(self); dlg.setWindowTitle('Proxy xem trước độc lập'); dlg.resize(820,500)
        layout = QVBoxLayout(dlg)
        layout.addWidget(QLabel('Không gắn vào Timeline; nguồn dự án vẫn giữ nguyên.'))
        screen = QVideoWidget(dlg); layout.addWidget(screen,1)
        preview = AudioPreview(dlg); layout.addWidget(preview)
        preview.wave.hide(); preview.path = path; preview.caption.setText(Path(path).name)
        preview.player.setVideoOutput(screen); preview.player.setSource(QUrl.fromLocalFile(path))
        preview.player.errorOccurred.connect(lambda _e,msg: preview.caption.setText('Không phát được proxy: '+str(msg)))
        try: dlg.exec()
        finally: preview.player.stop(); preview.player.setSource(QUrl()); dlg.deleteLater()

    def _video_path_row(self, edit, kind):
        row = QHBoxLayout(); row.addWidget(edit,1)
        btn = QPushButton('Duyệt…')
        def browse():
            if kind == 'save':
                path,_ = QFileDialog.getSaveFileName(self,'Xuất MP4',edit.text() or str(self._named_export(self.video_source.text(), 'Render', '.mp4')),'Video MP4 (*.mp4)')
            else:
                filters = {'video':'Video (*.mp4 *.mkv *.mov *.avi *.webm)',
                           'audio':'Âm thanh (*.wav *.mp3 *.m4a *.flac)',
                           'srt':'Phụ đề (*.srt *.ass *.ssa *.vtt *.lrc)'}
                path,_ = QFileDialog.getOpenFileName(self,'Chọn file', '', filters[kind])
            if not path: return
            edit.setText(path)
            if kind == 'video': self._video_open_preview()
            if kind == 'srt': self._video_load_srt(path)
        btn.clicked.connect(browse); row.addWidget(btn)
        if kind in ('video', 'audio', 'srt'):
            # Integrated trailing clear action: no fourth control after Browse.
            # The source-aware handler still asks for confirmation when clearing
            # video/subtitles would discard derived session data.
            pixmap = QPixmap(20, 20)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setPen(QPen(QColor('#8fa6c5'), 1.7, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(6, 6, 14, 14)
            painter.drawLine(14, 6, 6, 14)
            painter.end()
            clear_action = edit.addAction(QIcon(pixmap), QLineEdit.TrailingPosition)
            clear_action.setObjectName('clearSource_' + kind)
            clear_action.setToolTip('Bỏ nguồn khỏi dự án (không xóa file trên ổ đĩa)')
            clear_action.setVisible(bool(edit.text().strip()))
            edit.textChanged.connect(
                lambda text, action=clear_action: action.setVisible(bool(text.strip()))
            )
            clear_action.triggered.connect(
                lambda checked=False, source_kind=kind, field=edit:
                    self._video_clear_source(source_kind, field)
            )
            edit.setToolTip('Nhấn × bên trong ô để bỏ nguồn khỏi dự án; file gốc được giữ nguyên')
        return row

    def _video_clear_source(self, kind, edit):
        """Detach a selected source without deleting its disk file."""
        if hasattr(self, 'video_player') and kind == 'video':
            if self.video_cues.rowCount():
                answer = QMessageBox.question(self, 'Bỏ video nguồn',
                    'Bỏ video sẽ làm mới danh sách phụ đề và phân vai hiện tại. Tiếp tục?',
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                if answer != QMessageBox.Yes:
                    return
            self._video_reset_session()
            self.video_narration.clear()
            self._video_loaded_path = None
            self._video_detach_proxy(clear=True)
            self._video_pending_seek = None
            self.video_player.setSource(QUrl())
            self.video_preview_state.setText('Chưa chọn video')
        elif kind == 'srt':
            if self.video_cues.rowCount():
                answer = QMessageBox.question(self, 'Bỏ phụ đề',
                    'Xóa phụ đề đang nạp khỏi phiên làm việc (không xóa file gốc)?',
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                if answer != QMessageBox.Yes:
                    return
            self.video_cues.setRowCount(0)
            self._alignment_translation_link = None
            self._dialogue_dub_stamp = None
            self._production_dub_stamp = None
            self._video_saved_voice_bindings = {}
            self._video_cast_profiles = []
            if hasattr(self, 'video_voice_bindings'):
                self._video_refresh_speaker_voices()
            self._video_draw_caption('')
        edit.clear()
        if hasattr(self, 'video_status'):
            self.video_status.setText('Đã bỏ nguồn khỏi phiên làm việc; file trên ổ đĩa được giữ nguyên.')

    def _video_reset_session(self):
        """Clear all subtitle state when a different video is loaded."""
        if hasattr(self, "pro_timeline"):
            self.pro_timeline.release_preview()
        if hasattr(self, '_editor_history'): self._editor_history.clear()
        self.video_player.stop()
        self._speaker_report_snapshot = None
        self._speech_map_stamp = None
        self._review_alternatives = None
        self._pre_dub_audit_stamp = None
        self._alignment_translation_link = None
        self._dialogue_dub_stamp = None
        self._production_dub_stamp = None
        self.video_cues.setRowCount(0)
        self._video_saved_voice_bindings = {}
        self._video_cast_profiles = []
        if hasattr(self, 'video_voice_bindings'): self._video_refresh_speaker_voices()
        self.video_srt.clear()
        self.video_caption_edit.clear()
        self.video_start.clear()
        self.video_end.clear()
        self.video_seek.setValue(0)
        self.video_clock.setText('00:00 / 00:00')
        self._video_draw_caption('')
        self.video_status.setText('Video mới: đã làm mới danh sách phụ đề. Hãy nạp SRT hoặc nhận dạng hội thoại.')
        if hasattr(self, 'video_ai_status'):
            self.video_ai_status.setText('Video mới đã được nạp; dữ liệu phụ đề trước đó đã làm mới.')

    def _video_open_preview(self, *, force=False):
        path = Path(self.video_source.text().strip()).expanduser()
        if not path.is_file():
            self.video_status.setText('Chọn video nguồn hợp lệ.')
            self.video_preview_state.setText('Không tìm thấy video nguồn')
            return False
        new_path = str(path.resolve())
        same = new_path == getattr(self, '_video_loaded_path', None)
        actual = self.video_player.source().toLocalFile()
        attached = bool(actual) and Path(actual).resolve() == path.resolve()
        session = getattr(self, '_video_proxy_session', None)
        if same and getattr(self, '_video_proxy_active', False) and session and not force:
            if session.valid(new_path) and actual and str(Path(actual).resolve()) == session.proxy and self.video_player.mediaStatus() != QMediaPlayer.InvalidMedia:
                return True
            if getattr(self, '_video_pending_seek', None) is None:
                self._video_pending_seek = self.video_player.position()
            self._video_detach_proxy(clear=True)
        if same and attached and not force and self.video_player.mediaStatus() != QMediaPlayer.InvalidMedia:
            return True
        if not same and (self.video_cues.rowCount() or (getattr(self, '_video_loaded_path', None) and self.video_narration.text().strip())):
            choice = QMessageBox.question(self, 'Mở video mới',
                'Mở video khác sẽ làm mới phụ đề và thuyết minh của video trước. Bạn đã lưu các thay đổi chưa?',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if choice != QMessageBox.Yes:
                self.video_source.setText(getattr(self, '_video_loaded_path', '') or '')
                return False
        if not same:
            if getattr(self, '_video_loaded_path', None):
                self.video_narration.clear()
            self._video_reset_session()
        else:
            self.video_player.stop()
        if not same: self._video_pending_seek = None
        self._video_detach_proxy(clear=not same)
        self._video_loaded_path = new_path
        self.video_status.setText('Đang mở video…')
        self.video_preview_state.setText('Đang mở video…')
        if force or attached:
            self.video_player.setSource(QUrl())
        self.video_player.setSource(QUrl.fromLocalFile(new_path))
        return True

    def _video_media_status(self, status):
        if status in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia):
            self.video_status.setText('Video sẵn sàng · nhấn Phát để xem.')
            self.video_preview_state.setText('Proxy · thử nghiệm' if getattr(self,'_video_proxy_active',False) else '')
            self.video_preview_state.setToolTip('')
            self._video_apply_pending_seek()
            self._video_update_position(self.video_player.position())
            self._timeline_refresh()
        elif status == QMediaPlayer.InvalidMedia:
            self._video_media_error(self.video_player.error(), self.video_player.errorString())

    def _video_media_error(self, error, message):
        if getattr(self,'_video_proxy_active',False):
            logging.warning('Proxy playback failed; reverting to original: %s', message)
            self._video_switch_proxy(False)
            self._video_detach_proxy(clear=True)
            return
        if not self.video_player.source().isEmpty():
            detail = message or str(error)
            self.video_status.setText('Không mở/phát được video: '+detail+' · thử nút Nạp lại.')
            self.video_preview_state.setText('Lỗi phát video · rê chuột để xem chi tiết')
            self.video_preview_state.setToolTip(detail)
            logging.warning('Preview media error: %s', detail)

    def _video_duration_ready(self, duration):
        session = getattr(self,'_video_proxy_session',None)
        if duration > 0 and getattr(self,'_video_proxy_active',False) and session and abs(duration-session.duration_ms)>50:
            self._video_media_error(None,'Thời lượng preview proxy không khớp nguồn.'); return
        if duration > 0:
            self._video_apply_pending_seek()
            self._video_update_position(self.video_player.position())

    def _video_apply_pending_seek(self):
        pending = getattr(self, '_video_pending_seek', None)
        if pending is not None and self.video_player.duration() > 0 and self.video_player.isSeekable():
            self._video_pending_seek = None
            self._video_seek_to(pending)

    def _video_toggle_play(self):
        if self.video_player.playbackState() == QMediaPlayer.PlayingState:
            self.video_player.pause()
            return
        if not self._video_open_preview(): return
        if self.video_player.mediaStatus() == QMediaPlayer.EndOfMedia:
            self.video_player.setPosition(0)
        self.video_player.play()

    def _video_seek_to(self, value):
        duration = self.video_player.duration()
        if duration and self.video_player.isSeekable():
            self._video_pending_seek = None
            self.video_player.setPosition(max(0, min(int(duration), int(value))))
        elif not self.video_player.source().isEmpty(): self._video_pending_seek = max(0, int(value))

    def _video_update_position(self, position):
        duration = self._video_project_duration()
        if not self.video_seek.isSliderDown():
            blocked = self.video_seek.blockSignals(True)
            try:
                self.video_seek.setValue(max(0, int(position)))
            finally:
                self.video_seek.blockSignals(blocked)
        clock = f'{position//60000:02d}:{position//1000%60:02d} / {duration//60000:02d}:{duration//1000%60:02d}'
        if self.video_clock.text() != clock:
            self.video_clock.setText(clock)
        # Playback state is separate from editor selection. Previously playback
        # silently selected a different table row without updating its editor.
        self._video_refresh_caption_at(position)

    def _video_load_srt(self, path):
        if hasattr(self, '_editor_history'): self._editor_history.clear()
        try:
            cues = read_subtitles(path)
        except Exception as exc:
            QMessageBox.warning(self, 'Không đọc được phụ đề', str(exc)); return
        self._alignment_translation_link = None
        self.video_cues.setRowCount(0)
        blocked = self.video_cues.blockSignals(True)
        try:
            for cue in cues: self._video_append_cue(cue, refresh_voices=False)
        finally:
            self.video_cues.blockSignals(blocked)
        self._video_refresh_speaker_voices()
        self._schedule_timeline_refresh()
        self.video_status.setText(f'Đã nạp {len(cues)} dòng từ {Path(path).suffix.upper()}')
        if cues: self.video_cues.selectRow(0)
        self._video_refresh_caption_at(self.video_player.position())

    def _video_style(self):
        return dict(portrait_auto_fit=self.video_portrait_auto_fit.isChecked(), portrait_safe_preset=self.video_portrait_safe.currentData(), font_size=self.video_font.value(), color=caption_color(self.video_color.text(), '#FFFFFF'),
                    font_name=self.video_font_name.currentText().strip() or 'Arial',
                    outline=self.video_outline.value(), outline_color=caption_color(self.video_outline_color.text(), '#000000'),
                    shadow=self.video_shadow.value(), karaoke=self.video_karaoke.isChecked() and self.video_wrap_mode.currentData() != 'vertical',
                    highlight_color=caption_color(self.video_highlight.text(), '#FFD700'),
                    karaoke_effect=self.video_karaoke_effect.currentData(),
                    motion=self.video_motion.currentData(), motion_strength=self.video_motion_strength.value(),
                    surface=self.video_surface.currentData(), surface_color=caption_color(self.video_surface_color.text(), '#55CCFF'))

    def _video_set_palette(self):
        color = self.video_palette.currentData()
        if color: self.video_color.setText(color)

    def _video_choose_color(self):
        selected = QColorDialog.getColor(QColor(self.video_color.text()), self, 'Chọn màu phụ đề')
        if selected.isValid(): self.video_color.setText(selected.name().upper())

    def _video_align_reference_lyrics(self):
        from .lyrics_alignment import read_reference, align_reference, apply_reference
        try:
            cues=self._video_collect_cues()
            if not cues: raise ValueError('Hãy nhận dạng lời hát trước khi đối chiếu TXT.')
        except Exception as exc:
            QMessageBox.warning(self,'Đối chiếu lời hát',str(exc)); return
        path,_=QFileDialog.getOpenFileName(self,'Chọn lời bài hát (mỗi câu một dòng)','','TXT UTF-8 (*.txt)')
        if not path: return
        try:
            lines=read_reference(path); matches,report=align_reference(cues,lines)
        except Exception as exc:
            QMessageBox.warning(self,'Đối chiếu lời hát',str(exc)); return
        dialog=QDialog(self); dialog.setWindowTitle('Đối chiếu lời hát · mốc ASR'); dialog.resize(850,530)
        layout=QVBoxLayout(dialog)
        note=QLabel(f"{len(matches)} đề xuất · {len(report['unmatched_reference'])} dòng tham chiếu chưa có mốc · {len(report['unmatched_cues'])} phụ đề chưa khớp. Không tự tạo timecode. Nghe kiểm tra trước khi chọn sửa.")
        if report['order_conflict']: note.setText('Thứ tự lời hát không thống nhất; không tự gán mốc.')
        note.setWordWrap(True); layout.addWidget(note)
        table=QTableWidget(len(matches),4); table.setHorizontalHeaderLabels(['Chọn','Mốc ASR','Phụ đề hiện có','Lời tham chiếu'])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for col in (0,1): table.horizontalHeader().setSectionResizeMode(col,QHeaderView.ResizeToContents)
        for col in (2,3): table.horizontalHeader().setSectionResizeMode(col,QHeaderView.Stretch)
        for row,m in enumerate(matches):
            cue=cues[m.cue_index]; item=QTableWidgetItem('Khớp' if m.kind=='exact' else 'Nghi sửa')
            item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable); item.setCheckState(Qt.Unchecked); table.setItem(row,0,item)
            table.setItem(row,1,QTableWidgetItem(srt_time(cue.start_ms)+' – '+srt_time(cue.end_ms)))
            table.setItem(row,2,QTableWidgetItem(cue.text)); table.setItem(row,3,QTableWidgetItem(lines[m.reference_index]))
        layout.addWidget(table)
        if report['unmatched_reference']:
            missing=QPlainTextEdit(); missing.setReadOnly(True); missing.setMaximumHeight(100)
            missing.setPlainText('Dòng chưa có mốc:\n'+'\n'.join(f'{j+1}. {lines[j]}' for j in report['unmatched_reference']))
            layout.addWidget(missing)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('Xuất SRT riêng'); buttons.button(QDialogButtonBox.Ok).setEnabled(bool(matches))
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
        if dialog.exec()!=QDialog.Accepted: return
        selected=[m.cue_index for row,m in enumerate(matches) if table.item(row,0).checkState()==Qt.Checked]
        if not selected: return
        dest,_=QFileDialog.getSaveFileName(self,'Xuất SRT đối chiếu',str(self._named_export(self.video_source.text(),'Lyrics_Reference','.srt')),'SRT (*.srt)')
        if not dest: return
        try:
            result=publish_subtitles(apply_reference(cues,lines,matches,selected),Path(dest).with_suffix('.srt'),write_srt)
            self.video_status.setText('Đã xuất lời hát đối chiếu: '+result.name)
        except Exception as exc: QMessageBox.warning(self,'Xuất lời hát',str(exc))

    def _video_export_subtitles(self):
        try: cues = self._video_collect_cues()
        except Exception as exc:
            QMessageBox.warning(self, 'Dữ liệu phụ đề', str(exc)); return
        path, selected_filter = QFileDialog.getSaveFileName(self, 'Xuất phụ đề', str(self._named_export(self.video_source.text() or self.video_srt.text(), 'Subtitle', '.ass')),
            'ASS (*.ass);;SRT (*.srt);;WebVTT (*.vtt);;LRC (*.lrc)')
        if not path: return
        try:
            ext = {'ASS':'.ass','SRT':'.srt','WebVTT':'.vtt','LRC':'.lrc'}.get(selected_filter.split(' ')[0], '.ass')
            result = publish_subtitles(self._video_presentation_cues(cues, plain=ext != '.ass'), output_path(path, ext), lambda rows, dest: write_subtitles(rows, dest, **self._video_style()))
            self.video_status.setText(f'Đã xuất phụ đề: {result.name}')
            if result.suffix.lower() != '.ass':
                QMessageBox.information(self, 'Đã xuất',
                    'Đã lưu phụ đề. Định dạng này không bảo toàn toàn bộ màu, font, vị trí và hiệu ứng karaoke.')
        except Exception as exc:
            QMessageBox.warning(self, 'Không thể xuất phụ đề', str(exc))

    def _video_append_cue(self, cue, *, refresh_voices=True):
        row = self.video_cues.rowCount(); self.video_cues.insertRow(row)
        for col, text in enumerate((srt_time(cue.start_ms), srt_time(cue.end_ms),
                                    cue.text, f'{cue.x},{cue.y}')):
            item = QTableWidgetItem(text)
            if col == 0: item.setData(Qt.UserRole + 96, new_id())
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.video_cues.setItem(row,col,item)
        self.video_cues.setRowHeight(row, 42)
        blocked = self.video_cues.blockSignals(True)
        try:
            self.video_cues.setItem(row, 4, QTableWidgetItem(getattr(cue, 'speaker', '') or ''))
        finally:
            self.video_cues.blockSignals(blocked)
        if refresh_voices and hasattr(self, 'video_voice_bindings'): self._video_refresh_speaker_voices()

    def _video_sort_cues(self, selected_row=None):
        """Sort by numeric start/end time and preserve the edited row selection."""
        table = self.video_cues
        rows = []
        for row in range(table.rowCount()):
            values = [table.item(row, col).text() if table.item(row, col) else '' for col in range(5)]
            rows.append((parse_time(values[0]), parse_time(values[1]), row))
        if not rows:
            return
        rows.sort(key=lambda entry: (entry[0], entry[1], entry[2]))
        selected = self._video_selected_row() if selected_row is None else selected_row
        new_selected = next((i for i, entry in enumerate(rows) if entry[2] == selected), -1)
        blocked = table.blockSignals(True)
        try:
            items = [[table.takeItem(r, c) for c in range(5)] for r in range(len(rows))]
            for row, (_, _, original) in enumerate(rows):
                for col, item in enumerate(items[original]):
                    if item is not None: table.setItem(row, col, item)
                table.setRowHeight(row, 42)
        finally:
            table.blockSignals(blocked)
        if new_selected >= 0:
            table.selectRow(new_selected)
            self._video_select_cue()
        self._video_refresh_speaker_voices()
        self._timeline_refresh()

    def _video_refresh_original_text(self, row):
        if not hasattr(self, '_video_original_text'): return
        original = None
        link = getattr(self, '_alignment_translation_link', None)
        if link and row >= 0:
            try:
                from .cue_alignment import valid_source_link
                original = valid_source_link(link, self.video_source.text().strip(), self._video_collect_cues())
            except (ValueError, OSError, TypeError, AttributeError):
                original = None
        linked = original is not None and 0 <= row < len(original)
        self._video_original_label.setVisible(linked)
        self._video_original_text.setVisible(linked)
        original_text = original[row].text if linked else ''
        if self._video_original_text.toPlainText() != original_text:
            self._video_original_text.setPlainText(original_text)
        label = 'Bản dịch' if linked else 'Nội dung phụ đề'
        if self._video_current_label.text() != label:
            self._video_current_label.setText(label)

    def _video_selected_row(self):
        from .workspace_core import active_dialogue_row
        table = self.video_cues
        return active_dialogue_row(table.currentRow(),
                                   (i.row() for i in table.selectionModel().selectedRows()),
                                   table.rowCount())

    def _video_select_cue(self):
        row = self._video_selected_row()
        if hasattr(self, 'pro_timeline'):
            self.pro_timeline.canvas.group_rows = {i.row() for i in self.video_cues.selectionModel().selectedRows()}
            self.pro_timeline.set_selected(row)
        if hasattr(self, '_video_cue_fields'):
            self._video_context_kind = None; self._video_context_interval = None
            self._video_inspector_tabs.setTabText(0, 'Nội dung')
            self._video_inspector_tabs.setTabVisible(1, True)
            self._video_track_fields.hide()
            self._video_cue_fields.setVisible(row >= 0)
            self._video_cue_scroll.setVisible(row >= 0)
            self.video_cue_inspector.setToolTip('')
        if row < 0:
            if hasattr(self, 'video_cue_inspector'): self.video_cue_inspector.setText('Chọn câu trên Timeline để chỉnh sửa')
            self.video_start.clear(); self.video_end.clear(); self.video_caption_edit.clear()
            self._video_refresh_original_text(-1)
            return
        try:
            start_text = self.video_cues.item(row,0).text()
            end_text = self.video_cues.item(row,1).text()
            text = self.video_cues.item(row,2).text()
            if self.video_start.text() != start_text: self.video_start.setText(start_text)
            if self.video_end.text() != end_text: self.video_end.setText(end_text)
            if self.video_caption_edit.toPlainText() != text:
                blocked = self.video_caption_edit.blockSignals(True)
                try:
                    self.video_caption_edit.setPlainText(text)
                finally:
                    self.video_caption_edit.blockSignals(blocked)
            self._video_refresh_original_text(row)
            if hasattr(self, 'video_cue_inspector'):
                duration = parse_time(self.video_end.text()) - parse_time(self.video_start.text())
                role = self.video_cues.item(row,4)
                self.video_cue_inspector.setToolTip('ID câu: ' + str(self.video_cues.item(row,0).data(Qt.UserRole + 96) or ''))
                self.video_cue_inspector.setText(f'Câu {row+1} · {duration/1000:.2f} s · {role.text() if role else "Chưa rõ"}')
            x,y = map(int,self.video_cues.item(row,3).text().split(','))
            # Synchronize controls atomically; refresh the overlay once below.
            for control, value in ((self.video_x, x), (self.video_y, y)):
                if control.value() != value:
                    blocked = control.blockSignals(True)
                    try:
                        control.setValue(value)
                    finally:
                        control.blockSignals(blocked)
            position = self.video_player.position()
            if self.video_player.playbackState() != QMediaPlayer.PlayingState:
                target = parse_time(self.video_start.text())
                if target != position:
                    self._video_seek_to(target)
            self._video_refresh_caption_at(self.video_player.position())
        except (ValueError, AttributeError): pass

    @committed_edit
    def _video_apply_position(self, *, scope_override=None, safe_only=False):
        if getattr(getattr(getattr(self, 'pro_timeline', None), 'canvas', None), 'locked', False):
            self.video_status.setText('Mở khóa phụ đề trên Timeline trước khi chỉnh sửa.')
            return
        if self.video_cues.rowCount() == 0: return
        scope = scope_override or self.video_position_scope.currentData()
        if scope == 'all':
            rows = list(range(self.video_cues.rowCount()))
        elif scope == 'selected':
            rows = sorted({item.row() for item in self.video_cues.selectedItems()})
        else:
            rows = [self._video_selected_row()]
        rows = [r for r in rows if r >= 0]
        if not rows:
            QMessageBox.information(self, 'Vị trí phụ đề', 'Hãy chọn ít nhất một dòng.'); return
        if safe_only:
            from .overlay_geometry import safe_caption_position
            from PySide6.QtGui import QFontMetricsF
            font = self.video_font_name.currentFont(); font.setPixelSize(self.video_font.value()); font.setBold(False)
            metrics = QFontMetricsF(font)
            scene_height = self.video_widget.canvas.sceneRect().height()
        for row in rows:
            item = self.video_cues.item(row, 3)
            if item is None: continue
            x, y = self.video_x.value(), self.video_y.value()
            if safe_only:
                text_item = self.video_cues.item(row, 2)
                lines = self._video_format_caption_lines(text_item.text() if text_item else '').splitlines() or ['']
                from .caption_surface import surface_padding
                pad = surface_padding(self.video_surface.currentData(), self.video_outline.value(), self.video_shadow.value())
                width = max(metrics.horizontalAdvance(line) for line in lines)+pad
                height = metrics.lineSpacing()*len(lines)+pad
                if self.video_wrap_mode.currentData() == 'vertical':
                    from .production_caption import vertical_plan
                    policy, style = self._video_caption_policy(), self._video_style()
                    plan = vertical_plan(text_item.text() if text_item else '', policy, style)
                    if plan.columns:
                        width, height = plan.width, plan.height
                try: x,y = map(int,item.text().split(','))
                except ValueError: continue
                target = getattr(self.video_widget, '_output_target', None)
                if target and target[1]>target[0] and self.video_wrap_mode.currentData() != 'vertical':
                    from .frame_preview_geometry import project_caption_position, stored_caption_position
                    try:
                        duration = max(0, (parse_time(self.video_cues.item(row,1).text())//10-(parse_time(self.video_cues.item(row,0).text())+9)//10)*10)
                    except (ValueError, AttributeError):
                        duration = 2000
                    x,y = stored_caption_position(*project_caption_position(x,y,target,text_item.text() if text_item else '',self._video_style(),duration))
                else:
                    x,y = safe_caption_position(x,y,width,height,scene_height,self.video_position_margin.value())
            item.setText(f'{x},{y}')
        current = self.video_cues.item(self._video_selected_row(), 3) if self._video_selected_row() >= 0 else None
        if current is not None:
            try:
                x, y = map(int, current.text().split(','))
                self.video_x.setValue(x); self.video_y.setValue(y)
            except ValueError: pass
        self._video_update_style_preview()
        self.video_status.setText(f'Đã đồng bộ vị trí X/Y cho {len(rows)} dòng phụ đề.')

    def _video_character_memory(self, enroll=False):
        from .character_memory import regions, extract_profile, load, save, match
        from .speaker_evidence_guard import valid_identity
        from .media_integrity import source_signature
        try:
            table = self.video_voice_bindings
            row = table.currentRow()
            if row < 0 or not table.item(row,0): raise ValueError('Chọn nhân vật trong bảng trước.')
            role = table.item(row,0).text()
            if not valid_identity(role):
                raise ValueError('Cần chọn một nhân vật riêng, không dùng nhóm giọng chung.')
            source = self.video_source.text().strip()
            signature = source_signature(source)
            cues = self._video_collect_cues()
            locked = self._video_locked_speaker_rows(cues,source)
            spans = regions(cues,role,locked if enroll else None)
            if len(spans)<2: raise ValueError('Cần hai câu không chồng lấn, dài từ 1,8 giây; khi lưu hồ sơ phải khóa vai trước.')
            voice = table.cellWidget(row,1).currentData() or ''
            if enroll:
                path,_ = QFileDialog.getSaveFileName(self,'Chọn thư viện nhân vật của bộ phim','','JSON (*.json)')
            else:
                path,_ = QFileDialog.getOpenFileName(self,'Mở thư viện nhân vật của bộ phim','','JSON (*.json)')
            if not path: return
            bank=load(path)
            if enroll:
                name,ok=QInputDialog.getText(self,'Lưu hồ sơ','Tên nhân vật đã xác nhận:',text=role)
                if not ok or not name.strip(): return
                name=name.strip()
                if not valid_identity(name): raise ValueError('Tên nhân vật phải là danh tính riêng.')
                if name in bank and QMessageBox.question(self,'Thay hồ sơ','Thay mẫu cũ của nhân vật này?')!=QMessageBox.Yes: return
            def done(result):
                try:
                    if not self._video_result_source_matches(source,signature) or cues!=self._video_collect_cues(): raise ValueError('Nguồn hoặc phụ đề đã thay đổi.')
                    if load(path)!=bank: raise ValueError('Thư viện đã thay đổi trong lúc xử lý.')
                    model,samples=result
                    if enroll:
                        if locked!=self._video_locked_speaker_rows(cues,source): raise ValueError('Nhãn khóa đã thay đổi.')
                        current_bindings = [table.cellWidget(i,1) for i in range(table.rowCount())
                                            if table.item(i,0) and table.item(i,0).text()==role]
                        if len(current_bindings)!=1 or current_bindings[0] is None or (current_bindings[0].currentData() or '')!=voice:
                            raise ValueError('Giọng nhân vật đã thay đổi trong lúc xử lý.')
                        save(path,name,voice,model,samples,expected_bank=bank)
                        QMessageBox.information(self,'Hồ sơ nhân vật','Đã lưu hồ sơ cục bộ.')
                    else:
                        found=match(samples,bank,model)
                        if not found:
                            QMessageBox.information(self,'Đối chứng','Không đủ bằng chứng hoặc model không khớp. Giữ nguyên vai.'); return
                        score,name,target=found
                        QMessageBox.information(self,'Đề xuất nhân vật',f'{role} → {name}\nGiọng đề xuất: {target or "mặc định"}\nĐiểm tương đồng: {score:.3f} (không phải xác suất).\nDùng Đổi tên / gộp vai và bảng giọng để xác nhận thủ công.')
                except Exception as exc: QMessageBox.warning(self,'Hồ sơ nhân vật',str(exc))
            self.enqueue(extract_profile,source,spans,cancel=self.cancel_event,progress=lambda a,b,c:self.progress_signal.emit(a,b,c),success=done)
        except Exception as exc: QMessageBox.warning(self,'Hồ sơ nhân vật',str(exc))

    def _video_director_pro(self):
        table = self.video_voice_bindings
        row = table.currentRow()
        if row < 0 or not table.item(row, 0): return
        old = table.item(row, 0).text()
        new, ok = QInputDialog.getText(self, 'Đổi tên / gộp vai', 'Tên vai mới (trùng tên sẽ gộp vai):', text=old)
        new = new.strip()
        if not ok or not new or new == old: return
        bindings = dict(self._video_saved_voice_bindings)
        if new in bindings and QMessageBox.question(self, 'Gộp vai', 'Gộp vào vai hiện có và giữ giọng của vai đích?') != QMessageBox.Yes: return
        bindings.setdefault(new, bindings.get(old, '')); bindings.pop(old, None)
        self.video_cues.blockSignals(True)
        try:
            for r in range(self.video_cues.rowCount()):
                item = self.video_cues.item(r, 4)
                if item and item.text() == old: item.setText(new)
        finally: self.video_cues.blockSignals(False)
        self._video_saved_voice_bindings = bindings
        self._video_refresh_speaker_voices()
        self._video_persist_casting()

    def _video_auto_bind_pro(self):
        from .speaker_director_pro import auto_bind
        with connect() as db:
            voices = [dict(r) for r in db.execute("SELECT v.*, s.tags FROM voices v LEFT JOIN voice_settings s ON v.name=s.name")]
        table = self.video_voice_bindings
        labels = [table.item(r,0).text() for r in range(table.rowCount())]
        bindings = auto_bind(labels, getattr(self, '_video_cast_profiles', []), voices, self._video_saved_voice_bindings)
        for r, label in enumerate(labels):
            combo = table.cellWidget(r,1); idx = combo.findData(bindings.get(label,''))
            if idx >= 0:
                previous = combo.blockSignals(True)
                try: combo.setCurrentIndex(idx)
                finally: combo.blockSignals(previous)
        self._video_save_voice_bindings()
        if not getattr(self, '_video_cast_profiles', None):
            self._video_persist_casting()

    def _video_filter_speaker_bindings(self, *_):
        from .speaker_workspace import binding_visible
        table = getattr(self, 'video_voice_bindings', None)
        search = getattr(self, '_speaker_binding_search', None)
        mode = getattr(self, '_speaker_binding_filter', None)
        if table is None or search is None or mode is None: return
        query, filter_mode = search.text(), mode.currentData()
        for row in range(table.rowCount()):
            item, combo = table.item(row, 0), table.cellWidget(row, 1)
            visible = bool(item and combo and binding_visible(item.text(), combo.currentData(), query, filter_mode))
            if table.isRowHidden(row) == visible:
                table.setRowHidden(row, not visible)
        current = table.currentRow()
        if current >= 0 and table.isRowHidden(current):
            table.clearSelection()
            table.setCurrentCell(-1, -1)

    def _video_next_role_cue(self):
        from .speaker_workspace import next_role_row
        table = self.video_voice_bindings
        row = table.currentRow()
        if row < 0 or table.isRowHidden(row) or not table.item(row, 0): return
        labels = [self.video_cues.item(i, 4).text() if self.video_cues.item(i, 4) else ''
                  for i in range(self.video_cues.rowCount())]
        target = next_role_row(labels, table.item(row, 0).text(), self._video_selected_row())
        if target >= 0:
            self.video_cues.selectRow(target)
            self.video_cues.scrollToItem(self.video_cues.item(target, 0))

    def _video_preview_role_source(self):
        row = self.video_voice_bindings.currentRow()
        if row < 0: return
        role = self.video_voice_bindings.item(row, 0).text()
        try:
            source = self.video_source.text().strip()
            if not Path(source).is_file(): raise ValueError('Chọn video nguồn hợp lệ.')
            from .production_emotion import representative_cue
            cue = representative_cue(self._video_collect_cues(), role)
            if cue is None: raise ValueError('Không có câu thoại riêng phù hợp để nghe đối chứng.')
            self._video_listen_interval(source, cue.start_ms, cue.end_ms, cue.text)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, 'Nghe vai gốc', str(exc))

    def _video_preview_cast_pro(self):
        from .db import get_voice
        row = self.video_voice_bindings.currentRow()
        if row < 0: return
        voice = get_voice(self.video_voice_bindings.cellWidget(row,1).currentData())
        if voice: self.preview_audio(voice['reference_path'])
        else: QMessageBox.information(self, 'Nghe mẫu', 'Chọn giọng từ thư viện trước.')

    def _video_restore_pro(self):
        self._video_restore_casting(self.video_source.text().strip())

    def _sync_speaker_controls(self):
        controls = getattr(self, '_speaker_busy_controls', ())
        if not controls:
            return
        busy = bool(self._queue_active or self.queue)
        for control in controls:
            control.setEnabled(not busy)
        active = getattr(self, '_active_speaker_stage', None)
        self._speaker_stop_button.setEnabled(bool(active and self._queue_active
            and getattr(self, '_speaker_stage_state', None) in ('running', 'waiting')
            and not self.cancel_event.is_set()))

    def _request_speaker_cancel(self):
        if (getattr(self, '_active_speaker_stage', None) and self._queue_active
                and getattr(self, '_speaker_stage_state', None) in ('running', 'waiting')
                and not self.cancel_event.is_set()):
            self.request_cancel()

    def _speaker_activity_changed(self, state):
        stage = getattr(self, '_active_speaker_stage', None)
        bar = getattr(self, '_speaker_stage_bar', None)
        if not stage or bar is None:
            return
        from .speaker_workspace import stage_status, speaker_stage
        next_stage = speaker_stage(self.queue[0][0]) if self.queue else None
        self._speaker_stage_state = state
        self._speaker_stage_label.setText(stage_status(stage, state, next_stage))
        self._speaker_stage_label.setToolTip('Tiến độ riêng của bước đang chạy, không phải phần trăm toàn bộ phân vai.')
        if state in ('running', 'waiting') or (state == 'completed' and next_stage):
            bar.setRange(0, 0)
            bar.setFormat('Chưa có dữ liệu tiến độ')
            bar.setToolTip('')
        elif state == 'completed':
            bar.setRange(0, 1000)
            bar.setValue(1000)
            bar.setFormat('Đã kết thúc bước')
        elif state in ('failed', 'stopped', 'ram_pause'):
            bar.setRange(0, 1000)
            bar.setValue(0)
            bar.setFormat('Chưa hoàn thành')
        self._sync_speaker_controls()
        if state in ('completed', 'failed', 'stopped', 'ram_pause', 'cancelling'):
            self._speaker_stop_button.setEnabled(False)

    def _speaker_stage_progress(self, done, total, detail):
        stage = getattr(self, '_active_speaker_stage', None)
        bar = getattr(self, '_speaker_stage_bar', None)
        if (not stage or bar is None or self.cancel_event.is_set()
                or getattr(self, '_speaker_stage_state', None) != 'running'):
            return
        from .speaker_workspace import stage_progress, stage_status
        value = stage_progress(done, total)
        bar.setToolTip(str(detail))
        self._speaker_stage_label.setToolTip(str(detail))
        caption = stage_status(stage, 'running')
        if value is None:
            self._speaker_stage_label.setText(caption + ' · chưa có %')
            bar.setRange(0, 0)
            bar.setFormat('Chưa có dữ liệu tiến độ')
        else:
            if bar.maximum() != 1000:
                bar.setRange(0, 1000)
            bar.setValue(value)
            self._speaker_stage_label.setText(caption + f' · {value/10:.1f}%')
            bar.setFormat(f'{value/10:.1f}% · bước hiện tại')

    def _refresh_speaker_metrics(self):
        from .speaker_workspace import label_metrics
        table = getattr(self, 'video_cues', None)
        values = getattr(self, '_speaker_metric_values', ())
        if table is None or len(values) != 3: return
        labels = [(table.item(row, 4).text() if table.item(row, 4) else '')
                  for row in range(table.rowCount())]
        for widget, count in zip(values, label_metrics(labels)):
            widget.setText(str(count))

    def _video_speaker_cell_changed(self, item):
        if item.column() != 4:
            return
        # Refresh already saves the binding and persists existing profiles.
        self._video_refresh_speaker_voices()

    def _video_refresh_speaker_voices(self):
        self._refresh_speaker_metrics()
        table = getattr(self, 'video_voice_bindings', None)
        if table is None: return
        current = table.currentRow()
        selected_item = table.item(current, 0) if current >= 0 else None
        selected_label = selected_item.text() if selected_item is not None and not table.isRowHidden(current) else None
        old = {}
        for row in range(table.rowCount()):
            name_item = table.item(row, 0)
            combo = table.cellWidget(row, 1)
            if name_item and combo: old[name_item.text()] = combo.currentData()
        speakers = sorted({self.video_cues.item(row, 4).text().strip()
                           for row in range(self.video_cues.rowCount())
                           if self.video_cues.item(row, 4) and self.video_cues.item(row, 4).text().strip()})
        from .speaker_workspace import binding_refresh_plan
        voice_names = tuple(voice['name'] for voice in list_voices())
        saved = getattr(self, '_video_saved_voice_bindings', {})
        signature, desired, rebuild = binding_refresh_plan(speakers, voice_names, saved, old,
            getattr(self, '_speaker_binding_signature', None))
        # Reuse widgets only when both role/voice inventory and live rows agree.
        rebuild = rebuild or list(old) != speakers or table.rowCount() != len(speakers)
        if rebuild:
            table.setRowCount(0)
            for speaker in speakers:
                row = table.rowCount(); table.insertRow(row)
                table.setItem(row, 0, QTableWidgetItem(speaker))
                combo = QComboBox()
                combo.addItem('Giọng chung / mặc định', '')
                for name in voice_names: combo.addItem(name, name)
                index = combo.findData(desired[speaker])
                combo.setCurrentIndex(index if index >= 0 else 0)
                combo.currentIndexChanged.connect(self._video_save_voice_bindings)
                table.setCellWidget(row, 1, combo)
        else:
            for row, speaker in enumerate(speakers):
                combo = table.cellWidget(row, 1)
                if combo.currentData() == desired[speaker]: continue
                previous = combo.blockSignals(True)
                try: combo.setCurrentIndex(max(0, combo.findData(desired[speaker])))
                finally: combo.blockSignals(previous)
        self._speaker_binding_signature = signature
        self._video_save_voice_bindings()
        if selected_label is not None:
            for row in range(table.rowCount()):
                if table.item(row, 0).text() == selected_label and not table.isRowHidden(row):
                    table.setCurrentCell(row, 0)
                    break

    def _video_save_voice_bindings(self, *_):
        table = getattr(self, 'video_voice_bindings', None)
        if table is None: return
        self._video_saved_voice_bindings = {
            table.item(row, 0).text(): table.cellWidget(row, 1).currentData()
            for row in range(table.rowCount()) if table.item(row, 0) and table.cellWidget(row, 1)
        }
        if hasattr(self, '_casting_summary'):
            from collections import Counter
            values = list(self._video_saved_voice_bindings.values())
            duplicates = sum(n-1 for n in Counter(v for v in values if v).values())
            from collections import defaultdict
            stats = defaultdict(lambda: [0, 0])
            try: records = self._video_collect_cues()
            except (ValueError, TypeError, AttributeError): records = []
            for cue in records:
                stats[cue.speaker.strip()][0] += 1
                stats[cue.speaker.strip()][1] += cue.end_ms-cue.start_ms
            for r in range(table.rowCount()):
                item = table.item(r,0)
                count, ms = stats[item.text()]
                item.setToolTip(f'{count} câu · {ms/1000:.1f} giây lời thoại')
                table.setItem(r, 2, QTableWidgetItem(str(count)))
                table.setItem(r, 3, QTableWidgetItem(f'{ms/1000:.1f} s'))
            self._casting_summary.setText(f'{len(values)} vai · {sum(not v for v in values)} giọng chung · {duplicates} trùng giọng')
            self._casting_summary.setToolTip('Kiểm tra giọng chung và giọng trùng trước khi tạo TTS.')
        self._video_filter_speaker_bindings()
        if getattr(self, '_video_cast_profiles', None):
            self._video_persist_casting()

    @committed_edit
    def _video_apply_text(self):
        if getattr(getattr(getattr(self, 'pro_timeline', None), 'canvas', None), 'locked', False):
            self.video_status.setText('Mở khóa phụ đề trên Timeline trước khi chỉnh sửa.')
            return
        row = self._video_selected_row()
        if row < 0: return
        try:
            start, end = parse_time(self.video_start.text()), parse_time(self.video_end.text())
            if end <= start: raise ValueError('Thời gian kết thúc phải sau bắt đầu')
            duration = self._video_project_duration()
            if duration > 0 and end > duration: raise ValueError('Thời gian kết thúc vượt thời lượng video')
            text = self.video_caption_edit.toPlainText().strip()
            if not text: raise ValueError('Nội dung phụ đề không được trống')
            link = getattr(self, '_alignment_translation_link', None)
            before = self._dialogue_records() if link else ()
            self.video_cues.item(row,0).setText(srt_time(start))
            self.video_cues.item(row,1).setText(srt_time(end))
            self.video_cues.item(row,2).setText(text)
            self._video_sort_cues(selected_row=row)
            if link:
                updated = preserve_translation_link(link, self.video_source.text().strip(), before, self._dialogue_records())
                if updated is not None: self._alignment_translation_link = updated
            self._video_refresh_original_text(self._video_selected_row())
            self._video_refresh_caption_at(self.video_player.position())
        except ValueError as exc: QMessageBox.warning(self,'Phụ đề',str(exc))

    @committed_edit
    def _video_add_cue(self):
        if getattr(getattr(self, 'pro_timeline', None), 'canvas', None) is not None and self.pro_timeline.canvas.locked:
            QMessageBox.information(self, 'Phụ đề', 'Mở khóa phụ đề trên Timeline trước khi chỉnh sửa.'); return
        start = self.video_player.position()
        duration = self._video_project_duration()
        if duration > 0 and start >= duration:
            QMessageBox.warning(self, 'Phụ đề', 'Không thể thêm câu sau cuối video.'); return
        end = min(start+3000, duration) if duration > 0 else start+3000
        self._video_append_cue(Cue(start,end,'Phụ đề mới',self.video_x.value(),self.video_y.value()))
        self._video_sort_cues(selected_row=self.video_cues.rowCount()-1)

    @committed_edit
    def _video_delete_cue(self):
        if getattr(getattr(self, 'pro_timeline', None), 'canvas', None) is not None and self.pro_timeline.canvas.locked:
            QMessageBox.information(self, 'Phụ đề', 'Mở khóa phụ đề trên Timeline trước khi chỉnh sửa.'); return
        row = self._video_selected_row()
        if row >= 0:
            self.video_cues.removeRow(row)
            self._video_refresh_speaker_voices()

    def _video_collect_cues(self):
        # Fresh mutable adapters for existing AI workers; no worker owns the GUI state.
        return [record.cue() for record in self._dialogue_records()]

    def _video_save_srt(self):
        try: cues = self._video_collect_cues()
        except Exception as exc: QMessageBox.warning(self,'Phụ đề',str(exc)); return
        if not cues: return
        path,_ = QFileDialog.getSaveFileName(self,'Lưu SRT',str(self._named_export(self.video_source.text() or self.video_srt.text(), 'Subtitle', '.srt')),'SRT (*.srt)')
        if path:
            publish_subtitles(self._video_presentation_cues(cues, plain=True), Path(path).with_suffix('.srt'), write_srt)
            self.video_status.setText('Đã lưu SRT (SRT không lưu tọa độ vị trí)')

    def _video_save_ass(self):
        try: cues = self._video_collect_cues()
        except Exception as exc: QMessageBox.warning(self,'Phụ đề',str(exc)); return
        if not cues: return
        path,_ = QFileDialog.getSaveFileName(self,'Lưu ASS',str(self._named_export(self.video_source.text() or self.video_srt.text(), 'Subtitle', '.ass')),'ASS (*.ass)')
        if path:
            try:
                publish_subtitles(self._video_presentation_cues(cues), Path(path).with_suffix('.ass'), lambda rows, dest: write_ass(rows, dest, **self._video_style()))
                self.video_status.setText('Đã lưu ASS có tọa độ phụ đề')
            except Exception as exc: QMessageBox.warning(self,'ASS',str(exc))

    def _video_choose_shift_scope(self):
        """Single entry for manual shifts; retain existing guarded operations."""
        table = self.video_cues
        if not table.rowCount():
            QMessageBox.information(self, 'Dời timecode', 'Chưa có phụ đề để chỉnh.')
            return
        selected = sorted({i.row() for i in table.selectionModel().selectedRows()})
        all_label = f'Toàn bộ ({table.rowCount()} câu)'
        choices = ([f'Câu đã chọn ({len(selected)} câu)'] if selected else []) + [all_label]
        scope, ok = QInputDialog.getItem(self, 'Dời timecode', 'Phạm vi', choices, 0, False)
        if not ok:
            return
        if scope == all_label:
            self._video_apply_timing_offset()
        else:
            self._video_shift_selection(rows=selected)

    @committed_edit
    def _video_shift_selection(self, rows=None, delta=None):
        """Move a selection together, keeping stable IDs and one undo operation."""
        from .group_timing import plan_shift
        from .cue_alignment import update_source_link
        try:
            if self.pro_timeline.canvas.locked:
                raise ValueError('Timeline đang khóa.')
            table = self.video_cues
            selected = sorted({i.row() for i in table.selectionModel().selectedRows()})
            if rows is not None and not isinstance(rows, bool) and tuple(selected) != tuple(rows):
                raise ValueError('Nhóm câu đã thay đổi; hãy chọn lại.')
            if not selected:
                raise ValueError('Chọn các câu trong bảng lời thoại (Ctrl hoặc Shift).')
            records = self._dialogue_records()
            before = [r.cue() for r in records]
            source = self.video_source.text().strip()
            locked = self._video_locked_speaker_rows(before, source) if source else ()
            if delta is None:
                offset, ok = QInputDialog.getInt(self, 'Dời các câu đã chọn',
                    f'{len(selected)} câu · mili giây (âm = sớm hơn)', 0, -60000, 60000, 50)
            else:
                offset, ok = int(delta), True
            if not ok or not offset:
                return
            after = plan_shift(records, selected, offset, self._video_project_duration(), locked)
            link = getattr(self, '_alignment_translation_link', None)
            # Do not silently discard an existing bilingual link.
            if link:
                link = update_source_link(link, source, before, [r.cue() for r in after])
                if link is None:
                    raise ValueError('Liên kết nguyên ngữ không còn hợp lệ; hãy liên kết lại trước.')
            blocked = table.blockSignals(True)
            try:
                for row in selected:
                    table.item(row, 0).setText(srt_time(after[row].start_ms))
                    table.item(row, 1).setText(srt_time(after[row].end_ms))
            finally:
                table.blockSignals(blocked)
            self._alignment_translation_link = link
            self._invalidate_caption_index()
            self._video_select_cue()
            self._timeline_refresh()
            self._video_refresh_caption_at(self.video_player.position())
            self.video_status.setText(f'Đã dời {len(selected)} câu {offset:+d} ms · có thể hoàn tác.')
        except (ValueError, OSError, TypeError) as exc:
            QMessageBox.warning(self, 'Dời các câu đã chọn', str(exc))

    @committed_edit
    def _video_apply_timing_offset(self):
        """Explicit, one-shot correction; preserve table metadata and cue duration."""
        from .timing_precision import shift_cues_bounded
        try:
            cues = self._video_collect_cues()
            if not cues:
                QMessageBox.information(self, 'Dời thời gian', 'Chưa có phụ đề để chỉnh.')
                return
            offset, accepted = QInputDialog.getInt(self, 'Dời thời gian toàn bộ phụ đề',
                'Số mili giây: âm = sớm hơn, dương = muộn hơn. Ví dụ -250 hoặc 250.',
                0, -60000, 60000, 50)
            if not accepted or not offset:
                return
            if self.pro_timeline.canvas.locked:
                raise ValueError('Timeline đang khóa.')
            source = self.video_source.text().strip()
            if source and self._video_locked_speaker_rows(cues, source):
                raise ValueError('Có câu đã khóa vai; hãy mở khóa trước khi dời toàn bộ.')
            updated = shift_cues_bounded(cues, offset, self._video_project_duration())
            from .cue_alignment import update_source_link
            link = getattr(self, '_alignment_translation_link', None)
            if link:
                link = update_source_link(link, source, cues, updated)
                if link is None:
                    raise ValueError('Liên kết nguyên ngữ không còn hợp lệ; hãy liên kết lại trước.')
            if QMessageBox.question(self, 'Xác nhận', f'Dời {len(cues)} câu {offset:+d} ms?') != QMessageBox.Yes:
                return
            table = self.video_cues
            blocked = table.blockSignals(True)
            try:
                for row, cue in enumerate(updated):
                    table.item(row, 0).setText(srt_time(cue.start_ms))
                    table.item(row, 1).setText(srt_time(cue.end_ms))
            finally:
                table.blockSignals(blocked)
            self._alignment_translation_link = link
            self._invalidate_caption_index()
            self._video_select_cue()
            self._timeline_refresh()
            self._video_refresh_caption_at(self.video_player.position())
            self._video_autosave_session()
            self.video_status.setText(f'Đã dời {len(updated)} câu {offset:+d} ms. Không thay đổi file nguồn.')
        except Exception as exc:
            QMessageBox.warning(self, 'Dời thời gian', str(exc))

    def _subtitle_table_state(self):
        table = self.video_cues
        ids = self._dialogue_ids()
        return tuple(
            (ids[row],) + tuple(item.text() if (item := table.item(row, col)) else None
                  for col in range(table.columnCount()))
            for row in range(table.rowCount())
        )

    def _video_result_source_matches(self, source, signature):
        from .media_integrity import source_unchanged
        return source_unchanged(self.video_source.text().strip(), signature) and source_unchanged(source, signature)

    def _visual_extract_soft(self):
        from .embedded_subtitles import list_text_streams, extract_text_stream
        from .media_integrity import source_signature
        video = Path(self.video_source.text().strip())
        try:
            if not video.is_file():
                raise FileNotFoundError('Hãy chọn video trước.')
            source = str(video.resolve())
            signature = source_signature(source)
        except OSError as exc:
            QMessageBox.warning(self, 'Phụ đề mềm', str(exc))
            return

        def current():
            if self._video_result_source_matches(source, signature):
                return True
            self.video_ai_status.setText('Nguồn video đã thay đổi. Hãy chọn lại luồng phụ đề.')
            return False

        def found(streams):
            if not current():
                return
            if not streams:
                QMessageBox.information(self, 'Phụ đề mềm', 'Không có luồng phụ đề văn bản hỗ trợ. Hãy nhận dạng lời thoại hoặc nhập file phụ đề.')
                return
            labels = [f"#{stream['index']} · {stream['language']} · {stream['codec']} · {stream['title']}" for stream in streams]
            choice, ok = QInputDialog.getItem(self, 'Phụ đề mềm', 'Chọn luồng cần trích:', labels, 0, False)
            if not ok or not current():
                return
            if self.video_cues.rowCount() and QMessageBox.question(self, 'Thay phụ đề?', 'Thay danh sách hiện tại bằng luồng đã chọn?') != QMessageBox.Yes:
                return
            state = self._subtitle_table_state()
            loaded_path = getattr(self, '_video_loaded_path', None)
            stream = streams[labels.index(choice)]
            index = stream['index']

            def done(cues):
                if not current():
                    return
                if loaded_path != getattr(self, '_video_loaded_path', None) or state != self._subtitle_table_state():
                    self.video_ai_status.setText('Phiên phụ đề đã thay đổi. Hãy trích lại để áp dụng kết quả.')
                    return
                if not cues:
                    self.video_ai_status.setText('Luồng đã chọn không có câu phụ đề.')
                    return
                if not self._video_open_preview():
                    return
                import hashlib
                key = hashlib.sha256(repr((signature, index)).encode()).hexdigest()[:24]
                target = PROJECT_DIR / 'embedded_subtitles' / f'{key}.srt'
                target = publish_subtitles(cues, target, write_srt)
                self._last_visual_result = None
                self._video_saved_voice_bindings = {}
                self._video_cast_profiles = []
                self.video_srt.setText(str(target))
                self._video_load_srt(str(target))
                self._auto_subtitle_export(cues, source, 'Embedded', stream['language'])
                self._timeline_refresh()
                self._video_autosave_session()
                self.video_ai_status.setText(f'Đã trích {len(cues)} câu · {target}')
                self._video_show_editor()
            self.enqueue(extract_text_stream, source, index, success=done)
        self.enqueue(list_text_streams, source, success=found)

    def _video_show_editor(self):
        self._navigate_to_page(5)
        self._workspace_sections[5][1].setCurrentIndex(0)

    def _video_recognize(self, hybrid=False):
        if self._queue_active or self.queue or self.pro_timeline.canvas.locked:
            self.video_ai_status.setText('Chờ hàng đợi kết thúc và mở khóa Timeline trước khi nhận dạng lại.'); return
        video = self.video_source.text().strip()
        if not Path(video).is_file():
            QMessageBox.warning(self, 'Nhận dạng', 'Hãy chọn video trước.'); return
        # Preflight is intentionally synchronous and network-free. No task is queued
        # until the exact selected model is verified and the user makes a choice.
        from .chinese_asr import inspect_asr, MODELS
        self._refresh_asr_verifiers()
        model_name = self.video_asr_model.currentData()
        content_type=self._recognition_content() if not hybrid else 'dialogue'
        auto_vocal=content_type!='dialogue' and self.video_music_auto.isChecked()
        vocal_demucs=None
        if auto_vocal:
            from .vocal_separation import model_files
            from .model_manager import app_root
            root=app_root()
            python=root/'tools'/'vocal_env'/'Scripts'/'python.exe'
            repo=root/'models'/'demucs'
            try:
                if not python.is_file(): raise ValueError('Chưa cài môi trường Demucs.')
                model_files(repo)
            except (OSError,ValueError) as exc:
                QMessageBox.warning(self,'Tách vocal',str(exc)+' Chạy INSTALL_VOCAL.bat hoặc bỏ chọn tách tự động.'); return
            vocal_demucs=(str(python),str(repo))
        vocal_stem=self.video_music_stem.text().strip() if content_type!='dialogue' and not auto_vocal else ''
        if vocal_stem and not Path(vocal_stem).is_file():
            QMessageBox.warning(self,'Giọng hát đã tách','File vocal không tồn tại. Chọn lại hoặc xóa tùy chọn.'); return
        if vocal_stem and QMessageBox.question(self,'Vocal đã tách','Xác nhận file vocal đã căn từ mốc 0, cùng thời lượng với video. Nhận dạng chính dùng vocal; phục hồi vùng thiếu dùng âm thanh gốc.')!=QMessageBox.Yes: return
        if content_type!='dialogue' and model_name in MODELS:
            QMessageBox.warning(self,'Ca nhạc','Chọn model Whisper để nhận dạng ca nhạc hoặc hỗn hợp.'); return
        model_info = inspect_asr(model_name)
        if model_name in MODELS and not model_info['ready']:
            self._prepare_local_asr(model_name)
            return
        if not model_info['ready']:
            dialog = QMessageBox(self)
            dialog.setIcon(QMessageBox.Warning)
            dialog.setWindowTitle('Thiếu mô hình Whisper Offline')
            dialog.setText(f'Mô hình {model_name} chưa sẵn sàng.')
            dialog.setInformativeText('Thiếu: ' + ', '.join(model_info['missing']) + '\n' + model_info['path'] +
                                      '\nKhông có dữ liệu nào được tự động tải.')
            download_button = dialog.addButton('Tải mô hình', QMessageBox.AcceptRole)
            choose_button = dialog.addButton('Chọn mô hình khác', QMessageBox.ActionRole)
            dialog.addButton('Hủy', QMessageBox.RejectRole)
            dialog.exec()
            if dialog.clickedButton() is download_button:
                self.model_install_choice.setCurrentIndex(self.model_install_choice.findData(model_name))
                self._download_selected_whisper()
            elif dialog.clickedButton() is choose_button:
                self.video_asr_model.setFocus()
                self.video_asr_model.showPopup()
            return
        if self.video_cues.rowCount() and QMessageBox.question(
                self, 'Thay phụ đề?', 'Nhận dạng sẽ thay danh sách phụ đề hiện tại. Tiếp tục?') != QMessageBox.Yes:
            return
        if not self._video_open_preview(): return
        source_at_start = str(Path(video).resolve())
        from .media_integrity import source_signature
        try:
            signature = source_signature(source_at_start)
        except OSError as exc:
            self.video_ai_status.setText(f'Không đọc được nguồn nhận dạng: {exc}')
            return
        state = self._subtitle_table_state()
        independent_report = None
        if content_type=='dialogue' and self.video_asr_mode.currentData() != 'fast' and model_name not in MODELS and (self.video_asr_independent.isChecked() or self.video_asr_consensus.isChecked()):
            independent_report, _ = QFileDialog.getSaveFileName(self,'Lưu báo cáo đối chứng ASR','asr-review.json','JSON (*.json)')
            if not independent_report: return
        asr_options=dict(language=self.video_source_lang.text().strip() or 'auto',
                         model_size=self.video_asr_model.currentData(), beam_size=self.video_asr_beam.value(),
                         sensitivity=self.video_asr_sensitivity.currentData(),
                         audio_enhancement=self.video_asr_enhancement.currentData() if self.video_asr_enhancement.isEnabled() else "off",
                         alignment_mode=self.video_asr_alignment.currentData(), recognition_mode="manual" if self.video_asr_model.currentData() in ("paraformer-zh", "sensevoice") else self.video_asr_mode.currentData(),
                         glossary=self.video_asr_glossary.text(), gap_recovery=self.video_asr_gap.isChecked(), gap_verifier=self.video_asr_gap_verifier.currentData(),
                         rescan_gaps=self.video_asr_gap_rescan.isEnabled() and self.video_asr_gap_rescan.isChecked(),
                         independent_report=independent_report, consensus=self.video_asr_consensus.isChecked(),
                         checkpoint_dir=PROJECT_DIR/"asr_checkpoints" if self.video_asr_resume.isChecked() else None)
        from .recognition_workspace import normalize_options, hybrid_policy
        asr_options = normalize_options(asr_options)
        if content_type!='dialogue':
            asr_options.update(content_type=content_type,vocal_stem=vocal_stem or None,vocal_demucs=vocal_demucs,vocal_verify=self.video_music_verify.isChecked(),consensus=False,independent_report=None,gap_recovery=False,gap_verifier='none',rescan_gaps=False,audio_enhancement='off',alignment_mode='fast')
        speech_coverage = {'export_lyrics_lrc': self.video_music_lrc.isChecked()} if content_type!='dialogue' else {}
        asr_options['coverage_out'] = speech_coverage
        if asr_options['recognition_mode'] in ('speech_first','speech_first_speaker') or asr_options['audio_enhancement']=='recall_auto':
            asr_options['coverage_quality_dir']=PROJECT_DIR/'quality_reports'
        lang=asr_options['language']
        from .recognition_outcome import outcome as recognition_status
        def request_scope():
            return (self._recognition_content(),self.video_asr_model.currentData(),self.video_source_lang.text().strip() or 'auto',
                    self.video_asr_beam.value(),self.video_asr_sensitivity.currentData(),self.video_asr_mode.currentData(),
                    self.video_asr_enhancement.currentData(),self.video_asr_alignment.currentData(),self.video_asr_glossary.text(),
                    self.video_asr_gap.isChecked(),self.video_asr_gap_verifier.currentData(),self.video_asr_gap_rescan.isChecked(),
                    self.video_asr_resume.isChecked(),self.video_asr_independent.isChecked(),self.video_asr_consensus.isChecked(),
                    self.video_music_auto.isChecked(),self.video_music_stem.text().strip(),self.video_music_verify.isChecked(),
                    self.video_music_lrc.isChecked(),self.video_ocr_foreground.isChecked(),
                    tuple(sorted(self._video_locked_speaker_rows(self._video_collect_cues(),source_at_start))))
        try: captured_scope=request_scope()
        except Exception as exc:
            QMessageBox.warning(self,'Nhận dạng',str(exc));return
        def request_current():
            try:
                return (not self.pro_timeline.canvas.locked and source_at_start==getattr(self,'_video_loaded_path',None)
                        and self._video_result_source_matches(source_at_start,signature)
                        and self._subtitle_table_state()==state and request_scope()==captured_scope)
            except Exception:return False
        if not request_current():
            self.video_ai_status.setText('Nguồn hoặc cấu hình đã đổi. Chưa bắt đầu nhận dạng.');return
        if captured_scope[-1]:
            self.video_ai_status.setText('Đang có câu khóa vai. Mở khóa rõ ràng hoặc dùng Phục hồi lời thoại để giữ câu đã duyệt.');return
        if hybrid:
            visual_policy=hybrid_policy(asr_options['recognition_mode'])
            if visual_policy['profile']=='smart_hybrid' and self.video_ocr_foreground.isChecked():
                visual_policy['profile']='foreground'
            from .video_ocr import recognize_visual
            from .ocr_setup import ready_runtime
            try: ready_runtime('chi_sim','system')
            except Exception as exc:
                QMessageBox.warning(self,'OCR chưa sẵn sàng',str(exc)); return
            if lang not in ('zh','auto'):
                QMessageBox.warning(self,'Hybrid','Chế độ Hybrid hiện dành cho phụ đề tiếng Trung giản thể.'); return
            from .subtitle_region_auto import scan_region
            from .subtitle_region_dialog import select_region
            from .ocr_region_memory import lookup, remember
            region_settings=QSettings("VNVoice", "OCRRegions")
            saved_region=lookup(region_settings,video)
            choice=QMessageBox(self);choice.setWindowTitle('Vùng phụ đề cứng');choice.setText('Tìm vùng chữ tự động hoặc khoanh vùng trên ảnh xem trước.')
            automatic=choice.addButton('Tự động tìm',QMessageBox.AcceptRole)
            manual=choice.addButton('Khoanh vùng',QMessageBox.ActionRole)
            reuse=choice.addButton('Vùng đã lưu',QMessageBox.ActionRole) if saved_region else None
            choice.addButton('Hủy',QMessageBox.RejectRole);choice.exec()
            selected_region=choice.clickedButton()
            if selected_region is None or selected_region not in (automatic,manual,reuse): return
            def region_ready(result):
                if not request_current(): return recognition_status('incomplete',['stale_request'],published=False)
                if reuse is not None and selected_region is reuse: result=dict(result,fractions=saved_region)
                try: fractions=select_region(self,video,result)
                except Exception as exc: QMessageBox.warning(self,'Vùng OCR',str(exc)); return
                if fractions is None: return
                if not request_current(): return recognition_status('incomplete',['stale_request'],published=False)
                try: remember(region_settings,video,fractions)
                except (ValueError,OSError): pass
                report,_=QFileDialog.getSaveFileName(self,'Lưu báo cáo Hybrid','hybrid-review.json','JSON (*.json)')
                if not report: return
                if independent_report and Path(report).resolve()==Path(independent_report).resolve():
                    QMessageBox.warning(self,'Báo cáo','Chọn hai file báo cáo khác nhau.'); return
                if not request_current(): return recognition_status('incomplete',['stale_request'],published=False)
                self.video_ai_status.setText('Hybrid đã vào hàng đợi · xử lý offline')
                self.enqueue(recognize_visual,video,hybrid=True,asr_options=asr_options, fractions=fractions,language='chi_sim',fusion_preference='reconstruct',fusion_report=report,**visual_policy,
                             checkpoint_dir=PROJECT_DIR/'ocr_checkpoints' if asr_options['checkpoint_dir'] else None,
                             success=lambda result:self._video_hybrid_review_done(result,source_at_start,lang,signature,state,report,speech_coverage,request_current=request_current),
                             on_error=lambda error:self.video_ai_status.setText(f'Hybrid gián đoạn · {error}'))
            self.enqueue(scan_region,video,automatic=choice.clickedButton() is automatic,success=region_ready,
                         on_error=lambda error:self.video_ai_status.setText(f'Tìm vùng OCR lỗi · {error}. Thử Khoanh vùng.'))
        else:
            self.video_ai_status.setText('ASR đã vào hàng đợi · xử lý offline')
            alignment_evidence = {} if content_type=='dialogue' and asr_options['checkpoint_dir'] else None
            if alignment_evidence is not None:
                asr_options['alignment_evidence'] = alignment_evidence
            self.enqueue(transcribe_video,video,**asr_options,
                         success=lambda cues:self._video_recognize_done(cues,source_at_start,lang,signature,state,speech_coverage,alignment_evidence=alignment_evidence,request_current=request_current),
                         on_error=lambda error:self.video_ai_status.setText(f'Nhận dạng gián đoạn · {error}'))

    def _video_hybrid_review_done(self, result, source, language, signature, state, report_path, coverage=None, request_current=None):
        from .subtitle_reconstruction import apply_visual_choices
        from .video_ocr import atomic_json
        from .recognition_outcome import outcome as recognition_status
        def unchanged():
            return (request_current is None or request_current()) and self._video_result_source_matches(source,signature) and self._subtitle_table_state()==state and source==getattr(self,'_video_loaded_path',None)
        if not unchanged():
            self.video_ai_status.setText('Nguồn hoặc phụ đề đã thay đổi; bỏ kết quả Hybrid.'); return recognition_status('incomplete',['stale_request'],published=False)
        report=result['fusion_review']; candidates=report.get('manual_candidates',[])
        recovery=report.get('recovery_candidates',[])
        dialog=QDialog(self); dialog.setWindowTitle('Duyệt ASR + OCR'); dialog.resize(820,520)
        layout=QVBoxLayout(dialog)
        count=sum(bool(r['needs_review']) for r in report['comparisons'])
        note=QLabel(f"Đã ghép {len(report['merges'])} nhóm khớp chữ; {count} vùng OCR cần rà soát. Chọn đề xuất sau khi kiểm tra nguồn. Bỏ chọn để giữ ASR. Các vùng chưa đủ bằng chứng nằm trong báo cáo JSON.")
        note.setWordWrap(True); layout.addWidget(note)
        evidence=report.get('hybrid_evidence',{}).get('counts',{})
        timing=report.get('ocr_timing',{})
        clock_counts=report.get('timing_authority',{}).get('counts',{})
        if clock_counts:
            clock_note=QLabel(f"Mốc hiển thị và lời nói độc lập · {clock_counts.get('timing_difference',0)} vùng lệch trên 150 ms · {clock_counts.get('unresolved',0)} vùng chưa đủ bằng chứng. Không tự sửa mốc theo OCR.")
            clock_note.setWordWrap(True); layout.addWidget(clock_note)
        budget=report.get('recovery_budget',{})
        dynamic=report.get('dynamic_scan',{})
        guidance=report.get('visual_guidance',{})
        if dynamic:
            label=QLabel(f"OCR động: {dynamic.get('grid_fps',0)} FPS · {dynamic.get('light_reused',0)} mẫu ánh sáng ổn định · {dynamic.get('foreground_reused',0)} mẫu nét chữ tái sử dụng · VAD xác nhận {guidance.get('confirmed',0)} vùng từ gợi ý OCR")
            label.setWordWrap(True); layout.addWidget(label)
        if evidence:
            summary=QLabel(f"Khớp chữ: {evidence.get('agreement',0)} · Xung đột chữ/số: {evidence.get('text_conflict',0)+evidence.get('numeric_conflict',0)} · Chỉ OCR: {evidence.get('visual_only',0)} · Chỉ ASR: {evidence.get('speech_only',0)} · Mơ hồ/chữ yếu: {evidence.get('ambiguous',0)+evidence.get('weak_visual',0)}")
            summary.setWordWrap(True); layout.addWidget(summary)
        if timing or budget:
            detail=QLabel(f"Mốc OCR đã tinh chỉnh: {timing.get('refined',0)} · Hoãn: {timing.get('deferred',0)} · Vùng phục hồi dự kiến: {budget.get('planned',0)}/{budget.get('eligible',0)}")
            detail.setWordWrap(True); layout.addWidget(detail)
        table=QTableWidget(len(candidates)+len(recovery),4); table.setHorizontalHeaderLabels(['Chọn','Vùng đối chiếu','ASR','Đề xuất'])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for col in (0,1): table.horizontalHeader().setSectionResizeMode(col,QHeaderView.ResizeToContents)
        for col in (2,3): table.horizontalHeader().setSectionResizeMode(col,QHeaderView.Stretch)
        for i,c in enumerate(candidates):
            old=c['original']; item=QTableWidgetItem(str(i+1)); item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable); item.setCheckState(Qt.Unchecked); table.setItem(i,0,item)
            table.setItem(i,1,QTableWidgetItem(srt_time(old['start_ms'])+' – '+srt_time(old['end_ms'])))
            table.setItem(i,2,QTableWidgetItem(old['text'])); table.setItem(i,3,QTableWidgetItem(c['proposed_text']))
        for offset,c in enumerate(recovery,len(candidates)):
            old=c['original']; item=QTableWidgetItem(str(offset+1)); item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable); item.setCheckState(Qt.Unchecked); table.setItem(offset,0,item)
            table.setItem(offset,1,QTableWidgetItem(srt_time(c.get('aligned_start_ms',c['start_ms']))+' – '+srt_time(c.get('aligned_end_ms',c['end_ms']))))
            table.setItem(offset,2,QTableWidgetItem(' / '.join(x['text'] for x in c.get('original_group',[old])) if old else 'Thiếu câu · mốc OCR tạm'))
            table.setItem(offset,3,QTableWidgetItem(c['text']+' [2 ASR + OCR; '+('CTC' if c.get('timing_status')=='ctc_supported' else 'mốc chưa căn CTC')+']'))
        recovery_note=QLabel(f"Phục hồi: {len(recovery)} đề xuất có 2 ASR đồng thuận. Nhóm nhiều đoạn cần Sherpa xác nhận một người nói. Câu không có CTC vẫn cần kiểm tra mốc thời gian. " + ' '.join(report.get('recovery_warnings',[])))
        recovery_note.setWordWrap(True); layout.addWidget(recovery_note)
        layout.addWidget(table)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('Áp dụng kết quả và các sửa đã chọn'); buttons.button(QDialogButtonBox.Cancel).setText('Giữ bảng hiện tại')
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
        if dialog.exec()!=QDialog.Accepted:return recognition_status('needs_review',['review_declined'],published=False)
        if not unchanged():return recognition_status('incomplete',['stale_request'],published=False)
        try:
            selected=[i for i in range(len(candidates)) if table.item(i,0).checkState()==Qt.Checked]
            cues,final_report=apply_visual_choices(result['cues'],report,selected)
            from .subtitle_recovery import apply_recovery
            cues,final_report=apply_recovery(cues,final_report,[i for i in range(len(recovery)) if table.item(len(candidates)+i,0).checkState()==Qt.Checked])
            atomic_json(report_path,final_report)
        except Exception as exc:
            QMessageBox.warning(self,'Hybrid',str(exc)); return recognition_status('failed',['review_error'],published=False)
        return self._video_recognize_done(cues,source,language,signature,state,coverage, timing_audit_matches=False,request_current=request_current)

    def _video_recognize_done(self, cues, source_at_start=None, language="auto", signature=None, state=None, coverage=None, alignment_evidence=None, timing_audit_matches=True,request_current=None):
        from .recognition_outcome import outcome as recognition_status,classify
        if request_current is not None and not request_current():
            self.video_ai_status.setText('Nguồn, khóa vai hoặc cấu hình đã đổi; giữ nguyên phụ đề.')
            return recognition_status('incomplete',['stale_request'],published=False)
        if signature is not None and not self._video_result_source_matches(source_at_start, signature):
            self.video_ai_status.setText("Nguồn đã bị thay đổi; giữ nguyên phụ đề hiện tại.")
            return recognition_status('incomplete',['stale_request'],published=False)
        if source_at_start and (source_at_start != getattr(self, '_video_loaded_path', None) or source_at_start != str(Path(self.video_source.text().strip()).resolve())):
            self.video_ai_status.setText('Đã bỏ kết quả nhận dạng của video cũ; video hiện tại không bị thay đổi.')
            return recognition_status('incomplete',['stale_request'],published=False)
        if state is not None and state != self._subtitle_table_state():
            self.video_ai_status.setText('Phụ đề đã được chỉnh sửa. Hãy chạy lại nhận dạng để thay thế.')
            return recognition_status('incomplete',['stale_request'],published=False)
        from .stage_report import recognition_stages
        from .recognition_report import recognition_diagnostics, diagnostic_issues, completion_text
        coverage = coverage if isinstance(coverage, dict) else None
        diagnostics = recognition_diagnostics(coverage)
        metrics = {'cue_count':len(cues)}
        if (coverage or {}).get('lyrics_profile'):
            metrics['lyrics_profile']=coverage['lyrics_profile']
            if 'lyrics_original_review' in coverage: metrics['lyrics_original_review']=coverage['lyrics_original_review']
        if diagnostics:
            metrics['recognition_diagnostics'] = diagnostics
        diagnostic_flags = diagnostic_issues(diagnostics)
        measured = recognition_stages((coverage or {}).get('recognition_performance'))
        if measured:
            self._record_quality('ASR stages', source_at_start or self.video_source.text(), metrics=measured, scope='execution stages; inclusive; not output quality')
        if not cues:
            self._record_quality('ASR', source_at_start or self.video_source.text(), [(0,'warning','Không có câu nhận dạng')] + diagnostic_flags, metrics)
            self.video_ai_status.setText('Không nhận dạng được lời thoại; giữ nguyên phụ đề hiện tại. Có thể dùng Biên tập → Phục hồi lời thoại.')
            if (coverage or {}).get('lyrics_original_proposals') and source_at_start and signature is not None:
                from .deep_gap_recovery import DeepGapReview
                proposals=DeepGapReview([Cue(a,b,t) for a,b,t in coverage['lyrics_original_proposals']],coverage['lyrics_original_review'])
                self._video_review_missing_regions(proposals,source_at_start,signature,self._subtitle_table_state(),self._video_collect_cues())
            return recognition_status('incomplete',['no_cues'],published=False)
        from .subtitle_quality import asr_review
        duration = self._video_project_duration() or None
        issues = asr_review(cues, duration_ms=duration, language=language)
        if (coverage or {}).get('lyrics_profile'):
            issues=[(row,severity,msg) for row,severity,msg in issues if not msg.startswith('Vùng thoại dài hơn 5 giây')]
            issues.extend((i+1,'warning','Lời hát chưa đủ độ tin cậy; nghe lại nguồn') for i in (coverage or {}).get('lyrics_uncertain_rows',[]) if type(i) is int and 0<=i<len(cues))
        if any(severity == 'error' for _, severity, _ in issues):
            self._record_quality('ASR', source_at_start or self.video_source.text(), list(issues) + diagnostic_flags, metrics, 'invalid timing; candidate rejected')
            self.video_ai_status.setText('ASR có timecode không hợp lệ; giữ nguyên phụ đề hiện tại.')
            return recognition_status('failed',['invalid_timing'],published=False)
        from .recognition_publication import recognition_transaction,PublicationRollbackError
        try:
            with recognition_transaction(self):
                self._alignment_translation_link = None
                self._shared_alignment_evidence = alignment_evidence
                from .speech_workspace import build_speech_map
                final_outcome=classify(cues,coverage)
                self._speech_map_stamp = build_speech_map(coverage, source_at_start, signature) if coverage is not None else None
                from .completion_guidance import attach_guidance
                self._speech_map_stamp=attach_guidance(self._speech_map_stamp,cues,(coverage or {}).get('quality_control'))
                self.video_cues.setRowCount(0)
                # Recognition timestamps are preserved; manual correction is explicit.
                for cue in cues: self._video_append_cue(cue, refresh_voices=False)
                from .pre_dub_timing import make_stamp
                self._pre_dub_audit_stamp = make_stamp(cues, source_at_start, signature, diagnostics) if timing_audit_matches else None
                review = {}
                for row, severity, message in issues:
                    review.setdefault(row-1, []).append(message)
                from .review_alternatives import alternatives, bind
                hints=alternatives(cues,coverage)
                for row,hint in hints.items():
                    review.setdefault(row,[]).append('Lượt thử khác nghe được “'+hint+'”. Cần nghe nguồn trước khi sửa.')
                for row, messages in review.items():
                    item = self.video_cues.item(row, 2)
                    if item is not None:
                        item.setForeground(QColor('#e6a23c'))
                        item.setToolTip('ASR · '+ ' | '.join(messages))
                self._video_refresh_speaker_voices()
                if cues: self.video_cues.selectRow(0)
                self._timeline_refresh()
                self._video_refresh_caption_at(self.video_player.position())
        except PublicationRollbackError:
            self.video_ai_status.setText('Không thể phục hồi bảng; kiểm tra phiên lưu trước đó.')
            return recognition_status('failed',['rollback_error'],published=False)
        except Exception as exc:
            self.video_ai_status.setText('Không thể cập nhật phụ đề; bảng cũ được giữ lại hoặc phục hồi.')
            return recognition_status('failed',['publication_error'],published=False)
        self._review_alternatives=bind(signature,cues,hints)
        self._editor_history.clear()
        final_outcome['published']=True
        metrics['recognition_outcome']=final_outcome
        from .recognition_quality_controller import quality_issues
        quality=(coverage or {}).get('quality_control',{})
        if quality: metrics['quality_control']=quality
        self._record_quality('ASR', source_at_start or self.video_source.text(), list(issues) + diagnostic_flags + quality_issues(quality), metrics, 'timing and text rules; not CER; diagnostics are execution evidence')
        is_lyrics=bool((coverage or {}).get('lyrics_profile'))
        self._auto_subtitle_export(cues, source_at_start or self.video_source.text(), 'Lyrics' if is_lyrics else 'ASR', language)
        if is_lyrics and coverage.get('export_lyrics_lrc'):
            from .music_subtitles import write_enhanced_lrc, write_timed_lyrics_vtt
            try:
                path=publish_subtitles(cues,self._named_export(source_at_start or self.video_source.text(),'Karaoke','.lrc',language=language),lambda rows,target:write_enhanced_lrc(rows,target,coverage.get('lyrics_word_evidence',{})))
                self.statusBar().showMessage('Đã lưu LRC Karaoke: '+str(path),15000)
            except Exception as exc:
                QMessageBox.warning(self,'Xuất LRC','Phụ đề vẫn giữ nguyên; chưa xuất được LRC: '+str(exc))
            try:
                path=publish_subtitles(cues,self._named_export(source_at_start or self.video_source.text(),'Karaoke','.vtt',language=language),lambda rows,target:write_timed_lyrics_vtt(rows,target,coverage.get('lyrics_word_evidence',{})))
                self.statusBar().showMessage('Đã lưu WebVTT Karaoke: '+str(path),15000)
            except Exception as exc:
                QMessageBox.warning(self,'Xuất WebVTT','Phụ đề vẫn giữ nguyên; chưa xuất được VTT: '+str(exc))
        self._video_autosave_session()
        gap_scan = (coverage or {}).get('gap_scan')
        if isinstance(gap_scan, dict) and gap_scan.get('new_spans'):
            self.pro_timeline.set_track_visible(5,True)
        message = completion_text(len(cues), len(review), diagnostics)
        if (coverage or {}).get('lyrics_profile'):
            message=message.replace('câu thoại','dòng lời hát/hỗn hợp') + ' Quét vùng thiếu sau ASR.'
        if final_outcome['outcome'] in ('incomplete','paused') and (coverage or {}).get('recognition_outcome'):
            message += ' '+final_outcome['outcome_label']+'; tiếp tục trong Hoàn thiện phụ đề.'
        self.video_status.setText(message)
        self.video_ai_status.setText(message)
        if is_lyrics and coverage.get('lyrics_original_proposals') and source_at_start and signature is not None:
            from .deep_gap_recovery import DeepGapReview
            proposals=DeepGapReview([Cue(a,b,t) for a,b,t in coverage['lyrics_original_proposals']],coverage['lyrics_original_review'])
            self._video_review_missing_regions(proposals,source_at_start,signature,self._subtitle_table_state(),self._video_collect_cues())
        elif source_at_start and signature is not None:
            completed_state=self._subtitle_table_state()
            self._video_offer_completion(source_at_start,signature,completed_state)
        # Diarization is intentionally manual-only: never enqueue it from ASR completion.
        return final_outcome

    def _video_locked_speaker_rows(self, cues, source):
        from .speaker_director_pro import cue_keys
        from .speech_timing import locked_rows
        data = load_casting(source, PROJECT_DIR) or {}
        return locked_rows(cue_keys(cues), [c.speaker for c in cues], data.get('locked_labels', {}))

    def _video_edit_speaker_locks(self, enabled):
        try:
            from .speaker_director_pro import cue_keys
            from .speech_timing import edit_locks, locked_rows
            source = getattr(self, '_video_loaded_path', None)
            if not source or not Path(source).is_file():
                raise ValueError('Hãy nạp video trước.')
            cues = self._video_collect_cues()
            keys = cue_keys(cues)
            labels = [c.speaker for c in cues]
            rows = sorted({i.row() for i in self.video_cues.selectionModel().selectedRows()})
            if not rows:
                raise ValueError('Chọn dòng phụ đề cần khóa hoặc mở khóa.')
            data = load_casting(source, PROJECT_DIR) or {}
            locks = edit_locks(keys, labels, data.get('locked_labels', {}), rows, enabled)
            save_casting(source, PROJECT_DIR, getattr(self, '_video_cast_profiles', []),
                         getattr(self, '_video_saved_voice_bindings', {}),
                         {str(i): label for i, label in enumerate(labels)}, cue_keys=keys, locks=locks)
            count = len(locked_rows(keys, labels, locks))
            self.video_ai_status.setText(f'Có {count} câu được khóa. Nhãn trống hoặc cue trùng hoàn toàn không được khóa.')
        except Exception as exc:
            QMessageBox.warning(self, 'Khóa nhãn', str(exc))

    def _video_commit_review_roles(self, source, signature, cues, data, bindings, rows, role, protect, voice=None, allow_locked=False):
        from .speaker_director_pro import cue_keys
        from .speaker_report import plan_manual_roles
        if (getattr(self, '_video_loaded_path', None) != source or not self._video_result_source_matches(source, signature) or cues != self._video_collect_cues()
                or bindings != getattr(self, '_video_saved_voice_bindings', {}) or (load_casting(source, PROJECT_DIR) or {}) != data):
            raise ValueError('Nguồn, nhãn hoặc giọng đã thay đổi. Hãy mở lại bảng duyệt.')
        keys = cue_keys(cues)
        labels, updated, rows = plan_manual_roles(cues, rows, role, protect, data.get('locked_labels', {}), allow_locked=allow_locked)
        bindings = dict(bindings)
        if voice is not None: bindings[role] = voice
        save_casting(source, PROJECT_DIR, getattr(self, '_video_cast_profiles', []), bindings,
                     {str(i): label for i, label in enumerate(labels)}, cue_keys=keys, locks=updated)
        blocked = self.video_cues.blockSignals(True)
        try:
            for row in rows:
                item = QTableWidgetItem(role); item.setToolTip('Nhãn do người dùng xác nhận')
                self.video_cues.setItem(row, 4, item)
        finally: self.video_cues.blockSignals(blocked)
        self._video_saved_voice_bindings = bindings
        self._video_refresh_speaker_voices()
        self.video_cues.selectRow(rows[0])
        self._timeline_refresh(); self._video_autosave_session()
        self.video_ai_status.setText(f'Đã lưu vai {role} cho {len(rows)} câu. Kiểm tra và tạo lại lồng tiếng nếu đã có audio.')
        return self._video_collect_cues(), load_casting(source, PROJECT_DIR) or {}, dict(self._video_saved_voice_bindings)

    def _video_review_roles(self):
        from .speaker_review import SpeakerReview
        from .media_integrity import source_signature
        from .speaker_director_pro import cue_keys
        from .speech_timing import locked_rows
        try:
            source = getattr(self, '_video_loaded_path', None); cues = self._video_collect_cues()
            if not source or not cues: raise ValueError('Hãy nạp video và phụ đề trước.')
            signature = source_signature(source)
            if not self._video_result_source_matches(source, signature): raise ValueError('Hãy mở lại video.')
            data = load_casting(source, PROJECT_DIR) or {}
            bindings = dict(getattr(self, '_video_saved_voice_bindings', {}))
            locked = locked_rows(cue_keys(cues), [c.speaker for c in cues], data.get('locked_labels', {}))
            evidence = [item.toolTip() if (item := self.video_cues.item(i, 4)) else '' for i in range(len(cues))]
            self.video_player.pause()
            def commit(row, role, voice, protect):
                nonlocal cues, data, bindings
                cues, data, bindings = self._video_commit_review_roles(source, signature, cues, data, bindings, [row], role, protect, voice, allow_locked=True)
                return cues, locked_rows(cue_keys(cues), [c.speaker for c in cues], data.get('locked_labels', {})), bindings
            dialog = SpeakerReview(self, source, cues, locked, bindings, list_voices(), evidence, commit=commit)
            selected = self._video_selected_row()
            if 0 <= selected < len(cues):
                dialog.filter.setChecked(False); dialog.rows.setCurrentItem(dialog.rows.topLevelItem(selected))
            try: dialog.exec()
            finally: dialog.deleteLater()
        except Exception as exc: QMessageBox.warning(self, 'Duyệt vai', str(exc))

    def _video_diarize(self):
        self._video_diarize_impl()

    def _video_diarize_impl(self, retry_unknown=False, retry_selected=False, report_rows=None):
        if report_rows is not None:
            retry_selected = True
        video = self.video_source.text().strip()
        if not Path(video).is_file():
            QMessageBox.warning(self, 'Phân vai', 'Hãy nạp video trước.')
            return
        if not self.video_cues.rowCount():
            QMessageBox.warning(self, 'Phân vai', 'Hãy nhận dạng hoặc nạp phụ đề trước.')
            return
        if (retry_unknown or retry_selected) and self.video_speaker_mode.currentData() != 'gender':
            QMessageBox.information(self, 'Phân vai', 'Chọn chế độ chỉ Nam/Nữ để phân tích lại các câu chưa rõ.')
            return
        if self._queue_active or self.queue:
            self.video_ai_status.setText('Đã có tác vụ đang chạy. Chờ hoàn tất trước khi phân vai.')
            return
        from .media_integrity import source_signature
        try:
            signature = source_signature(video)
        except OSError as exc:
            self.video_ai_status.setText(f'Không đọc được nguồn phân vai: {exc}')
            return
        variant = self.video_classifier_variant.currentData()
        if self.video_speaker_mode.currentData() in ('combined', 'gender'):
            from .voice_classifier import model_path, valid_model
            if not valid_model(model_path(variant), variant):
                QMessageBox.warning(self, 'Thiếu model Nam/Nữ', 'Chạy INSTALL_VOICE_CLASSIFIER.bat với biến VNVOICE_VOICE_CLASSIFIER_VARIANT phù hợp trước.')
                return
        from .speaker_diarization import engine_ready
        backend = self.video_speaker_engine.currentData()
        if not engine_ready(backend):
            QMessageBox.warning(self, 'Thiếu engine',
                f'Không tìm thấy {backend}. Xem docs/SHERPA.md để cài đúng môi trường.')
            return
        if backend == 'sherpa_onnx':
            from .sherpa_models import missing, model_root
            absent = missing()
            if absent:
                self.video_ai_status.setText('Thiếu model Sherpa: ' + ', '.join(absent))
                answer = QMessageBox.question(self, 'Thiếu model Sherpa',
                    f'{model_root()}\nThiếu: {", ".join(absent)}\nMở Cài đặt để tải hoặc chọn thư mục model?')
                if answer == QMessageBox.Yes:
                    self._open_model_center()
                return
        if self.video_speaker_mode.currentData() == 'gender' and (retry_unknown or retry_selected):
            try:
                cues = self._video_collect_cues()
                from .speaker_director_pro import cue_keys
                source = str(Path(video).resolve())
                keys = cue_keys(cues)
                old_labels = [c.speaker for c in cues]
                from .speech_timing import retry_rows
                rows = retry_rows(old_labels) if retry_unknown else list(range(len(cues)))
                if retry_selected:
                    if report_rows is not None:
                        from .speaker_report import eligible_retry_rows
                        rows = eligible_retry_rows(cues, report_rows, self._video_locked_speaker_rows(cues, source))
                    else:
                        rows = sorted({i.row() for i in self.video_cues.selectionModel().selectedRows()})
                locked = self._video_locked_speaker_rows(cues, source)
                rows = [i for i in rows if i not in locked]
                if not rows:
                    self.video_ai_status.setText('Không có dòng phù hợp để phân tích (kiểm tra dòng chọn, nhãn và khóa).')
                    return
                self.video_ai_status.setText('Đang đối chứng người nói toàn video; chỉ cập nhật câu đã chọn…')
                self.enqueue(diarize_video, source, '', self.video_speaker_count.value(), '',
                    backend=backend, cues=[(c.start_ms,c.end_ms) for c in cues], pcm_checkpoint_dir=PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None, split_clusters=(self.video_speaker_count.value() == 0 and self.video_split_clusters.isChecked()) if hasattr(self, 'video_split_clusters') else None,
                    success=lambda turns: self._video_diarize_done(turns, source, 'gender', keys, old_labels, signature, rows=rows, variant=variant),
                    on_error=lambda error: self._video_gender_mode_failed(error, source))
            except Exception as exc:
                QMessageBox.warning(self, 'Phân vai', str(exc))
            return
        try:
            cues = self._video_collect_cues()
        except Exception as exc:
            QMessageBox.warning(self, 'Phụ đề không hợp lệ', str(exc))
            return
        from .speaker_director_pro import cue_keys
        keys = cue_keys(cues)
        old_labels = [c.speaker for c in cues]
        regions = [(c.start_ms, c.end_ms) for c in cues]
        source = str(Path(video).resolve())
        mode = self.video_speaker_mode.currentData()
        self.video_ai_status.setText(f'Đang phân vai bằng {backend} · {mode} (tiến trình riêng)…')
        self.enqueue(diarize_video, video, '', self.video_speaker_count.value(), '',
            backend=backend, cues=regions, pcm_checkpoint_dir=PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None, split_clusters=(self.video_speaker_count.value() == 0 and self.video_split_clusters.isChecked()) if hasattr(self, 'video_split_clusters') else None,
            success=lambda turns: self._video_diarize_done(turns, source, mode, keys, old_labels, signature, variant=variant),
            on_error=lambda err: self._video_diarize_failed(err, source, backend))

    def _video_direct_gender_done(self, results, source, keys, old_labels, rows=None, timing=None, signature=None, speaker_evidence=None, decision_reasons=None, stage_performance=None):
        from .speaker_director_pro import cue_keys
        if source != getattr(self, '_video_loaded_path', None) or (
                signature is not None and not self._video_result_source_matches(source, signature)):
            self.video_ai_status.setText('Nguồn phân loại giọng đã thay đổi. Hãy phân tích lại.')
            return
        cues = self._video_collect_cues()
        rows = list(range(len(cues))) if rows is None else rows
        if cue_keys(cues) != keys or [c.speaker for c in cues] != old_labels or len(results) != len(rows) or any(i < 0 or i >= len(cues) for i in rows):
            self.video_ai_status.setText('Phụ đề đã thay đổi; bỏ kết quả cũ để tránh ghi nhầm.')
            return
        locked = self._video_locked_speaker_rows(cues, source)
        self.video_cues.blockSignals(True)
        try:
            from .speech_timing import evidence_text
            timing = timing if timing is not None else getattr(results, 'timing', [])
            for j, (row, (label, score)) in enumerate(zip(rows, results)):
                if row in locked:
                    continue
                item = QTableWidgetItem(label)
                tip = f'Điểm model: {score:.2f} (không phải xác suất chính xác đã hiệu chuẩn)'
                if j < len(timing) and timing[j] is not None:
                    tip += '\n' + evidence_text(timing[j])
                if speaker_evidence is not None and j < len(speaker_evidence):
                    tip += '\n' + speaker_evidence[j]
                item.setToolTip(tip)
                if self.video_cast_review.isChecked() and ('Chưa rõ' in label or 'Chưa xác định' in label):
                    item.setForeground(QColor('#e6b35a'))
                self.video_cues.setItem(row, 4, item)
        finally:
            self.video_cues.blockSignals(False)
        if len(rows) == len(cues) and not locked:
            self._video_cast_profiles = []
        self._video_refresh_speaker_voices()
        # Do not silently bind TTS before the user reviews the new classifier.
        self._video_persist_casting()
        unknown = sum('Chưa xác định' in label or 'Chưa rõ' in label for row, (label, score) in zip(rows, results) if row not in locked)
        warnings = sum(bool(e and e.flags) for j, e in enumerate(timing) if j < len(rows) and rows[j] not in locked)
        applied = sum(row not in locked for row in rows)
        self._record_quality('Speaker classification', source, [(row+1,'warning','Nhãn chưa rõ') for row,(label,score) in zip(rows,results) if row not in locked and ('Chưa rõ' in label or 'Chưa xác định' in label)], {'applied':applied,'unknown':unknown,'vad_warnings':warnings}, 'Acoustic labels; not calibrated accuracy')
        if stage_performance:
            self._record_quality('Speaker classification stages', source, metrics=stage_performance, scope='execution stages; inclusive; not output quality')
        self._timeline_refresh()
        previous_report = getattr(self, '_speaker_report_snapshot', None)
        self._speaker_report_snapshot = None
        if decision_reasons is not None:
            from .speaker_report import merge_retry_evidence
            old_evidence = previous_report[2] if previous_report and previous_report[:2] == (source, signature) and signature is not None else None
            self._speaker_report_snapshot = (source, signature, merge_retry_evidence(cues, self._video_collect_cues(), rows, decision_reasons, locked, old_evidence))
            from .speaker_identity import binary_decision_summary, binary_reason_text
            summary = binary_decision_summary([(result, reason) for row, result, reason in zip(rows, results, decision_reasons) if row not in locked])
            self.video_ai_status.setToolTip('Nguyên nhân chưa xác định (không phải độ chính xác):\n' + '\n'.join(f'{binary_reason_text(k)}: {v}' for k,v in sorted(summary['rejected'].items(), key=lambda x: -x[1])))
        else:
            self.video_ai_status.setToolTip('')
        self.video_ai_status.setText(f'ONNX: {applied} câu cập nhật · {unknown} chưa rõ · {warnings} cảnh báo VAD. Rê chuột vào nhãn để xem; kiểm tra trước khi gán TTS.')
        self._video_autosave_session()

    def _video_speaker_context_review(self):
        from .speaker_report import build_report
        from .speaker_context_review import managed_review
        try:
            source, identity, state, cues = self._video_recovery_context()
            if not cues: raise ValueError('Chưa có phụ đề nguyên ngữ.')
            saved = getattr(self, '_speaker_report_snapshot', None)
            evidence = saved[2] if saved and saved[0] == source and saved[1] == identity else None
            locked = self._video_locked_speaker_rows(cues, source)
            report = build_report(cues, locked, evidence)
            if not report['reviewable']: raise ValueError('Không có câu chưa rõ và chưa khóa.')
            presets = {'Nhanh': (4,4), 'Cân bằng': (20,6), 'Chuyên sâu': (40,8)}
            mode, ok = QInputDialog.getItem(self, 'AI kiểm chứng vai', 'Chỉ gợi ý câu cần nghe; không tự đổi vai. Xác nhận phụ đề nguyên ngữ.', list(presets), 0, False)
            if not ok: return
            budget, size = presets[mode]
            self.enqueue(managed_review, report, budget=budget, batch_size=size,
                checkpoint=PROJECT_DIR/'speaker_ai_checkpoint.sqlite3', namespace=str(source)+repr(identity),
                success=lambda result: self._video_speaker_context_done(result, source, identity, state, cues, locked, report))
        except Exception as exc: QMessageBox.warning(self, 'AI kiểm chứng vai', str(exc))

    def _video_speaker_context_done(self, result, source, identity, state, cues, locked, report=None):
        def current():
            return (self._video_recovery_current(source, identity, state)
                    and set(self._video_locked_speaker_rows(self._video_collect_cues(), source)) == set(locked))
        if not current():
            self.video_ai_status.setText('Nguồn, phụ đề hoặc khóa đã đổi; bỏ kết quả AI.'); return
        dialog = QDialog(self); dialog.setWindowTitle('AI kiểm chứng ngữ cảnh hội thoại'); dialog.resize(800,480)
        layout = QVBoxLayout(dialog)
        note = QLabel(f"Đã kiểm tra {result['reviewed']}/{result['eligible']} câu · còn {result['unreviewed']} · {result['calls']} lượt AI mới · {result['restored_batches']} nhóm khôi phục" + (' · kết quả một phần/lỗi AI' if result['failed'] or result['invalid_batches'] else '') + (' · lỗi checkpoint' if result['checkpoint_errors'] else '') + '\nChỉ gợi ý nghe kiểm tra; không xác định danh tính hay giới tính.')
        note.setWordWrap(True); layout.addWidget(note)
        def export_audit():
            path, _ = QFileDialog.getSaveFileName(dialog, 'Lưu kết quả nghiệm thu AI', 'speaker_context_done.json', 'JSON (*.json)')
            if path:
                try:
                    from .emotional_dubbing import atomic_json
                    atomic_json(path, result)
                except Exception as exc: QMessageBox.warning(dialog, 'Lưu kết quả AI', str(exc))
        audit_btn = QPushButton('Lưu kết quả nghiệm thu JSON'); audit_btn.clicked.connect(export_audit)
        listing = QListWidget(); layout.addWidget(listing)
        for item in result['suggestions']:
            kind = 'Nghi chuyển lượt nói' if item['kind']=='turn_change' else 'Nghi lời dẫn'
            entry = QListWidgetItem(f"#{item['row']} · {srt_time(item['start_ms'])} · {kind} · {item['quote']} · {item['reason']}")
            entry.setData(Qt.UserRole, item['row']-1); listing.addItem(entry)
        def jump():
            item = listing.currentItem()
            if item is None: return
            if not current(): QMessageBox.warning(dialog, 'AI kiểm chứng vai', 'Dữ liệu đã thay đổi.'); return
            row = item.data(Qt.UserRole)
            self.video_cues.selectRow(row); self.video_cues.scrollToItem(self.video_cues.item(row,2))
            self._video_seek_to(cues[row].start_ms); dialog.accept()
        go = QPushButton('Đi tới câu để nghe kiểm tra'); go.clicked.connect(jump)
        listing.itemDoubleClicked.connect(lambda *_: jump())
        if listing.count(): listing.setCurrentRow(0)
        else: go.setEnabled(False)
        acoustic = QPushButton('Đối chứng danh tính bằng mẫu giọng (thử nghiệm)')
        acoustic.setEnabled(bool(report and result['suggestions']))
        def start_acoustic():
            if not current(): return
            dialog.accept()
            self._video_acoustic_workspace(source, identity, state, cues, locked, report, result)
        acoustic.clicked.connect(start_acoustic); layout.addWidget(_CompactCommandBar(go, acoustic, audit_btn))
        dialog.exec()

    def _video_undo_av_resolution(self):
        try:
            history = getattr(self, '_av_resolution_history', None)
            if history is None: raise ValueError('Chưa có lần áp dụng để hoàn tác.')
            source, identity, state, cues = self._video_recovery_context()
            changes = history.restore(source, identity, state, self._video_locked_speaker_rows(cues, source), getattr(self, '_video_saved_voice_bindings', {}))
            self._video_apply_acoustic_changes(changes)
            self._av_resolution_history = None
            self.video_ai_status.setText(f'Đã hoàn tác {len(changes)} câu.')
            return True
        except Exception as exc:
            QMessageBox.warning(self, 'Hoàn tác đối chứng', str(exc))
            return False

    def _video_unified_speaker_review(self):
        from .visual_speaker_workspace import snapshot_report, review_intervals, valid_model_paths
        from .visual_model_setup import installed_paths, sface_path
        from .unified_av_workspace import review_unified_project, review_entries, SessionEvidence
        try:
            source, identity, state, cues = self._video_recovery_context()
            locked = self._video_locked_speaker_rows(cues, source)
            report = snapshot_report(cues, locked, identity)
            saved = getattr(self, '_speaker_report_snapshot', None)
            if saved and saved[0] == source and saved[1] == identity:
                from .speaker_report import build_report
                report = build_report(cues, locked, saved[2]); report['source'] = list(identity)
            audio_only = not review_intervals(report)
            root = Path(__file__).resolve().parents[2]
            models = installed_paths(root) if not audio_only else (None, None, None)
            sface = sface_path(root)
            if not audio_only and (not valid_model_paths(models) or not sface.is_file()):
                raise ValueError('Chạy INSTALL_VISUAL_SPEAKER.bat --sface trước.')
            if QMessageBox.question(self, 'Đối chứng tổng hợp thử nghiệm', ('Không có vùng hình ảnh đủ điều kiện. Chỉ đối chứng giọng bằng Sherpa?' if audio_only else 'Chạy YuNet, Light-ASD, Sherpa và SFace tuần tự từ model cài đặt mặc định? Chỉ dùng mã nguồn/trọng số tin cậy. Không tự sửa vai.'), QMessageBox.Yes|QMessageBox.No, QMessageBox.No)!=QMessageBox.Yes: return
            modes = ['Nhanh · 12 vùng / 8 ASD', 'Cân bằng · 30 vùng / 24 ASD', 'Chuyên sâu · 30 vùng / 48 ASD']
            choice, ok = QInputDialog.getItem(self, 'Ngân sách kiểm chứng', 'Chọn mức phân tích (thử nghiệm):', modes, 1, False)
            if not ok: return
            mode = ('quick','balanced','deep')[modes.index(choice)]
            reuse = QMessageBox.question(self, 'Bằng chứng trong phiên', 'Dùng lại dữ liệu quét YuNet/Light-ASD và kết quả so sánh SFace trong RAM nếu nguồn, model và vùng quét không đổi? Không lưu xuống đĩa. Chọn Không để xóa bộ nhớ và quét mới.', QMessageBox.Yes|QMessageBox.No, QMessageBox.No)==QMessageBox.Yes
            if not hasattr(self, '_unified_session_evidence'): self._unified_session_evidence = SessionEvidence()
            if not reuse: self._unified_session_evidence.clear()
            evidence = self._unified_session_evidence if reuse else None
            def current():
                return self._video_recovery_current(source,identity,state) and set(self._video_locked_speaker_rows(self._video_collect_cues(),source))==set(locked)
            def done(result):
                if not current(): self.video_ai_status.setText('Dữ liệu đã đổi; bỏ kết quả đối chứng.'); return
                dialog=QDialog(self); dialog.setWindowTitle('Đối chứng tổng hợp · thử nghiệm'); dialog.resize(800,560)
                layout=QVBoxLayout(dialog)
                note=QLabel(f"{result['selected_windows']} vùng ({'tái sử dụng' if result['visual_reused'] else 'quét mới'}) · {result['face']['valid_windows']} vùng có đặc trưng mặt · {len(result['pairs'])} cặp đối chứng. Không có cảnh báo không đồng nghĩa với phân vai đúng.")
                note.setText(note.text() + (' · Chỉ đối chứng giọng' if result.get('audio_only') else ' · SFace tái sử dụng' if result.get('face_reused') else ''))
                conflicts = {i for p in result['pairs'] if p['status']=='modality_conflict' for i in p['rows']}
                if conflicts: note.setText(note.text() + f' · {len(conflicts)} câu có mâu thuẫn, không dùng làm mẫu sửa vai.')
                note.setWordWrap(True); layout.addWidget(note)
                policy=result['policy']
                risk=QLabel(f"Vùng có dấu hiệu nghi vấn: {policy['flagged_selected']}/{policy['flagged_eligible']} đủ điều kiện · Có điểm ASD: {policy['flagged_scored']}/{policy['flagged_selected']} vùng nghi vấn · ASD {policy['asd_calls']}/{policy['asd']} lượt. Dấu hiệu không phải xác suất sai.")
                risk.setWordWrap(True); layout.addWidget(risk)
                listing=QListWidget(); layout.addWidget(listing)
                for rows, text in review_entries(result):
                    item=QListWidgetItem(' / '.join('#'+str(r) for r in rows)+' · '+text)
                    item.setData(Qt.UserRole,rows); listing.addItem(item)
                if listing.count(): listing.setCurrentRow(0)
                def jump(index):
                    item=listing.currentItem()
                    if item is None or not current(): return
                    rows=item.data(Qt.UserRole)
                    if index>=len(rows): return
                    row=rows[index]-1
                    self.video_cues.selectRow(row); self.video_cues.scrollToItem(self.video_cues.item(row,2)); self._video_seek_to(cues[row].start_ms); dialog.accept()
                first=QPushButton('Tới câu thứ nhất'); first.clicked.connect(lambda:jump(0))
                second=QPushButton('Tới câu thứ hai'); second.clicked.connect(lambda:jump(1)); layout.addWidget(_CompactCommandBar(first, second))
                def sync(*_):
                    item=listing.currentItem(); first.setEnabled(item is not None); second.setEnabled(item is not None and len(item.data(Qt.UserRole))>1)
                listing.currentItemChanged.connect(sync); sync()
                from .unified_av_resolution import proposals, resolve
                from .av_resolution_history import ResolutionHistory
                proposal_list=QListWidget(); layout.addWidget(QLabel('Đề xuất đổi từng câu · cần duyệt (không gộp toàn bộ vai)')); layout.addWidget(proposal_list)
                from .cue_audition import CueAudition
                from .unified_av_resolution import review_queue
                available = review_queue(report,result)
                audition_by_row = {p['row']:p['clips'] for p in available}
                self.video_player.pause()
                player = CueAudition(dialog,source)
                audio_note = QLabel('Chọn đề xuất để nghe câu gốc hoặc mẫu đối chứng.'); audio_note.setWordWrap(True); layout.addWidget(audio_note)
                player.errorOccurred.connect(lambda *_: audio_note.setText(player.errorString()))
                for p in available:
                    if getattr(self,'_video_saved_voice_bindings',{}).get(p['previous_label']): continue
                    r = report['rows'][p['row']-1]
                    item=QListWidgetItem(f"#{p['row']} · {srt_time(r['start_ms'])} · {p['previous_label']} → {p['identity']} · {p['independent_count']} mẫu độc lập · {r['text']}")
                    item.setData(Qt.UserRole,p['row']); item.setFlags(item.flags()|Qt.ItemIsUserCheckable); item.setCheckState(Qt.Unchecked); proposal_list.addItem(item)
                apply_btn=QPushButton('Áp dụng câu đã chọn'); undo_btn=QPushButton('Hoàn tác lần áp dụng'); undo_btn.setEnabled(False)
                select_all=QPushButton('Chọn toàn bộ'); clear_all=QPushButton('Bỏ chọn')
                select_supported=QPushButton('Chọn ≥2 mẫu'); supported_rows={p['row'] for p in available if p['independent_count']>=2}
                listen_original=QPushButton('Nghe câu gốc'); listen_anchor=QPushButton('Nghe mẫu đối chứng'); stop_audio=QPushButton('Dừng nghe')
                def intervals():
                    item=proposal_list.currentItem()
                    return audition_by_row.get(item.data(Qt.UserRole), ()) if item is not None and proposal_list.isEnabled() and current() else ()
                def sync_audio(*_):
                    player.finish()
                    clips=intervals(); listen_original.setEnabled(bool(clips)); listen_anchor.setEnabled(len(clips)>1)
                def listen(index):
                    clips=intervals()
                    if index>=len(clips): return
                    row,start,end=clips[index]; audio_note.setText(f'Nghe câu #{row} · {srt_time(start)} – {srt_time(end)}'); player.listen(start,end)
                listen_original.clicked.connect(lambda:listen(0)); listen_anchor.clicked.connect(lambda:listen(1)); stop_audio.clicked.connect(player.finish)
                layout.addWidget(_CompactCommandBar(listen_original,listen_anchor,stop_audio))
                proposal_list.currentItemChanged.connect(sync_audio)
                if proposal_list.count(): proposal_list.setCurrentRow(0)
                sync_audio()
                def sync_selection(*_):
                    count=sum(proposal_list.item(i).checkState()==Qt.Checked for i in range(proposal_list.count()))
                    active=proposal_list.isEnabled()
                    apply_btn.setText(f'Áp dụng ({count})')
                    apply_btn.setEnabled(active and count>0)
                    select_all.setEnabled(active and count<proposal_list.count())
                    clear_all.setEnabled(active and count>0)
                    select_supported.setEnabled(active and any(proposal_list.item(i).data(Qt.UserRole) in supported_rows for i in range(proposal_list.count())))
                def set_all(checked, supported_only=False):
                    old=proposal_list.blockSignals(True)
                    try:
                        for i in range(proposal_list.count()):
                            item=proposal_list.item(i)
                            item.setCheckState(Qt.Checked if checked and (not supported_only or item.data(Qt.UserRole) in supported_rows) else Qt.Unchecked)
                    finally: proposal_list.blockSignals(old)
                    sync_selection()
                select_all.clicked.connect(lambda: set_all(True)); clear_all.clicked.connect(lambda: set_all(False))
                select_supported.clicked.connect(lambda: set_all(True, True))
                proposal_list.itemChanged.connect(sync_selection)
                layout.addWidget(_CompactCommandBar(select_all, select_supported, clear_all, apply_btn, undo_btn)); sync_selection()
                def apply_selected():
                    player.finish()
                    try:
                        selected=[proposal_list.item(i).data(Qt.UserRole) for i in range(proposal_list.count()) if proposal_list.item(i).checkState()==Qt.Checked]
                        if not selected: return
                        if not current(): raise ValueError('Dữ liệu đã thay đổi.')
                        if QMessageBox.question(dialog,'Duyệt đề xuất',f'Đổi {len(selected)} câu đã chọn? Kiểm tra lại giọng và tạo lại TTS nếu cần.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes: return
                        if not current(): raise ValueError('Dữ liệu đã thay đổi.')
                        changes=resolve(report,result,selected,self._video_collect_cues(),self._video_locked_speaker_rows(self._video_collect_cues(),source),getattr(self,'_video_saved_voice_bindings',{}))
                        if not changes: return
                        player.finish()
                        self._video_apply_acoustic_changes(changes)
                        self._av_resolution_history = ResolutionHistory.capture(source, identity, self._subtitle_table_state(), self._video_locked_speaker_rows(self._video_collect_cues(), source), getattr(self, '_video_saved_voice_bindings', {}), report, changes)
                        apply_btn.setEnabled(False); proposal_list.setEnabled(False); sync_selection(); sync_audio(); first.setEnabled(False); second.setEnabled(False); listing.setEnabled(False); undo_btn.setEnabled(True)
                        note.setText(f'Đã áp dụng {len(changes)} câu. Có thể hoàn tác tại đây hoặc menu Phương thức khác.')
                    except Exception as exc: QMessageBox.warning(dialog,'Áp dụng vai',str(exc))
                def undo_selected():
                    if self._video_undo_av_resolution(): dialog.accept()
                apply_btn.clicked.connect(apply_selected); undo_btn.clicked.connect(undo_selected)
                dialog.exec()
            def submit_unified(names):
                if current(): self.enqueue(review_unified_project,source,identity,report,list(names.items()),*models,sface,evidence=evidence,mode=mode,pcm_checkpoint_dir=PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None,success=done)
            self._video_acoustic_workspace(source,identity,state,cues,locked,report,{},on_confirm=submit_unified)
        except Exception as exc: QMessageBox.warning(self,'Đối chứng tổng hợp',str(exc))

    def _video_visual_speaker_review(self):
        from .visual_speaker_workspace import snapshot_report, review_intervals, review_visual_project, profile_summary, valid_model_paths
        try:
            source, identity, state, cues = self._video_recovery_context()
            locked = self._video_locked_speaker_rows(cues, source)
            report = snapshot_report(cues, locked, identity)
            if not review_intervals(report): raise ValueError('Cần câu độc lập chưa khóa dài ít nhất 1,6 giây.')
            settings = self._ui_settings
            saved = [settings.value('av_review/'+k, '', type=str) for k in ('model','repo','weights')]
            if not valid_model_paths(saved):
                from .visual_model_setup import installed_paths
                saved = installed_paths(Path(__file__).resolve().parents[2])
            reuse = valid_model_paths(saved) and QMessageBox.question(self, 'Model hình ảnh', 'Dùng lại đường dẫn model đã chọn?\n'+'\n'.join(saved), QMessageBox.Yes|QMessageBox.No, QMessageBox.Yes)==QMessageBox.Yes
            if reuse:
                model, repo, weights = saved
            else:
                model, _ = QFileDialog.getOpenFileName(self, 'Chọn YuNet ONNX', '', 'ONNX (*.onnx)')
                if not model: return
                repo = QFileDialog.getExistingDirectory(self, 'Chọn thư mục mã nguồn Light-ASD chính thức')
                if not repo: return
                weights, _ = QFileDialog.getOpenFileName(self, 'Chọn trọng số Light-ASD tin cậy', repo, 'Checkpoint (*.model *.pt *.pth)')
                if not weights: return
            if not valid_model_paths([model,repo,weights]): raise ValueError('Đường dẫn model không hợp lệ.')
            if QMessageBox.question(self, 'Kiểm chứng hình ảnh thử nghiệm', 'Chỉ chạy mã nguồn và trọng số tin cậy. Kết quả không tự đổi vai. Tiếp tục?', QMessageBox.Yes|QMessageBox.No, QMessageBox.No)!=QMessageBox.Yes: return
            reuse_evidence = QMessageBox.question(self, 'Tái sử dụng bằng chứng', 'Lưu hoặc dùng lại báo cáo kiểm chứng cục bộ nếu nguồn và model không đổi? Chỉ dùng lại các vùng còn phù hợp. Không lưu ảnh. Chọn Không để quét mới.', QMessageBox.Yes|QMessageBox.No, QMessageBox.No)==QMessageBox.Yes
            def current():
                return self._video_recovery_current(source, identity, state) and set(self._video_locked_speaker_rows(self._video_collect_cues(),source)) == set(locked)
            if not current(): raise ValueError('Dữ liệu đã thay đổi.')
            def done(result):
                if not current(): return
                dialog=QDialog(self); dialog.setWindowTitle('Đối chứng hình ảnh · thử nghiệm'); dialog.resize(680,440)
                layout=QVBoxLayout(dialog)
                coverage=result['coverage']
                if result.get('cache_status') in ('hit','rebound'): layout.addWidget(QLabel('Bằng chứng đã lưu · đối chiếu nhãn hiện tại · không quét lại · không có ảnh lưu'))
                note=QLabel(f"Đã kiểm tra {coverage['reviewed_windows']}/{coverage['eligible_windows']} vùng đủ điều kiện, tổng {coverage['total_cues']} câu. Chỉ liên kết cục bộ; không thấy mặt vẫn giữ vai âm thanh."); note.setWordWrap(True); layout.addWidget(note)
                execution=result.get('execution',{})
                if execution:
                    reuse_note=QLabel(f"Dùng lại {execution['reused_windows']} vùng · quét mới {execution['new_windows']} vùng · {execution['new_asd_calls']} lượt ASD mới.")
                    reuse_note.setWordWrap(True); layout.addWidget(reuse_note)
                sampling=result.get('sampling',{})
                if sampling:
                    budget_note=QLabel(f"Chọn cân bằng {sampling['selected_windows']} vùng · {sampling['asd_calls']} lượt ASD tính cả bằng chứng cũ · {sampling['budget_deferred']} vùng hoãn ngân sách · {sampling['incomplete_skipped']} vùng thiếu mặt cạnh tranh.")
                    budget_note.setWordWrap(True); layout.addWidget(budget_note)
                profiles=profile_summary(report,result)
                selector=QComboBox(); selector.addItem('Tất cả nhãn vai', None)
                for p in profiles:
                    plan=sampling.get('labels',{}).get(p['label'],{})
                    detail=f" · ASD {plan.get('scored',0)}/{plan.get('selected',0)} vùng chọn" if plan else ''
                    selector.addItem(f"{p['label'] or '(Trống)'} · {p['reviewed']}/{p['total']} kiểm tra · {p['linked']} liên kết · {p['no_face']} không thấy mặt · {p['uncertain']} chưa rõ"+detail, p['label'])
                layout.addWidget(selector)
                preview=QLabel('Chọn nhãn vai để xem ảnh bằng chứng cục bộ'); preview.setWordWrap(True); layout.addWidget(preview)
                preview_note=QLabel(''); preview_note.setWordWrap(True); layout.addWidget(preview_note)
                listing=QListWidget(); layout.addWidget(listing)
                labels={'experimental_association':'Có liên kết đề xuất','no_visible_face_audio_retained':'Không thấy mặt · giữ vai âm thanh','ambiguous_audio_window':'Timecode mơ hồ','incomplete_visual_competitors':'Thiếu bằng chứng cạnh tranh','ambiguous_visual_evidence':'Hình ảnh mơ hồ','insufficient_evidence':'Chưa đủ bằng chứng'}
                def refresh(*_):
                    listing.clear(); label=selector.currentData()
                    sample=result.get('previews',{}).get(label)
                    preview.clear(); preview_note.clear()
                    pix=QPixmap()
                    if sample and pix.loadFromData(sample['jpeg']):
                        preview.setPixmap(pix); preview_note.setText(f"Ảnh bằng chứng tại câu {sample['row']} · chưa xác nhận danh tính")
                    else: preview.setText('Chưa có ảnh bằng chứng cho lựa chọn này')
                    for r in result['results']:
                        if label is not None and r.get('audio_label')!=label: continue
                        note=''
                        if 'support_blocks' in r:
                            note=f" · {r['support_blocks']}/4 đoạn ủng hộ"
                            if r['competing_blocks']: note+=' · có thể đổi người nói'
                        item=QListWidgetItem(f"{srt_time(r['start_ms'])} · {r.get('audio_label','')} · {labels.get(r['status'],r['status'])}"+note)
                        item.setData(Qt.UserRole,r['row']); listing.addItem(item)
                    if listing.count(): listing.setCurrentRow(0)
                selector.currentIndexChanged.connect(refresh); refresh()
                def jump():
                    item=listing.currentItem()
                    if item is None or not current(): return
                    row=item.data(Qt.UserRole)
                    if row is None: return
                    self.video_cues.selectRow(row-1); self.video_cues.scrollToItem(self.video_cues.item(row-1,2)); self._video_seek_to(cues[row-1].start_ms); dialog.accept()
                go=QPushButton('Tới câu thoại'); go.clicked.connect(jump)
                listing.itemDoubleClicked.connect(lambda *_: jump())
                if listing.count(): listing.setCurrentRow(0)
                acoustic=QPushButton('Đối chứng giọng từ mẫu xác nhận')
                def review_audio():
                    if not current(): return
                    label=selector.currentData()
                    targets=[r['row'] for r in report['rows'] if not r['locked'] and (label is None or r['label']==label)]
                    if not targets: return
                    dialog.accept()
                    self._video_acoustic_workspace(source,identity,state,cues,locked,report,{'suggestions':[], 'reviewed_source':[]},selected_rows=targets)
                acoustic.clicked.connect(review_audio); layout.addWidget(_CompactCommandBar(go, acoustic))
                for k,v in zip(('model','repo','weights'),(model,repo,weights)): settings.setValue('av_review/'+k,v)
                dialog.exec()
            self.enqueue(review_visual_project,source,identity,report,model,repo,weights,previews=True,cache_path=PROJECT_DIR/'av_review_latest.json' if reuse_evidence else None,success=done)
        except Exception as exc: QMessageBox.warning(self,'Kiểm chứng hình ảnh',str(exc))

    def _video_selected_acoustic_review(self):
        from .speaker_report import build_report
        try:
            source, identity, state, cues = self._video_recovery_context()
            locked = self._video_locked_speaker_rows(cues, source)
            selected = sorted({i.row()+1 for i in self.video_cues.selectionModel().selectedRows() if i.row() not in locked})
            if not selected: raise ValueError('Chọn các câu chưa khóa cần đối chứng.')
            self._video_acoustic_workspace(source, identity, state, cues, locked, build_report(cues,locked), {'suggestions':[], 'reviewed_source':[]}, selected)
        except Exception as exc: QMessageBox.warning(self,'Đối chứng vai',str(exc))

    def _video_auto_acoustic_review(self):
        from .speaker_report import build_report
        try:
            source, identity, state, cues = self._video_recovery_context()
            locked = self._video_locked_speaker_rows(cues, source)
            saved = getattr(self, '_speaker_report_snapshot', None)
            evidence = saved[2] if saved and saved[0] == source and saved[1] == identity else None
            self._video_acoustic_workspace(source, identity, state, cues, locked, build_report(cues,locked,evidence), {'suggestions':[], 'reviewed_source':[]}, auto=True)
        except Exception as exc: QMessageBox.warning(self,'Tự tìm vai nghi sai',str(exc))

    @committed_edit
    def _video_apply_acoustic_changes(self, changes):
        table=self.video_cues
        blocked=table.blockSignals(True)
        try:
            for row,name in changes: table.setItem(row,4,QTableWidgetItem(name))
        finally: table.blockSignals(blocked)
        # Report reconciliation retains only unchanged local diagnostics.
        self._video_refresh_speaker_voices()
        self._video_persist_casting()
        self._timeline_refresh()
        self._video_autosave_session()

    def _video_acoustic_workspace(self, source, identity, state, cues, locked, report, review, selected_rows=(), auto=False, on_confirm=None):
        from .speaker_acoustic_workspace import build_anchors, review_project_audio
        from .speaker_anchor_store import load_profile, save_profile, delete_profile, recover_profile_draft, draft_status
        profile_root = PROJECT_DIR / "speaker_anchor_profiles"
        def current():
            return self._video_recovery_current(source, identity, state) and set(self._video_locked_speaker_rows(self._video_collect_cues(),source)) == set(locked)
        if not current(): return
        dialog=QDialog(self); dialog.setWindowTitle('Mẫu giọng xác nhận'); dialog.resize(860,520)
        layout=QVBoxLayout(dialog)
        note=QLabel('Nghe từng câu rồi nhập tên/mã người nói. Cần 2–4 mẫu mỗi người và ít nhất 2 người; bao phủ mọi người nói cạnh tranh. Không dùng nhãn Nam/Nữ.'); note.setWordWrap(True); layout.addWidget(note)
        listing=QTreeWidget(); listing.setRootIsDecorated(False)
        listing.setHeaderLabels(["Câu / Timecode", "Gợi ý nghe", "Danh tính xác nhận", "Nội dung"])
        listing.header().setSectionResizeMode(3, QHeaderView.Stretch)
        for col in range(3): listing.header().setSectionResizeMode(col, QHeaderView.ResizeToContents)
        layout.addWidget(listing, 1)
        names, profile_warning = load_profile(profile_root, identity, report)
        if profile_warning:
            draft, missing = recover_profile_draft(profile_root, identity, report)
            if draft and QMessageBox.question(dialog, 'Khôi phục bản nháp mẫu giọng',
                f'Còn {len(draft)} mẫu khớp chính xác, {missing} mẫu thiếu hoặc mơ hồ. Dùng các mẫu khớp làm bản nháp? Cần nghe và xác nhận lại trước khi chạy.',
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
                names = draft
                profile_warning = f'Bản nháp: giữ {len(draft)} mẫu, bỏ {missing} mẫu. Cần xác nhận lại.'
        status = QLabel(profile_warning or f'Đã khôi phục {len(names)} mẫu xác nhận từ nguồn này.')
        status.setWordWrap(True); layout.addWidget(status)
        bank_status=QLabel(); bank_status.setWordWrap(True); layout.addWidget(bank_status)
        start=QPushButton('Đối chứng tổng hợp' if on_confirm else 'Đối chứng giọng')
        def refresh_bank():
            info=draft_status(report,names)
            start.setEnabled(info['ready'])
            counts=' · '.join(f'{name}: {n}/2–4' for name,n in info['counts'].items()) or 'Chưa có mẫu'
            bank_status.setText(counts + f" · {info['label_differences']} mẫu khác nhãn hiện tại. " + ('Đủ số mẫu; vẫn cần xác nhận.' if info['ready'] else 'Cần bổ sung hoặc bỏ mẫu.'))
        refresh_bank()
        remember = QCheckBox('Lưu mẫu đã xác nhận cho lần sau'); remember.setChecked(True); layout.addWidget(remember)
        from .speaker_profile_quality import suggested_samples
        suggested={i:label for label, ids in suggested_samples(report).items() for i in ids}
        for r in sorted(report['rows'],key=lambda r:(r['row'] not in suggested,r['row'])):
            if r['end_ms']-r['start_ms']<1000: continue
            item=QTreeWidgetItem([f"#{r['row']} · {srt_time(r['start_ms'])}", suggested.get(r['row'], ''), names.get(r['row'], ''), r['text']])
            item.setData(0, Qt.UserRole,r['row']); listing.addTopLevelItem(item)
        name_input = QComboBox(); name_input.setEditable(True); name_input.addItems(sorted(set(names.values())))
        name_input.lineEdit().setPlaceholderText('Tên/mã nhân vật riêng')
        name_row=QHBoxLayout(); name_row.addWidget(QLabel('Danh tính mẫu')); name_row.addWidget(name_input,1); layout.addLayout(name_row)
        def load_sample(item, *_):
            name_input.setEditText(names.get(item.data(0, Qt.UserRole), '') if item else '')
        listing.currentItemChanged.connect(load_sample)
        if listing.topLevelItemCount(): listing.setCurrentItem(listing.topLevelItem(0))
        def clear_profile():
            try:
                if not current(): raise ValueError('Dữ liệu đã thay đổi.')
                if QMessageBox.question(dialog,'Xóa hồ sơ','Xóa các mẫu đã lưu của nguồn này?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes: return
                delete_profile(profile_root, identity); names.clear()
                for i in range(listing.topLevelItemCount()): listing.topLevelItem(i).setText(2, '')
                name_input.setEditText('')
                status.setText('Đã xóa hồ sơ mẫu.'); refresh_bank()
            except Exception as exc: QMessageBox.warning(dialog,'Xóa hồ sơ',str(exc))
        clear_btn=QPushButton('Xóa hồ sơ mẫu đã lưu'); clear_btn.clicked.connect(clear_profile)
        def listen():
            item=listing.currentItem()
            if item and current():
                r=report['rows'][item.data(0, Qt.UserRole)-1]; self._video_listen_interval(source,r['start_ms'],r['end_ms'])
        def assign():
            item=listing.currentItem()
            if not item or not current(): return
            row=item.data(0, Qt.UserRole); name=name_input.currentText().strip()
            from .speaker_acoustic_workspace import valid_anchor_identity
            if name and not valid_anchor_identity(name):
                QMessageBox.warning(dialog, 'Mẫu giọng', 'Dùng tên/mã nhân vật riêng, không dùng nhóm Nam/Nữ.'); return
            if name:
                names[row]=name
                if name_input.findText(name)<0: name_input.addItem(name)
            else: names.pop(row,None)
            item.setText(2, names.get(row,'')); refresh_bank()
        def remove_sample():
            name_input.setEditText(''); assign()
        listen_btn=QPushButton('Nghe mẫu'); listen_btn.clicked.connect(listen)
        assign_btn=QPushButton('Xác nhận mẫu'); assign_btn.clicked.connect(assign)
        remove_btn=QPushButton('Bỏ mẫu'); remove_btn.clicked.connect(remove_sample)
        listing.itemDoubleClicked.connect(lambda *_: listen())
        layout.addWidget(_CompactCommandBar(listen_btn, assign_btn, remove_btn, start, clear_btn))
        def submit():
            try:
                if not current(): raise ValueError('Dữ liệu đã thay đổi.')
                anchors=build_anchors(report,names.items())
                targets=selected_rows
                if auto:
                    from .speaker_auto_review import candidates
                    targets=candidates(report,names,limit=128)
                    if not targets: raise ValueError('Không có câu đủ điều kiện đối chứng.')
                if QMessageBox.question(dialog,'Xác nhận','Đã nghe và xác nhận mẫu, bao phủ mọi danh tính cạnh tranh?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes: return
                if remember.isChecked():
                    try: save_profile(profile_root, identity, report, names.items())
                    except OSError as exc: QMessageBox.warning(dialog,'Lưu mẫu','Không lưu được hồ sơ; vẫn tiếp tục đối chứng: '+str(exc))
                dialog.accept()
                if on_confirm: on_confirm(dict(names))
                else: self.enqueue(review_project_audio,source,identity,report,review,anchors,selected_rows=targets,pcm_checkpoint_dir=PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None,success=done)
            except Exception as exc: QMessageBox.warning(dialog,'Đối chứng giọng',str(exc))
        def done(output):
            if not current(): self.video_ai_status.setText('Dữ liệu đã đổi; bỏ kết quả đối chứng.'); return
            result_dialog=QDialog(self); result_dialog.setWindowTitle('Đề xuất danh tính – cần duyệt thủ công'); result_dialog.resize(700,420)
            panel=QVBoxLayout(result_dialog); panel.addWidget(QLabel(f"{output['targets']} câu · {output['calls']} lượt embedding. Không tự đổi vai."))
            quality=[]
            for row,q in output.get('signal_quality',{}).items():
                if row in output.get("quiet_speech_rows", []): quality.append(f"Mẫu/câu #{row}: tín hiệu nhỏ, được VAD xác nhận đủ lời nói (thử nghiệm).")
                elif not q['usable']: quality.append(f'Mẫu/câu #{row}: tín hiệu không phù hợp ({q["reason"]})')
            for row,q in output.get('speech_quality',{}).items():
                if not q['usable']: quality.append(f'Mẫu/câu #{row}: VAD không đủ lời nói ({q["speech_ms"]:.0f} ms; {q["speech_fraction"]:.0%})')
                contrast = q.get("speech_background_contrast_db")
                if contrast is not None and contrast < 0: quality.append(f"Mẫu/câu #{row}: năng lượng vùng ngoài VAD cao hơn vùng lời nói ({contrast:.1f} dB; không phải SNR).")
            for name,q in output.get('profile_quality',{}).items():
                quality.append(f"{name}: {q['unique_samples']} mẫu riêng; thiếu {q['missing_rows']}; trùng {q['duplicate_rows']}; mâu thuẫn {q['conflicting_pairs']}")
            for a,b in output.get('cross_profile_conflicts',[]): quality.append(f'Hồ sơ xung đột hoặc không tương thích: {a} / {b}')
            if output.get('cross_profile_duplicate_pcm'): quality.append('PCM trùng giữa các hồ sơ.')
            for name,items in output.get('replacement_candidates',{}).items():
                quality.append(f"{name}: gợi ý nghe mẫu thay thế (chưa xác nhận danh tính): " + ', '.join(f"#{v['row']}" for v in items))

            if quality:
                quality_box=QPlainTextEdit(); quality_box.setReadOnly(True); quality_box.setPlainText('\n'.join(quality)); quality_box.setMaximumHeight(125); panel.addWidget(quality_box)
            def export_quality():
                if not current(): return
                path,_=QFileDialog.getSaveFileName(result_dialog,'Lưu báo cáo chất lượng hồ sơ','speaker-quality.json','JSON (*.json)')
                if not path:return
                try:
                    from .emotional_dubbing import atomic_json
                    from pathlib import Path
                    atomic_json(Path(path),{'schema':2,'source':list(identity),'anchors':build_anchors(report,names.items()),'rows':report['rows'],'review':output})
                except Exception as exc: QMessageBox.warning(result_dialog,'Lưu báo cáo',str(exc))
            export_btn=QPushButton('Lưu báo cáo chất lượng JSON'); export_btn.clicked.connect(export_quality)
            results=QListWidget(); panel.addWidget(results)
            for r in output['results']:
                item=QListWidgetItem(f"#{r['row']} · {r.get('previous_label') or 'Chưa rõ'} → {r.get('identity') or 'Chưa đủ bằng chứng'} · {r['status']}"); item.setData(Qt.UserRole,r['row']); results.addItem(item)
                if r['status']=='proposed_for_manual_approval' and r.get('identity')!=r.get('previous_label'):
                    item.setFlags(item.flags() | Qt.ItemIsUserCheckable); item.setCheckState(Qt.Unchecked)
            def go():
                item=results.currentItem()
                if item and current():
                    row=item.data(Qt.UserRole)-1; self.video_cues.selectRow(row); self.video_cues.scrollToItem(self.video_cues.item(row,2)); self._video_seek_to(cues[row].start_ms); result_dialog.accept()
            btn=QPushButton('Đi tới câu để nghe và gán vai'); btn.clicked.connect(go)
            def listen_result():
                item=results.currentItem()
                if item and current():
                    cue=cues[item.data(Qt.UserRole)-1]
                    self._video_listen_interval(source,cue.start_ms,cue.end_ms)
            listen_btn=QPushButton('Nghe câu đề xuất'); listen_btn.clicked.connect(listen_result)
            def apply_approved():
                from .speaker_correction import approved_changes
                try:
                    if not current(): raise ValueError('Dữ liệu đã thay đổi.')
                    selected=[results.item(i).data(Qt.UserRole) for i in range(results.count()) if results.item(i).checkState()==Qt.Checked]
                    changes=approved_changes(report,output,selected,self._video_collect_cues(),self._video_locked_speaker_rows(self._video_collect_cues(),source),getattr(self,'_video_saved_voice_bindings',{}))
                    if not changes: return
                    if QMessageBox.question(result_dialog,'Áp dụng vai',f'Áp dụng {len(changes)} vai đã chọn? Kiểm tra lại giọng TTS và tạo lại lồng tiếng nếu cần.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
                    if not current(): raise ValueError('Dữ liệu đã thay đổi.')
                    changes=approved_changes(report,output,selected,self._video_collect_cues(),self._video_locked_speaker_rows(self._video_collect_cues(),source),getattr(self,'_video_saved_voice_bindings',{}))
                    self._video_apply_acoustic_changes(changes); result_dialog.accept()
                    # Export observed post-edit rows, not merely selected proposals.
                    try:
                        from .speaker_report import build_report
                        from .emotional_dubbing import atomic_json
                        from .media_integrity import source_unchanged
                        if not source_unchanged(source, identity): raise ValueError('Nguồn đã thay đổi.')
                        actual_cues = self._video_collect_cues()
                        actual = build_report(actual_cues, self._video_locked_speaker_rows(actual_cues,source))
                        path,_=QFileDialog.getSaveFileName(self,'Lưu kết quả phân vai thực tế (tùy chọn)','speaker-applied.json','JSON (*.json)')
                        if path: atomic_json(Path(path), {'schema':1,'source':list(identity),'rows':actual['rows']})
                    except Exception as exc: QMessageBox.warning(self,'Lưu kết quả thực tế','Đã thực hiện chỉnh sửa; không lưu được báo cáo: '+str(exc))
                except Exception as exc: QMessageBox.warning(result_dialog,'Áp dụng vai',str(exc))
            apply_btn=QPushButton('Áp dụng các đề xuất đã chọn'); apply_btn.clicked.connect(apply_approved); panel.addWidget(_CompactCommandBar(btn, listen_btn, apply_btn, export_btn))
            result_dialog.exec()
        start.clicked.connect(submit); dialog.exec()

    def _video_speaker_report(self):
        from .speaker_report import build_report, snapshot
        from .media_integrity import source_signature
        from .speaker_identity import binary_reason_text
        try:
            cues = self._video_collect_cues()
            source = getattr(self, '_video_loaded_path', None)
            if not cues or not source:
                QMessageBox.information(self, 'Báo cáo phân vai', 'Hãy mở video và phụ đề trước.'); return
            report_signature = source_signature(source)
            if not self._video_result_source_matches(source, report_signature):
                raise ValueError('Nguồn video đã thay đổi. Hãy mở lại video.')
            saved = getattr(self, '_speaker_report_snapshot', None)
            evidence = saved[2] if saved and saved[0] == source and saved[1] is not None and self._video_result_source_matches(source, saved[1]) else None
            report = build_report(cues, self._video_locked_speaker_rows(cues, source), evidence)
        except Exception as exc:
            QMessageBox.warning(self, 'Báo cáo phân vai', str(exc)); return
        from .speaker_report import filter_report_rows, eligible_retry_rows, review_guidance
        dialog = QDialog(self); dialog.setWindowTitle('Rà soát phân vai')
        layout = QVBoxLayout(dialog); layout.setSpacing(6)
        counts = report['counts']
        summary = QLabel(f"{report['total']} câu · Nam {counts.get('male',0)} · Nữ {counts.get('female',0)} · Chưa rõ {counts.get('unknown',0)} · Vai khác {counts.get('other',0)}. Độ phủ nhãn, không phải độ chính xác.")
        summary.setWordWrap(True); layout.addWidget(summary)
        reason_text = lambda r: binary_reason_text(r) if r and r != 'not_measured' else 'Chưa có chẩn đoán hiện hành'
        reasons = QLabel(f"{report['reviewable']} câu chưa rõ, chưa khóa · {report['unknown_reasons'].get('not_measured',0)} câu chưa có chẩn đoán. "
                         + 'Chọn câu để nghe, sửa vai hoặc phân tích lại; không tự suy đoán giới tính.')
        reasons.setWordWrap(True); layout.addWidget(reasons)
        filters = QHBoxLayout()
        group = QComboBox()
        for title, value in [('Chưa rõ', 'unknown'), ('Tất cả', 'all'), ('Nam', 'male'), ('Nữ', 'female'), ('Vai khác', 'other'), ('Đã khóa', 'locked')]:
            group.addItem(title, value)
        reason = QComboBox(); reason.addItem('Mọi nguyên nhân', '')
        for key, count in report['unknown_reasons'].items():
            reason.addItem(f'{reason_text(key)} ({count})', key)
        search = QLineEdit(); search.setPlaceholderText('Tìm nội dung / số câu / vai')
        filters.addWidget(group); filters.addWidget(reason, 1); filters.addWidget(search, 1); layout.addLayout(filters)
        listing = QTreeWidget(); listing.setRootIsDecorated(False)
        listing.setHeaderLabels(["Chọn", "Câu / Timecode", "Vai", "Xác nhận", "Nội dung"])
        listing.header().setSectionResizeMode(4, QHeaderView.Stretch)
        for col in range(4): listing.header().setSectionResizeMode(col, QHeaderView.ResizeToContents)
        layout.addWidget(listing, 1)
        detail = QLabel(); detail.setTextFormat(Qt.PlainText); detail.setWordWrap(True); layout.addWidget(detail)
        selection = QLabel(); layout.addWidget(selection)
        data = load_casting(source, PROJECT_DIR) or {}
        bindings = dict(getattr(self, '_video_saved_voice_bindings', {}))
        checked = set()
        confirmed = {i for i in range(len(cues)) if (item := self.video_cues.item(i, 4)) and item.toolTip() == 'Nhãn do người dùng xác nhận'}
        player = None
        locked = {r['row']-1 for r in report['rows'] if r['locked']}
        eligible = set(range(len(cues))) - locked
        def current():
            try:
                now = self._video_collect_cues()
                valid = (getattr(self, '_video_loaded_path', None) == source
                         and self._video_result_source_matches(source, report_signature)
                         and snapshot(now, [], [])[:2] == snapshot(cues, [], [])[:2]
                         and set(self._video_locked_speaker_rows(now, source)) == locked)
            except Exception:
                valid = False
            if not valid:
                QMessageBox.warning(dialog, 'Báo cáo phân vai', 'Phụ đề, khóa hoặc nguồn đã thay đổi. Mở lại báo cáo.')
            return valid
        def focused_row():
            item = listing.currentItem()
            return item.data(0, Qt.UserRole) if item is not None else None
        def refresh_controls(*_):
            visible = {listing.topLevelItem(i).data(0, Qt.UserRole) for i in range(listing.topLevelItemCount())}
            selection.setText(f'Hiện {len(visible)}/{report["total"]} · Đã chọn {len(checked)} · Đang ẩn {len(checked-visible)}')
            row = focused_row()
            for button in (go, listen): button.setEnabled(row is not None)
            manual.setEnabled(row is not None and row not in locked)
            batch.setEnabled(bool(checked))
            retry.setEnabled(bool(eligible_retry_rows(cues, checked, locked)) and self.video_speaker_mode.currentData() == 'gender')
            if row is None: detail.clear(); return
            entry = report['rows'][row]
            detail.setText(f"#{entry['row']} · {entry['label'] or 'Chưa gán'} · {reason_text(entry['reason'])}"
                           + (' · Đã khóa' if entry['locked'] else '')
                           + '\n' + review_guidance(entry, self.video_speaker_mode.currentData() == 'gender'))
        def stop_audio(*_):
            if player is not None: player.finish()
        def populate(*_):
            stop_audio()
            listing.blockSignals(True)
            try:
                listing.clear()
                for r in filter_report_rows(report, group.currentData(), reason.currentData(), search.text()):
                    row = r['row']-1
                    item = QTreeWidgetItem(["", f"#{r['row']} · {srt_time(r['start_ms'])}", r['label'] or "Chưa gán", "Đã khóa" if r['locked'] else ("Đã xác nhận" if row in confirmed else "Chưa khóa"), r['text']])
                    item.setData(0, Qt.UserRole, row)
                    if row in eligible:
                        item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                        item.setCheckState(0, Qt.Checked if row in checked else Qt.Unchecked)
                    listing.addTopLevelItem(item)
                if listing.topLevelItemCount(): listing.setCurrentItem(listing.topLevelItem(0))
            finally:
                listing.blockSignals(False)
            refresh_controls()
        def changed(item, column):
            if column != 0: return
            row = item.data(0, Qt.UserRole)
            if row in eligible:
                if item.checkState(0) == Qt.Checked: checked.add(row)
                else: checked.discard(row)
            refresh_controls()
        def select_all():
            checked.update(eligible_retry_rows(cues, eligible, locked)); populate()
        def select_visible():
            checked.update(eligible.intersection(listing.topLevelItem(i).data(0, Qt.UserRole) for i in range(listing.topLevelItemCount()))); populate()
        def clear_selection():
            checked.clear(); populate()
        def navigate():
            row = focused_row()
            if row is None or not current(): return False
            self.video_cues.selectRow(row)
            self.video_cues.scrollToItem(self.video_cues.item(row,2))
            self._video_seek_to(cues[row].start_ms)
            dialog.accept(); return True
        def audition():
            nonlocal player
            row = focused_row()
            if row is not None and current():
                if player is not None and player.interval is not None:
                    player.finish(); return
                if player is None:
                    from .cue_audition import CueAudition
                    self.video_player.pause(); player = CueAudition(dialog, source)
                    player.errorOccurred.connect(lambda *_: detail.setText(player.errorString()))
                cue = cues[row]; player.listen(cue.start_ms, cue.end_ms)
        def apply_roles(rows):
            nonlocal cues, data, bindings, report, locked, eligible
            if not current() or not rows: return
            stop_audio()
            role = role_choice.currentText().strip()
            if not role: QMessageBox.information(dialog, 'Lưu vai', 'Hãy chọn vai trước.'); return
            if QMessageBox.question(dialog, 'Lưu vai', f'Gán {role} cho {len(rows)} câu (bao gồm câu ẩn nếu đã chọn)?', QMessageBox.Yes|QMessageBox.No, QMessageBox.No) != QMessageBox.Yes: return
            try:
                cues, data, bindings = self._video_commit_review_roles(source, report_signature, cues, data, bindings, rows, role, protect.isChecked())
            except Exception as exc:
                QMessageBox.warning(dialog, 'Lưu vai', str(exc)); return
            locked = set(self._video_locked_speaker_rows(cues, source))
            report = build_report(cues, locked, evidence)
            eligible = set(range(len(cues))) - locked
            confirmed.update(rows)
            checked.difference_update(rows); checked.intersection_update(eligible)
            counts = report['counts']
            summary.setText(f"{report['total']} câu · Nam {counts.get('male',0)} · Nữ {counts.get('female',0)} · Chưa rõ {counts.get('unknown',0)} · Vai khác {counts.get('other',0)}. Độ phủ nhãn, không phải độ chính xác.")
            reasons.setText(f"{report['reviewable']} câu chưa rõ, chưa khóa · {report['unknown_reasons'].get('not_measured',0)} câu chưa có chẩn đoán.")
            reason.blockSignals(True)
            selected_reason = reason.currentData(); reason.clear(); reason.addItem('Mọi nguyên nhân', '')
            for key, count in report['unknown_reasons'].items(): reason.addItem(f'{reason_text(key)} ({count})', key)
            reason.setCurrentIndex(max(0, reason.findData(selected_reason))); reason.blockSignals(False)
            populate()
        def review():
            row = focused_row()
            if row is not None: apply_roles([row])
        def retry_checked():
            if not current(): return
            rows = eligible_retry_rows(cues, checked, locked)
            if not rows or self.video_speaker_mode.currentData() != 'gender': return
            if self._queue_active or self.queue:
                QMessageBox.information(dialog, 'Phân vai', 'Đang có tác vụ chạy.'); return
            if QMessageBox.question(dialog, 'Kiểm tra lại', f'Phân tích lại {len(rows)} câu chưa rõ đã chọn (kể cả câu ẩn)? Bỏ qua câu đã có vai hoặc khóa.', QMessageBox.Yes|QMessageBox.No, QMessageBox.No) != QMessageBox.Yes: return
            if not current(): return
            dialog.accept(); self._video_diarize_impl(report_rows=rows)
        def save():
            if not current(): return
            path,_ = QFileDialog.getSaveFileName(dialog, 'Lưu báo cáo phân vai', 'speaker_report.json', 'JSON (*.json)')
            if path:
                try:
                    from .emotional_dubbing import atomic_json
                    atomic_json(Path(path), report)
                except Exception as exc: QMessageBox.warning(dialog, 'Lưu báo cáo', str(exc))
        def compact(title, action, bar):
            button = QPushButton(title); button.setStyleSheet('QPushButton { padding: 4px 9px; min-height: 0px; min-width: 0px; }')
            button.clicked.connect(action); bar.addWidget(button); return button
        choices = QHBoxLayout()
        compact('Chọn toàn bộ chưa rõ', select_all, choices); compact('Chọn dòng đang hiện', select_visible, choices); compact('Bỏ chọn', clear_selection, choices)
        layout.addLayout(choices)
        actions = QHBoxLayout()
        go = compact('Đi tới câu', navigate, actions); listen = compact('Nghe / dừng', audition, actions)
        retry = compact('Kiểm tra lại đã chọn', retry_checked, actions)
        retry.setToolTip('Chỉ chế độ Nam/Nữ; chỉ cập nhật câu chưa rõ đã chọn và chưa khóa.')
        layout.addLayout(actions)
        assignment = QHBoxLayout(); role_choice = QComboBox()
        role_choice.addItems(sorted({e['label'] for e in report['rows'] if e['group'] != 'unknown' and e['label']} | {'Nam (ước lượng)', 'Nữ (ước lượng)'}))
        role_choice.setCurrentIndex(-1); role_choice.setPlaceholderText('Chọn vai')
        protect = QCheckBox('Khóa sau lưu'); protect.setChecked(True)
        assignment.addWidget(QLabel('Gán vai')); assignment.addWidget(role_choice, 1); assignment.addWidget(protect)
        manual = compact('Lưu câu hiện tại', review, assignment)
        batch = compact('Lưu vai đã chọn', lambda: apply_roles(sorted(checked)), assignment)
        layout.addLayout(assignment)
        footer = QHBoxLayout(); footer.addStretch(1); compact('Lưu JSON', save, footer); compact('Đóng', dialog.reject, footer); layout.addLayout(footer)
        group.currentIndexChanged.connect(populate); reason.currentIndexChanged.connect(populate); search.textChanged.connect(populate)
        listing.itemChanged.connect(changed); listing.currentItemChanged.connect(refresh_controls); listing.currentItemChanged.connect(stop_audio)
        listing.itemDoubleClicked.connect(lambda *_: audition())
        populate(); dialog.resize(980, 560)
        try: dialog.exec()
        finally:
            stop_audio(); dialog.deleteLater()

    def _video_diarize_failed(self, error, source, backend):
        if source != getattr(self, '_video_loaded_path', None): return
        self.video_ai_status.setText(f'{backend}: {error}')
        self._suppress_task_error_dialog = False
        # Do not offer a heavy fallback from a generic error callback.
        # Engine failures must not start another heavy task automatically.
        logging.error('Phân vai %s thất bại: %s', backend, error)

    def _video_diarize_done(self, turns, source, mode='speaker', expected_keys=None, expected_labels=None, signature=None, rows=None, variant=None):
        if source != getattr(self, '_video_loaded_path', None) or (
                signature is not None and not self._video_result_source_matches(source, signature)):
            self.video_ai_status.setText('Đã bỏ kết quả phân vai của video cũ.')
            return
        from .speaker_director_pro import cue_keys
        current = self._video_collect_cues()
        if expected_keys is not None and (cue_keys(current) != expected_keys or [c.speaker for c in current] != expected_labels):
            self.video_ai_status.setText('Phụ đề hoặc nhãn đã thay đổi; bỏ kết quả phân vai cũ.')
            return
        if mode not in ('speaker', 'gender', 'combined'):
            self.video_ai_status.setText('Chế độ phân vai không hợp lệ.')
            return
        if mode in ('combined', 'gender'):
            from .voice_classifier import analyze_cues
            from .speaker_director_pro import cue_keys
            from .speaker_quality import assess_cues
            from .runtime_diagnostics import require_executable
            cues = self._video_collect_cues()
            keys = cue_keys(cues)
            old_labels = [c.speaker for c in cues]
            assessments = assess_cues(cues, turns, conservative=True)
            if mode == 'gender' and rows is not None:
                # Binary classification does not need whole-video voice votes.
                # Keep Sherpa context, but infer only the requested cue regions.
                selected_regions = [(cues[i].start_ms,cues[i].end_ms) for i in rows]
                selected_assessments = [assessments[i] for i in rows]
                self.enqueue(analyze_cues, source, selected_regions, require_executable('ffmpeg'), variant=variant, pcm_checkpoint_dir=PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None, identity_assessments=selected_assessments, speaker_turns=turns,
                    success=lambda results: self._video_binary_retry_done(results, selected_regions, selected_assessments, source, keys, old_labels, signature, rows),
                    on_error=lambda error: self._video_gender_mode_failed(error, source))
                return
            self.enqueue(analyze_cues, source, [(c.start_ms,c.end_ms) for c in cues], require_executable('ffmpeg'), variant=variant, pcm_checkpoint_dir=PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None, collect_pcm_identity=True, identity_assessments=assessments if mode == "gender" else None, speaker_turns=turns if mode == "gender" else None,
                success=lambda results: self._video_combined_done(results, assessments, source, keys, old_labels, signature, mode=mode, rows=rows),
                on_error=lambda error: self._video_gender_mode_failed(error, source))
            return
        if mode == 'speaker' and not self.video_voice_classify.isChecked():
            self._video_apply_speaker_mode(turns, source, mode, [], expected_keys, expected_labels, signature)
            return
        # Neural profiling runs in the existing background task queue.
        # Never analyze audio on the Qt GUI thread.
        from .voice_classifier import model_path, valid_model
        if not valid_model(model_path(variant), variant):
            self._video_apply_speaker_mode(turns, source, mode, [], expected_keys, expected_labels, signature)
            self.video_ai_status.setText(self.video_ai_status.text() + " Thiếu model Nam/Nữ; chạy INSTALL_VOICE_CLASSIFIER.bat. Không suy đoán bằng cao độ.")
            return
        self.video_ai_status.setText('Đang phân tích nhiều mẫu giọng bằng ONNX (CPU)…')
        self.enqueue(self._video_gender_mode_worker, source, turns, variant=variant,
                     success=lambda profiles: self._video_apply_speaker_mode(turns, source, mode, profiles, expected_keys, expected_labels, signature),
                     on_error=lambda error: self._video_gender_mode_failed(error, source))

    def _video_binary_retry_done(self, results, regions, assessments, source, keys, labels, signature, rows):
        from .speaker_identity import binary_context_decisions, binary_reason_text
        from .speaker_quality import assessment_text
        if len(results) != len(regions) or len(results) != len(rows):
            self.video_ai_status.setText('Kết quả kiểm tra không đủ dòng; giữ nguyên phụ đề.')
            return
        timing = getattr(results, 'timing', [])
        decisions, _ = binary_context_decisions(regions, assessments, results, timing, identity_verdicts=getattr(results, "identity_verdicts", None), turn_votes=getattr(results, "turn_votes", None))
        final = [d[0] for d in decisions]
        evidence = [assessment_text(a) + f' | ONNX: {raw[0]} ({raw[1]:.2f}) | ' + binary_reason_text(decisions[i][1]) for i, (region, a, raw) in enumerate(zip(regions, assessments, results))]
        self._video_direct_gender_done(final, source, keys, labels, rows=rows, timing=timing, signature=signature, speaker_evidence=evidence, decision_reasons=[d[1] for d in decisions], stage_performance=getattr(results, 'performance', None))

    def _video_combined_done(self, results, assessments, source, keys, labels, signature=None, mode="combined", rows=None):
        from .speaker_quality import combined_label, assessment_text
        if len(results) != len(assessments):
            self.video_ai_status.setText('Kết quả phân loại thiếu hoặc thừa dòng; giữ nguyên phụ đề.')
            return
        from .speaker_identity import reconcile_groups, binary_context_decisions, mixed_voice_clusters, binary_reason_text
        cues = self._video_collect_cues()
        from .speaker_director_pro import cue_keys
        if cue_keys(cues) != keys or len(cues) != len(results):
            self.video_ai_status.setText('Phụ đề đã thay đổi; bỏ kết quả cũ.')
            return
        timing = getattr(results, 'timing', [])
        regions = [(c.start_ms,c.end_ms) for c in cues]
        if mode == 'gender':
            decisions, profiles = binary_context_decisions(regions, assessments, results, timing, identity_verdicts=getattr(results, "identity_verdicts", None), turn_votes=getattr(results, "turn_votes", None))
            groups = [d[0] for d in decisions]
        else:
            groups, profiles = reconcile_groups(regions, assessments, results, timing)
        final = groups if mode == 'gender' else [combined_label(a, label, score) for a, (label, score) in zip(assessments, groups)]
        mixed = mixed_voice_clusters([(c.start_ms,c.end_ms) for c in cues], assessments, results, timing)
        speaker_evidence = [assessment_text(a) + f' | Cụm nguồn: {a.speaker} | ONNX gốc: {raw[0]} ({raw[1]:.2f})' +
                            (' | Có hồ sơ nhiều mẫu' if a.speaker in profiles else '') +
                            (' | Cụm có bằng chứng Nam/Nữ trái ngược; cần kiểm tra từng câu' if a.speaker in mixed else '')
                            for a, raw in zip(assessments, results)]
        if mode == 'gender':
            speaker_evidence = [text + ' | ' + binary_reason_text(decisions[i][1]) for i, (text,c,a,raw) in enumerate(zip(speaker_evidence,cues,assessments,results))]
        reasons = [d[1] for d in decisions] if mode == "gender" else None
        if rows is not None:
            if reasons is not None: reasons = [reasons[i] for i in rows]
            speaker_evidence = [speaker_evidence[i] for i in rows]
            final = [final[i] for i in rows]
            timing = [timing[i] if i < len(timing) else None for i in rows]
        self._video_direct_gender_done(final, source, keys, labels, rows=rows, timing=timing, signature=signature, speaker_evidence=speaker_evidence, decision_reasons=reasons, stage_performance=getattr(results, 'performance', None))

    def _video_gender_mode_worker(self, source, turns, *, cancel=None, progress=None, variant=None):
        from .runtime_diagnostics import require_executable
        return analyze_speakers(source, turns, require_executable('ffmpeg'), cancel=cancel, progress=progress, variant=variant)

    def _video_gender_mode_failed(self, error, source):
        if source == getattr(self, '_video_loaded_path', None):
            self.video_ai_status.setText(f'Không phân loại được Nam/Nữ: {error}. Phụ đề cũ được giữ nguyên.')
        logging.error('Phân loại đặc điểm giọng thất bại: %s', error)

    def _video_apply_speaker_mode(self, turns, source, mode, profiles, expected_keys=None, expected_labels=None, signature=None):
        if source != getattr(self, '_video_loaded_path', None) or (
                signature is not None and not self._video_result_source_matches(source, signature)):
            self.video_ai_status.setText('Đã bỏ kết quả của video cũ.')
            return
        try:
            from .speaker_modes import conservative_labels
            cues = self._video_collect_cues()
            from .speaker_director_pro import cue_keys
            if expected_keys is not None and (cue_keys(cues) != expected_keys or [c.speaker for c in cues] != expected_labels):
                self.video_ai_status.setText('Phụ đề hoặc nhãn đã thay đổi; bỏ kết quả phân vai cũ.')
                return
            labels, assessments = conservative_labels(cues, turns, profiles, mode)
            if len(labels) != self.video_cues.rowCount():
                raise RuntimeError('Số dòng phụ đề đã thay đổi khi phân vai; không cập nhật nhầm dữ liệu.')
            locked = self._video_locked_speaker_rows(cues, source)
            self.video_cues.blockSignals(True)
            try:
                for row, label in enumerate(labels):
                    if row in locked:
                        continue
                    item = QTableWidgetItem(label)
                    from .speaker_quality import assessment_text
                    item.setToolTip(assessment_text(assessments[row]))
                    if self.video_cast_review.isChecked() and (assessments[row].ambiguous or assessments[row].overlap):
                        item.setForeground(QColor('#e6b35a'))
                    self.video_cues.setItem(row, 4, item)
            finally: self.video_cues.blockSignals(False)
            self._video_cast_profiles = list(profiles)
            self._video_refresh_speaker_voices()
            group_count = len({t.speaker for t in turns})
            needs_group_review = group_count > 12
            if self.video_auto_cast.isChecked() and not needs_group_review: self._video_auto_bind_pro()
            # Persist fresh labels; do not restore stale manual labels from a prior run.
            self._video_persist_casting()
            uncertain = sum(1 for label in labels if 'Chưa xác định' in label or label == 'Chưa rõ')
            ambiguous_count = sum(1 for assessment in assessments if assessment.ambiguous)
            conflict_count = sum(1 for assessment in assessments if assessment.overlap)
            from .speaker_quality import assessment_text
            self._record_quality('Speaker diarization', source, [(i+1,'warning',assessment_text(a)) for i,a in enumerate(assessments) if i not in locked and (a.ambiguous or a.overlap)], {'cue_count':len(cues),'groups':group_count,'locked':len(locked),'ambiguous':ambiguous_count,'overlap':conflict_count}, 'Temporal support; not DER')
            self._timeline_refresh()
            self.video_ai_status.setText(
                f'Đã phân vai {len(labels)} câu · {len(set(t.speaker for t in turns))} giọng · '
                f'{uncertain} nhãn chưa rõ · {ambiguous_count} câu thiếu bằng chứng · '
                f'{conflict_count} câu có vùng thời gian xung đột. Kiểm tra thủ công khi cần.'
                + (' Cảnh báo: hơn 12 nhóm giọng, chưa tự gán giọng TTS. Kiểm tra hoặc nhập số người nói thực tế và chạy lại.' if needs_group_review else ''))
        except Exception as exc:
            logging.exception('Không cập nhật được phân vai')
            QMessageBox.warning(self, 'Phân vai', str(exc))

    def _video_analyze_casting_worker(self, source, turns, *, cancel=None, progress=None):
        from .runtime_diagnostics import require_executable
        return analyze_speakers(source, turns, require_executable('ffmpeg'), cancel=cancel, progress=progress)

    def _video_casting_done(self, profiles, source):
        if source != getattr(self, '_video_loaded_path', None):
            return
        if self.video_auto_cast.isChecked():
            suggest_voices(profiles, list_voices(), getattr(self, "_video_saved_voice_bindings", {}))
        self._video_cast_profiles = profiles
        bindings = dict(getattr(self, '_video_saved_voice_bindings', {}))
        if self.video_auto_cast.isChecked():
            for profile in profiles:
                if profile.voice_suggestion and not bindings.get(profile.speaker):
                    bindings[profile.speaker] = profile.voice_suggestion
        self._video_saved_voice_bindings = bindings
        self._video_refresh_speaker_voices()
        self._video_persist_casting()
        pending = sum(p.needs_review for p in profiles)
        self.video_ai_status.setText(f'Đã phân tích {len(profiles)} giọng; {pending} vai cần kiểm tra. Sửa tên ở bảng phụ đề và giọng ở Phân vai & Quản lý nhân vật.')

    def _video_persist_casting(self):
        source = self.video_source.text().strip()
        if not Path(source).is_file():
            return
        profiles = getattr(self, '_video_cast_profiles', [])
        bindings = getattr(self, '_video_saved_voice_bindings', {})
        labels = {str(row): self.video_cues.item(row, 4).text()
                  for row in range(self.video_cues.rowCount()) if self.video_cues.item(row, 4)}
        from .speaker_director_pro import cue_keys
        save_casting(source, PROJECT_DIR, profiles, bindings, labels, cue_keys=cue_keys(self._video_collect_cues()))

    def _video_restore_casting(self, source):
        try:
            data = load_casting(source, PROJECT_DIR)
            if not data:
                return
            from .speaker_director_pro import cue_keys
            if data.get('cue_keys') != cue_keys(self._video_collect_cues()):
                self.video_ai_status.setText('Không khôi phục: nội dung hoặc timecode phụ đề đã thay đổi.')
                return
            self._video_cast_profiles = []
            profiles = [VoiceProfile(**p) for p in data.get('profiles', [])]
            self._video_saved_voice_bindings = dict(data.get('bindings', {}))
            self.video_cues.blockSignals(True)
            for row_text, label in data.get('manual_labels', {}).items():
                row = int(row_text)
                if 0 <= row < self.video_cues.rowCount() and label:
                    self.video_cues.setItem(row, 4, QTableWidgetItem(label))
            self.video_cues.blockSignals(False)
            self._video_refresh_speaker_voices()
            self._video_cast_profiles = profiles
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.video_cues.blockSignals(False)
            self.video_ai_status.setText(f'Không khôi phục được phân vai: {exc}')

    def _save_gemini_key(self):
        """Save API key to Windows Credential Manager, never QSettings/projects."""
        value = self.video_gemini_key.text().strip()
        if not value:
            QMessageBox.warning(self, 'API key', 'Nhập API key trước khi lưu.'); return
        try:
            import keyring
            keyring.set_password('VNVoiceStudio', 'gemini_api_key', value)
            self.video_gemini_key.clear()
            self._gemini_key_status.setText('Đã lưu an toàn trong Windows Credential Manager')
        except Exception as exc:
            QMessageBox.warning(self, 'Không thể lưu API key', f'Credential Manager không khả dụng: {exc}')

    def _load_gemini_key(self):
        try:
            import keyring
            return keyring.get_password('VNVoiceStudio', 'gemini_api_key') or ''
        except Exception:
            return ''

    def _effective_gemini_key(self):
        return self.video_gemini_key.text().strip() or self._load_gemini_key()

    def _delete_gemini_key(self):
        try:
            import keyring
            if keyring.get_password('VNVoiceStudio','gemini_api_key'):
                keyring.delete_password('VNVoiceStudio','gemini_api_key')
            self.video_gemini_key.clear()
            self._gemini_key_status.setText('Chưa lưu API key')
        except Exception as exc:
            QMessageBox.warning(self,'API key',f'Không thể xóa: {exc}')

    @staticmethod
    def _translation_language_code(combo):
        text = combo.currentText().strip()
        index = combo.findText(text)
        return str(combo.itemData(index) if index >= 0 and combo.itemData(index) else text).lower()

    def _video_translation_mode_changed(self):
        self.video_translation_source.setEnabled(True)
        self.video_target_lang.setEnabled(True)
        self.translation_actions.reflow()
        mode = self.video_translate_mode.currentData()
        local = mode in ('local', 'hymt')
        contextual = mode != 'hymt'
        self.video_translation_preset.setEnabled(contextual)
        self.video_translation_prompt.setEnabled(contextual)
        self._gemini_prompt_toggle.setEnabled(contextual)
        self.video_gemini_model.setEnabled(not local)
        self.video_translation_strategy.setEnabled(not local)
        self.gemini_pair.set_field_visible(0, not local)
        self.gemini_pair.set_field_visible(1, contextual)
        self.gemini_pair.setVisible(contextual)
        self._gemini_strategy_label.setVisible(not local)
        self.video_translation_strategy.setVisible(not local)
        self._gemini_api_toggle.setChecked(False)
        self._gemini_api_toggle.setEnabled(not local)
        self._gemini_api_toggle.setVisible(not local)
        self._gemini_api_panel.setVisible(False)
        if not contextual:
            self._gemini_prompt_toggle.setChecked(False)
        self._gemini_prompt_toggle.setVisible(contextual)
        self.video_translation_prompt.setVisible(contextual and self._gemini_prompt_toggle.isChecked())
        self.gemini_tools.setVisible(contextual)
        self.gemini_tools.reflow()
        self._gemini_web_actions.setVisible(not local)
        if mode == 'hymt':
            self.video_translate_diagnostic.setText('HY-MT offline · từng câu, chọn rõ ngôn ngữ nguồn. Dùng Gemini để mở công cụ Web.')
            return
        self.video_translate_diagnostic.setText('Qwen offline · tối đa 12 câu/lô; cần runtime AI cục bộ. Dùng Gemini để mở công cụ Web.' if local else 'Gemini · cần API key và Internet.')

    def _video_check_translate(self):
        if self.video_translate_mode.currentData() == 'hymt':
            from .hymt_translation import status
            self.enqueue(status, success=lambda result: self.video_translate_diagnostic.setText(result))
            return
        if self.video_translate_mode.currentData() == 'local':
            from .local_translation import local_status
            self.enqueue(local_status, success=lambda result: self.video_translate_diagnostic.setText(result))
            return
        key = self._effective_gemini_key()
        if not key:
            self.video_translate_diagnostic.setText('Nhập Gemini API key để kiểm tra kết nối.')
            return
        self.video_translate_diagnostic.setText('Đang kiểm tra Gemini…')
        self.enqueue(check_gemini_connection, key, self.video_gemini_model.currentText().strip(),
                     success=lambda result: self.video_translate_diagnostic.setText(result),
                     on_error=lambda error: self.video_translate_diagnostic.setText("Kiểm tra Gemini thất bại · có thể thử lại"))

    @committed_edit
    def _video_repair_small_overlaps(self, include_bounds=False):
        from .subtitle_repair import plan_repairs, preview_repairs
        from .production_audit import audit
        from .cue_alignment import update_source_link
        from .media_integrity import source_signature, source_unchanged
        title = 'Sửa lỗi cấu trúc' if include_bounds else 'Sửa chồng lấn'
        try:
            if self.pro_timeline.canvas.locked or self._queue_active or self.queue:
                raise ValueError('Mở khóa Timeline và chờ hàng đợi hoàn tất.')
            cues = self._video_collect_cues()
            source = self.video_source.text().strip()
            if not Path(source).is_file(): raise ValueError('Cần video nguồn.')
            identity = source_signature(source)
            state = self._subtitle_table_state()
            duration = self._video_project_duration()
            locked = self._video_locked_speaker_rows(cues,source)
            link = getattr(self,'_alignment_translation_link',None)
            repairs = plan_repairs(cues,locked,duration_ms=duration,include_bounds=include_bounds)
            if not repairs:
                QMessageBox.information(self,title,'Không có lỗi đủ điều kiện sửa cấu trúc an toàn.'); return
            expected = preview_repairs(cues,repairs)
            before, after = audit(cues,duration or None), audit(expected,duration or None)
            details = '\n'.join(f'Dòng {r.timing.row+1}: giảm {cues[r.timing.row].end_ms-r.timing.end_ms} ms · {", ".join(r.reasons)}' for r in repairs[:15])
            message = (f'{len(repairs)} câu có thể sửa · không căn theo âm thanh.\n'
                       f'Chồng lấn: {before["overlap_excess_ms"]} → {after["overlap_excess_ms"]} ms.\n'
                       f'Cảnh báo/thông tin: {len(before["issues"])} → {len(after["issues"])}.\n{details}\nÁp dụng toàn bộ? Có thể hoàn tác trong giới hạn lịch sử.')
            if QMessageBox.question(self,title,message) != QMessageBox.Yes: return
            if (self.pro_timeline.canvas.locked or self._queue_active or self.queue
                    or not source_unchanged(self.video_source.text().strip(),identity)
                    or self._subtitle_table_state()!=state or self._video_collect_cues()!=cues
                    or self._video_project_duration()!=duration
                    or self._video_locked_speaker_rows(cues,source)!=locked
                    or getattr(self,'_alignment_translation_link',None)!=link):
                self.video_status.setText('Dữ liệu đã đổi; hãy kiểm tra lại.'); return
            refreshed = update_source_link(link,source,cues,expected)
            if link is not None and refreshed is None:
                raise ValueError('Liên kết nguyên ngữ không còn hợp lệ; hãy liên kết lại trước khi sửa.')
            table = self.video_cues
            cells = [(table.item(r.timing.row,1),r.timing.end_ms) for r in repairs]
            if any(item is None for item,_ in cells): raise ValueError('Bảng phụ đề đã đổi.')
            originals = [(item,item.text()) for item,_ in cells]
            blocked = table.blockSignals(True)
            try:
                for item,end in cells: item.setText(srt_time(end))
                self._invalidate_caption_index()
                if self._video_collect_cues()!=expected: raise ValueError('Kết quả sửa không khớp dự kiến.')
            except Exception:
                for item,value in originals: item.setText(value)
                self._invalidate_caption_index()
                raise
            finally:
                table.blockSignals(blocked)
            if refreshed is not None: self._alignment_translation_link=refreshed
            self._invalidate_caption_index()
            self._video_select_cue()
            self._timeline_refresh()
            self._video_refresh_caption_at(self.video_player.position())
            self.video_status.setText(f'Đã sửa {len(repairs)} dòng · chồng lấn {before["overlap_excess_ms"]} → {after["overlap_excess_ms"]} ms.')
            self._record_quality('Subtitle structural repair',source,after['issues'],{'changed':len(repairs),'before':len(before['issues']),'after':len(after['issues']),'overlap_before_ms':before['overlap_excess_ms'],'overlap_after_ms':after['overlap_excess_ms']})
        except Exception as exc:
            QMessageBox.warning(self,title,str(exc))

    def _video_link_original_subtitles(self):
        from .cue_alignment import make_source_link
        try:
            source=self.video_source.text().strip()
            if not source or not Path(source).is_file(): raise ValueError('Cần nạp video nguồn.')
            current=self._video_collect_cues()
            if not current: raise ValueError('Cần nạp phụ đề đã dịch.')
            path,_=QFileDialog.getOpenFileName(self,'Chọn phụ đề nguyên ngữ tương ứng','','Phụ đề (*.srt *.ass *.vtt *.lrc)')
            if not path: return
            original=read_subtitles(path)
            link=make_source_link(source,current,original,self.video_source_lang.text().strip() or 'auto')
            if QMessageBox.question(self,'Liên kết nguyên ngữ',f'{len(current)} câu có cùng timecode. Xác nhận đây là phụ đề gốc tương ứng từng câu, không phải một bản khác?')!=QMessageBox.Yes: return
            self._alignment_translation_link=link
            self._video_refresh_original_text(self._video_selected_row())
            self._video_autosave_session()
            self.video_status.setText(f'Đã liên kết {len(current)} câu nguồn; dùng Căn theo lời thoại để đề xuất timecode.')
        except Exception as exc:
            QMessageBox.warning(self,'Liên kết phụ đề gốc',str(exc))






    def _video_mixed_key(self, source, identity, state, cues):
        return (source, identity, state, self._video_completion_run_scope(source,identity),
                self.video_asr_sensitivity.currentData(), self._video_project_duration(),
                tuple(sorted(self._video_locked_speaker_rows(cues,source))))

    def _video_start_mixed_review(self):
        from .mixed_review import MixedReview
        source,identity,state,cues=self._video_recovery_context()
        from .mixed_review_store import restore_mixed, save_mixed
        key=self._video_mixed_key(source,identity,state,cues)
        self._mixed_subtitle_review=(restore_mixed(PROJECT_DIR,key,cues,self._video_project_duration()) if self.video_asr_resume.isChecked() else None) or MixedReview(key)
        if self.video_asr_resume.isChecked(): save_mixed(PROJECT_DIR,self._mixed_subtitle_review)
        self.video_status.setText('Đang thu thập đề xuất. Chạy các tác vụ riêng trong Hoàn thiện phụ đề, sau đó Duyệt tập trung.')
        self._video_subtitle_completion()

    def _video_start_mixed_auto(self):
        from .mixed_review import MixedReview
        from .mixed_review_store import restore_mixed
        from .chinese_asr import MODELS
        source,identity,state,cues=self._video_recovery_context()
        if self._recognition_content()!='dialogue' or self.video_asr_model.currentData() in MODELS or self.video_source_lang.text().strip() in ('','auto'):
            raise ValueError('Chọn hội thoại, Whisper và ngôn ngữ nguồn cụ thể.')
        key=self._video_mixed_key(source,identity,state,cues)
        pending=getattr(self,'_mixed_subtitle_review',None)
        if pending is None:
            pending=(restore_mixed(PROJECT_DIR,key,cues,self._video_project_duration()) if self.video_asr_resume.isChecked() else None) or MixedReview(key)
        if pending.key!=key: raise ValueError('Snapshot đã đổi; hủy phiên cũ trước.')
        if QMessageBox.question(self,'Thu thập tự động','Thu thập vùng chưa thử theo ngân sách từng lượt, một lượt timecode và một lượt kiểm chứng ưu tiên. Vùng đã thử cùng trạng thái dự án vẫn cần nghe đối chiếu; muốn chạy lại, đặt lại lịch ở chế độ tự động có duyệt. Có thể dừng tác vụ và tiếp tục từ checkpoint. Không sửa phụ đề trước khi duyệt tập trung. Nếu áp dụng toàn bộ và giảm vùng thiếu, có thể thu thập thêm một lượt. Tiếp tục?')!=QMessageBox.Yes: return
        self._mixed_subtitle_review=pending
        if pending.recovery_basis is None and not pending.recovery_batches and 'addition' in pending.groups:
            # Older/manual collection is not proof of a complete schedule.
            pending.groups.pop('addition')
        pending.recovery_active=None
        pending.automatic=True
        pending.auto_recheck_remaining=1
        pending.scan_requested=False
        self._video_collect_mixed_next(pending)

    def _video_collect_mixed_next(self,pending):
        from .speech_workspace import validated_speech_spans
        from .subtitle_completion import completion_status
        from .recovery_workspace import recovery_rows, recovery_schedule
        from .subtitle_deep_review import plan_evidence_review as plan_review
        from .subtitle_acceptance import current_evidence
        from .subtitle_evidence_store import restore_evidence
        try:
            if getattr(self,'_mixed_subtitle_review',None) is not pending or not getattr(pending,'automatic',False): return
            source,identity,state,cues=self._video_recovery_context()
            if pending.key!=self._video_mixed_key(source,identity,state,cues): raise ValueError('Snapshot đã đổi.')
            stamp=getattr(self,'_speech_map_stamp',None) or {}
            spans=validated_speech_spans(stamp,source,self._video_project_duration()) if stamp.get('mode')!='music_gap_scan' else None
            from .multi_evidence_recognition import full_scan_needed
            if (cues and full_scan_needed(stamp,spans) and pending.recovery_basis is None
                    and not pending.recovery_batches and not getattr(pending,'scan_requested',False)):
                pending.scan_requested=True
                self._video_scan_missing_dialogue(full=True,after_scan=lambda:self._video_collect_mixed_next(pending)); return
            if spans is None:
                if pending.recovery_basis is not None: pending.check_recovery_map(spans,self._video_project_duration())
                if getattr(pending,'scan_requested',False): raise ValueError('Chưa có bản đồ lời nói hợp lệ.')
                pending.scan_requested=True
                self._video_scan_missing_dialogue(full=bool(cues and pending.recovery_basis is None and not pending.recovery_batches),after_scan=lambda:self._video_collect_mixed_next(pending)); return
            # Validate the original schedule even after its final retry finished.
            # A resumed collection must never silently reuse stale recovery geometry.
            duration=self._video_project_duration()
            if pending.recovery_basis is not None or not pending.recovery_batches:
                from .auto_recovery_ledger import restore_history
                from .completion_pipeline import pipeline_key
                # Freeze the common history at admission, not after each worker.
                strict_key=pipeline_key(pending.key[3],cues,spans,duration,pending.key[4],pending.key[6])
                history=restore_history(PROJECT_DIR,strict_key,duration) if self.video_asr_resume.isChecked() else ([] if pending.recovery_basis is None else None)
                first_basis=pending.recovery_basis is None
                pending.prepare_shared_recovery(spans,cues,duration,history)
                if first_basis and self.video_asr_resume.isChecked() and strict_key is not None:
                    from .mixed_review_store import save_mixed
                    if not save_mixed(PROJECT_DIR,pending):
                        raise OSError('Không lưu được lịch phục hồi chung.')
            else:
                # Resume an older collection with its original geometry, but
                # don't publish its unversioned worker evidence to common history.
                rows=recovery_rows(cues,completion_status(spans,cues)['gaps'],duration)
                pending.prepare_recovery(recovery_schedule(rows))
            if ('addition' not in pending.groups or pending.recovery_cursor < len(pending.recovery_batches)
                or (pending.recovery_batches and pending.recovery_retry_start is None)):
                if pending.recovery_cursor == len(pending.recovery_batches) and pending.recovery_retry_start is None:
                    pending.prepare_retry()
                    from .mixed_review_store import save_mixed
                    if self.video_asr_resume.isChecked() and not save_mixed(PROJECT_DIR,pending):
                        raise OSError('Không lưu được lịch thử bổ sung.')
                batches=pending.recovery_batches
                pending.recovery_schedule_report=pending.recovery_progress()
                if pending.recovery_cursor < len(batches):
                    index=pending.recovery_cursor
                    windows=[row[:2] for row in batches[index]]
                    pending.recovery_active=index
                    self.video_status.setText(pending.recovery_progress())
                    self._video_run_missing_regions(windows,source,identity,state,cues,packed=True,recovery_mode='deep' if pending.recovery_retry_start is not None and index>=pending.recovery_retry_start else 'balanced',mixed_batch=(pending,index)); return
                if 'addition' not in pending.groups:
                    self._video_stage_mixed('addition',[],[],source,identity,state,cues); return
            if 'timing' not in pending.groups:
                if cues: self._video_align_existing(collect_auto=True); return
                self._video_stage_mixed('timing',[],[],source,identity,state,cues); return
            if 'content' not in pending.groups:
                key=self._video_deep_review_key(source,identity,state)
                ledger=restore_evidence(PROJECT_DIR,key,cues,getattr(self,'_deep_review_ledger',None))
                plan=plan_review(cues,spans,self._video_project_duration(),self._video_locked_speaker_rows(cues,source),current_evidence(ledger,key,cues),stamp,self.video_source_lang.text().strip() or 'auto')
                if plan['regions']: self._video_deep_content_review(collect_auto=True); return
                self._video_stage_mixed('content',[],[],source,identity,state,cues); return
            pending.automatic=False
            if pending.proposals(): self._video_open_mixed_review()
            else:
                if self.video_asr_resume.isChecked() and pending.recovery_basis is not None:
                    from .completion_pipeline import pipeline_key
                    strict_key=pipeline_key(pending.key[3],cues,spans,duration,pending.key[4],pending.key[6])
                    if not pending.publish_confirmed(PROJECT_DIR,strict_key,duration,[]):
                        raise OSError('Không lưu được bằng chứng lịch chung.')
                self.video_status.setText('Đã thu thập các nhóm giới hạn; không có đề xuất. Chưa phải nghiệm thu tuyệt đối. '+getattr(pending,'recovery_schedule_report',''))
        except Exception as exc:
            pending.automatic=False
            QMessageBox.warning(self,'Thu thập tự động',str(exc))

    def _video_cancel_mixed_review(self):
        from .mixed_review_store import discard_mixed
        pending=getattr(self,'_mixed_subtitle_review',None)
        if pending is not None and not discard_mixed(PROJECT_DIR,pending):
            raise OSError('Không xóa được phiên đã lưu; chưa hủy.')
        self._mixed_subtitle_review=None
        self.video_status.setText('Đã bỏ phiên thu thập; chưa thay đổi phụ đề.')

    def _video_stage_mixed(self,kind,values,views,source,identity,state,cues, *, mixed_batch=None, partial=False, complete=False, attempt_windows=None):
        pending=getattr(self,'_mixed_subtitle_review',None)
        if pending is None: return False
        try:
            if not self._video_recovery_current(source,identity,state):
                raise ValueError('Nguồn hoặc phụ đề đã đổi.')
            key=self._video_mixed_key(source,identity,state,cues)
            if mixed_batch is not None:
                if mixed_batch[0] is not pending or pending.recovery_active!=mixed_batch[1]:
                    return True
                pending.finish_recovery_batch(key,mixed_batch[1],values,views,partial,complete=complete,**({'attempt_windows':attempt_windows} if attempt_windows is not None else {}))
                pending.recovery_schedule_report=pending.recovery_progress()
            else:
                if kind=='addition' and pending.recovery_batches:
                    raise ValueError('Phiên có hàng đợi phục hồi; tiếp tục tự động hoặc hủy phiên trước.')
                pending.stage(key,kind,values,views)
            from .mixed_review_store import save_mixed
            saved=self.video_asr_resume.isChecked() and save_mixed(PROJECT_DIR,pending)
            self.video_status.setText(f'Đã thu thập {len(pending.proposals())} đề xuất; '+('đã lưu checkpoint.' if saved else 'chỉ lưu RAM; chưa có checkpoint.'))
            if getattr(pending,'automatic',False) and self.video_asr_resume.isChecked() and not saved:
                pending.automatic=False
                self.video_status.setText('Dừng thu thập: không lưu được checkpoint; kết quả hiện chỉ còn trong RAM.')
            if getattr(pending,'automatic',False):
                callback=lambda:self._video_collect_mixed_next(pending)
                if self._queue_active: self._subtitle_completion_pending=callback
                else: QTimer.singleShot(0,callback)
        except (ValueError,TypeError,IndexError) as exc:
            pending.automatic=False
            self.video_status.setText(str(exc)+' Hủy phiên thu thập và bắt đầu lại.')
        return True

    def _video_open_mixed_review(self):
        pending=getattr(self,'_mixed_subtitle_review',None)
        if pending is None or not pending.proposals(): return
        source,identity,state,cues=self._video_recovery_context()
        key=self._video_mixed_key(source,identity,state,cues)
        if pending.key!=key: raise ValueError('Phiên thu thập không còn hợp lệ. Hủy phiên và tạo lại đề xuất.')
        from .review_workspace_dialog import SubtitleReviewWorkspace
        locked=self._video_locked_speaker_rows(cues,source)
        def validate(indices):
            return pending.plan(cues,indices,locked=locked,duration_ms=self._video_project_duration())
        self.video_player.pause()
        displayed=pending.proposals()
        from .recognition_evidence_audit import conflict_review_labels
        from dataclasses import replace
        additions=[(i,p.value) for i,p in enumerate(displayed) if p.kind=='addition']
        labels=conflict_review_labels([v for _,v in additions],[displayed[i].view for i,_ in additions])
        conflicts={additions[j][0]:label for j,label in labels.items()}
        views=[replace(p.view,warning=' · '.join(filter(None,(p.view.warning,conflicts[i])))) if i in conflicts else p.view for i,p in enumerate(displayed)]
        from .recognition_evidence_audit import acoustic_priorities
        from .speech_workspace import validated_speech_spans
        stamp=getattr(self,'_speech_map_stamp',None) or {}
        spans=validated_speech_spans(stamp,source,self._video_project_duration())
        if stamp.get('mode')=='music_gap_scan':
            spans=None
        pending.check_recovery_map(spans,self._video_project_duration())
        priorities={additions[j][0]:score for j,score in acoustic_priorities(
            [v for _,v in additions],spans,self._video_project_duration()).items()}
        dialog=SubtitleReviewWorkspace(self,source,views,title='Duyệt phụ đề tập trung',apply_label='Áp dụng',report='Chọn toàn bộ hoặc lọc theo loại. Chọn toàn bộ bao gồm cả dòng đang ẩn. Đề xuất chưa chọn sẽ cần kiểm chứng lại sau khi áp dụng.\n'+pending.recovery_progress()+'\n'+pending.recovery_detail(),validator=validate,priorities=priorities,alternatives=pending.alternatives(),
            alternative_validator=lambda indices,alts: pending.plan(cues,indices,locked=locked,duration_ms=self._video_project_duration(),alternatives=alts))
        try:
            if dialog.exec()!=QDialog.Accepted: return
            selected=dialog.selected()
            alternatives=dialog.selected_alternatives()
        finally: dialog.deleteLater()
        if getattr(self,"_mixed_subtitle_review",None) is not pending or pending.proposals()!=displayed:
            raise ValueError("Danh sách đề xuất đã thay đổi; mở lại cửa sổ duyệt.")
        if self._video_apply_mixed_review(pending,selected,source,identity,state,cues,alternatives=alternatives):
            history_saved=True
            if self.video_asr_resume.isChecked() and pending.recovery_basis is not None:
                # Only original proposals actually present after an additions-only
                # transaction count as resolved. Changed text/timing invalidates
                # carry-forward evidence; old-snapshot evidence stays separate.
                latest=self._video_collect_cues()
                present={(c.start_ms,c.end_ms,c.text) for c in latest}
                unresolved=[p.value for i,p in enumerate(displayed) if p.kind=='addition' and
                            (i not in selected or (p.value.start_ms,p.value.end_ms,p.value.text) not in present)]
                addition_only=all(displayed[i].kind=='addition' for i in selected)
                if addition_only:
                    current_spans,current_scope,strict_key=self._video_pipeline_context(source,identity,latest)
                    if (self._video_recovery_current(source,identity,self._subtitle_table_state())
                        and current_scope==(pending.key[3],pending.key[4]) and current_spans==spans
                        and self._video_project_duration()==pending.key[5]):
                        history_saved=pending.publish_confirmed(PROJECT_DIR,strict_key,self._video_project_duration(),unresolved,carry_basis=True)
                    else:history_saved=False
                else:
                    from .completion_pipeline import pipeline_key
                    old_key=pipeline_key(pending.key[3],cues,spans,self._video_project_duration(),pending.key[4],pending.key[6])
                    history_saved=pending.publish_confirmed(PROJECT_DIR,old_key,self._video_project_duration(),[p.value for p in displayed if p.kind=='addition'])
            from .mixed_review_store import discard_mixed
            removed=discard_mixed(PROJECT_DIR,pending)
            self._mixed_subtitle_review=None
            if not removed: self.video_status.setText('Đã áp dụng; không xóa được checkpoint cũ. Không dùng lại trên snapshot mới.')
            if not history_saved:
                self.video_status.setText('Đã áp dụng phụ đề nhưng chưa lưu được bằng chứng lịch chung; dừng thu thập tự động.')
                return
            if not self._video_mixed_revalidate(pending,selected,source,identity,cues):
                self._video_offer_completion(source,identity,self._subtitle_table_state())

    def _video_mixed_revalidate(self,pending,selected,source,identity,before_cues):
        from .speech_workspace import validated_speech_spans
        from .subtitle_completion import completion_status
        from .mixed_review import MixedReview, should_recollect
        try:
            new_source,new_identity,state,cues=self._video_recovery_context()
            if (new_source,new_identity)!=(source,identity): return False
            stamp=getattr(self,'_speech_map_stamp',None) or {}
            spans=validated_speech_spans(stamp,source,self._video_project_duration()) if stamp.get('mode')!='music_gap_scan' else None
            before=completion_status(spans,before_cues); after=completion_status(spans,cues)
            self.video_status.setText('Kiểm tra sau giao dịch: '+after['message'])
            if not should_recollect(pending,selected,before,after): return False
            next_review=MixedReview(self._video_mixed_key(source,identity,state,cues))
            next_review.automatic=True
            next_review.auto_recheck_remaining=pending.auto_recheck_remaining-1
            self._mixed_subtitle_review=next_review
            QTimer.singleShot(0,lambda:self._video_collect_mixed_next(next_review))
            return True
        except (ValueError,TypeError,RuntimeError,OSError) as exc:
            logging.warning('Không thể tự kiểm tra sau giao dịch: %s',exc)
            return False

    @committed_edit
    def _video_apply_mixed_review(self,pending,selected,source,identity,state,cues,*,alternatives=()):
        from .subtitle_transaction import subtitle_transaction
        from .speaker_director_pro import cue_keys
        if self._queue_active or self.queue or not self._video_recovery_current(source,identity,state) or self._video_mixed_key(source,identity,state,cues)!=pending.key:
            raise ValueError('Nguồn, phụ đề hoặc cấu hình đã thay đổi.')
        if pending.recovery_basis is not None:
            from .speech_workspace import validated_speech_spans
            stamp=getattr(self,'_speech_map_stamp',None) or {}
            spans=validated_speech_spans(stamp,source,self._video_project_duration()) if stamp.get('mode')!='music_gap_scan' else None
            duration=self._video_project_duration()
            pending.check_recovery_map(spans,duration)
            if self.video_asr_resume.isChecked():
                from .auto_recovery_ledger import restore_history
                from .completion_pipeline import pipeline_key
                old_key=pipeline_key(pending.key[3],cues,spans,duration,pending.key[4],pending.key[6])
                pending.check_recovery_history(restore_history(PROJECT_DIR,old_key,duration))
        locked=self._video_locked_speaker_rows(cues,source)
        groups,expected=pending.plan(cues,selected,locked=locked,duration_ms=self._video_project_duration(),alternatives=alternatives)
        old_keys=cue_keys(cues); new_keys=cue_keys(expected)
        if {old_keys[i] for i in locked}!={new_keys[i] for i in self._video_locked_speaker_rows(expected,source)}:
            raise ValueError('Đề xuất ảnh hưởng khóa vai.')
        table=self.video_cues
        with subtitle_transaction(self):
            blocked=table.blockSignals(True)
            try:
                for row,text in groups['content']: table.item(row,2).setText(text)
                for p in groups['timing']:
                    table.item(p.row,0).setText(srt_time(p.start_ms)); table.item(p.row,1).setText(srt_time(p.end_ms))
                for cue in groups['addition']: self._video_append_cue(cue,refresh_voices=False)
                self._invalidate_caption_index()
                self._video_sort_cues()
            finally: table.blockSignals(blocked)
            self._invalidate_caption_index()
            if self._video_collect_cues()!=expected: raise ValueError('Kết quả giao dịch không khớp kế hoạch.')
            self._timeline_refresh(); self._video_refresh_caption_at(self.video_player.position())
            self._video_autosave_session(strict=True)
        self.video_status.setText(f'Đã áp dụng {len(selected)} đề xuất trong một giao dịch. Có thể hoàn tác; cần kiểm chứng lại.')
        return True

    def _video_subtitle_completion(self, _checked=False):
        """Guide the next action without treating coverage as transcription accuracy."""
        from .speech_workspace import validated_speech_spans,speech_map_scope
        from .subtitle_completion import completion_status
        try:
            source,identity,state,cues=self._video_recovery_context()
            stamp=getattr(self,'_speech_map_stamp',None) or {}
            content_type=self._recognition_content()
            spans=validated_speech_spans(stamp,source,self._video_project_duration())
            if (stamp.get('mode')=='music_gap_scan') != (content_type!='dialogue'):
                spans=None
            status=completion_status(spans,cues)
            status['speech_map_scope']=speech_map_scope(stamp) if spans is not None else 'unknown'
            status['full_scan_attempted']=spans is not None and stamp.get('full_scan_attempted') is True
            from .completion_guidance import current_guidance,review_ranges,audition_bounds,workspace_recommendation
            guidance=current_guidance(stamp,cues) if spans is not None and content_type=='dialogue' else None
            if guidance:status['recognition_guidance']=guidance
            if content_type=='dialogue' and status['speech_map_scope']=='full':
                from .cue_timing_evidence import audit_cue_activity
                status['cue_activity']=audit_cue_activity(cues,[(a*16,b*16) for a,b in spans],stamp['duration_ms']*16,'full')
            from .subtitle_completion_dialog import SubtitleCompletionDialog
            from .subtitle_deep_review import plan_evidence_review as plan_review
            from .subtitle_quality import audit_summary
            key=self._video_deep_review_key(source,identity,state)
            ledger=getattr(self,'_deep_review_ledger',None)
            from .subtitle_acceptance import current_evidence, acceptance_report
            from .subtitle_evidence_store import restore_evidence
            ledger=restore_evidence(PROJECT_DIR,key,cues,ledger)
            evidence=current_evidence(ledger,key,cues)
            locked=self._video_locked_speaker_rows(cues,source) if cues else set()
            plan=plan_review(cues,spans,self._video_project_duration(),locked,evidence,stamp,self.video_source_lang.text().strip() or 'auto')
            audit=audit_summary(cues,duration_ms=self._video_project_duration())
            report=acceptance_report(status,plan,evidence,audit,len(cues))
            if status['full_scan_attempted'] and status['speech_map_scope']!='full':
                report+='\nĐã quét toàn nguồn nhưng còn phạm vi chưa xác minh; ưu tiên nghe đối chiếu hoặc kiểm chứng nội dung, không bắt buộc lặp quét.'
            activity=status.get('cue_activity',{})
            if activity.get('no_activity') or activity.get('low_activity'):
                report+=f"\nĐối chứng VAD toàn nguồn: {activity['no_activity']} câu không giao, {activity['low_activity']} câu ít giao; nghe xác minh, không tự xóa."
                if activity['targets_truncated']:report+=' Danh sách nghe giới hạn 256 câu.'
            from .recognition_evidence_audit import audit_existing
            lang_field=getattr(self,'video_source_lang',None)
            language=lang_field.text().strip() if lang_field is not None else 'auto'
            link=getattr(self,'_alignment_translation_link',None)
            if link is not None:
                language='auto'  # displayed text may be a translation
            hints=audit_existing(cues,language)
            if hints:
                report+=f'\nKiểm tra nhận dạng: {len(set(i for i,_ in hints))} câu có cảnh báo trên văn bản đang hiển thị; nếu là bản dịch, cần đối chiếu nguyên ngữ.'
                report+='\n'+'\n'.join(f'Dòng {i}: {h}' for i,h in hints[:40])
                if len(hints)>40: report+=f'\n… còn {len(hints)-40} cảnh báo.'

            word_report=None; matched_cues=0; word_groups={}
            # RC682: source-level evidence survives restart; only exact current cue matches enter this report.
            if content_type=='dialogue' and spans is not None and self.video_asr_resume.isChecked():
                from .shared_alignment_evidence import evidence_key, restore_words, evidence_for_cues
                from .word_acoustic_audit import audit_words
                try:
                    word_key=evidence_key(source,self.video_source_lang.text().strip() or 'auto',
                        self.video_asr_model.currentData(),self.video_asr_beam.value(),
                        self.video_asr_sensitivity.currentData())
                    words=restore_words(PROJECT_DIR/'asr_checkpoints',word_key,getattr(self,'_shared_alignment_evidence',None))
                    if words is not None:
                        matched_words, matched_cues=evidence_for_cues(words,cues,by_row=word_groups)
                        report+=f"\nBằng chứng từ: {matched_cues}/{len(cues)} câu khớp chính xác văn bản và phạm vi thời gian; các câu khác chưa được xác minh bằng dữ liệu này."
                        word_report=audit_words(matched_words,spans,self._video_project_duration()) if status['speech_map_scope']=='full' else None
                        if status['speech_map_scope']!='full':report+='\nBản đồ chỉ quét vùng thiếu; không dùng để kết luận từ trong câu đã có thiếu bằng chứng.'
                        if word_report is not None:
                            report+=f"\nĐối chiếu từ/VAD: {word_report['total']} token hợp lệ; {word_report['unsupported']} ngoài vùng hoạt động; {word_report['partial']} phủ dưới 50%; {word_report['invalid']} mốc không hợp lệ. Không phải điểm chính xác lời thoại."
                            report+=''.join(f"\n{a}–{b} ms: {text}" for a,b,text in word_report['examples'])
                except (ValueError,TypeError,OSError):
                    pass

            from .acoustic_acceptance import acoustic_report, timing_snapshot
            sensitivity=getattr(self,'video_asr_sensitivity',None)
            timing_key=timing_snapshot(key,cues,locked,spans if status['speech_map_scope']=='full' else None,sensitivity.currentData() if sensitivity is not None else None,getattr(self,'_alignment_translation_link',None))
            from .completion_checkpoint import restore_timing
            timing=restore_timing(PROJECT_DIR,timing_key,getattr(self,'_completion_timing_evidence',None))
            report+='\n'+acoustic_report(status['gaps'],cues,content_type!='dialogue',timing,timing_key)
            if timing and timing.get('proposed') and self.video_asr_resume.isChecked():
                from .timing_review_cache import restore_review
                pending=restore_review(PROJECT_DIR,timing_key,cues,locked,self._video_project_duration())
                if pending is not None:
                    report+=f'\nCó {len(pending[0])} đề xuất timecode đã lưu; mở Căn chỉnh timecode để duyệt lại không cần ASR.'

            actions=[]; handlers={}
            def add(key,label,description,handler):
                actions.append((key,label,description)); handlers[key]=handler
            mixed=getattr(self,'_mixed_subtitle_review',None)
            if mixed is None and content_type=='dialogue' and self.video_asr_resume.isChecked():
                from .mixed_review_store import restore_mixed
                mixed=restore_mixed(PROJECT_DIR,self._video_mixed_key(source,identity,state,cues),cues,self._video_project_duration())
                if mixed is not None: self._mixed_subtitle_review=mixed
            if mixed is not None:
                from .subtitle_quality_gate import mixed_resolution
                next_mixed,_=mixed_resolution(mixed)
                if next_mixed=='mixed_continue':
                    add('mixed_continue','Tiếp tục thu thập tự động','Chỉ chạy nhóm chưa thu thập.',self._video_start_mixed_auto)
                add('mixed_cancel','Kết thúc phiên rỗng' if next_mixed=='mixed_cancel' else 'Hủy thu thập đề xuất','Bỏ phiên chưa áp dụng.',self._video_cancel_mixed_review)
                if mixed.proposals():
                    add('mixed_review',f'Duyệt tập trung ({len(mixed.proposals())})','Kiểm tra xung đột và áp dụng một giao dịch.',self._video_open_mixed_review)
                report+=f'\nĐang thu thập {len(mixed.proposals())} đề xuất · {len(mixed.groups)}/3 nhóm đã xử lý; các tác vụ riêng chỉ tạo đề xuất, chưa sửa phụ đề.'
            elif content_type=='dialogue':
                add('mixed_auto','Thu thập tự động và duyệt chung','Một lượt giới hạn cho từng loại đề xuất.',self._video_start_mixed_auto)
                add('mixed_start','Thu thập đề xuất','Duyệt chung phục hồi, nội dung và timecode.',self._video_start_mixed_review)
            if content_type=='dialogue' and mixed is None:
                add('pipeline','Hoàn thiện thông minh','Quét toàn nguồn khi cần, phục hồi, timecode và đối chứng nội dung có duyệt; không tự xuất.',self._video_start_completion_pipeline)
            if status['stage'] in ('scan','recover'):
                add('recover','01 · Quét / phục hồi vùng thiếu','Quét khi chưa có bằng chứng; duyệt câu bổ sung.',self._video_recognize_all_missing)
                if content_type=='dialogue' and mixed is None:
                    add('auto','Phục hồi tự động có duyệt','Tối đa 2 lượt mỗi phiên; ưu tiên vùng chưa thử, giữ vùng chưa xác minh.',self._video_start_auto_completion)
            if content_type=='dialogue' and mixed is None and status['speech_map_scope']!='full' and (spans is not None or cues):
                add('scan_full','Kiểm chứng toàn nguồn và phục hồi','Bổ sung bản đồ lời nói còn thiếu, sau đó chọn vùng nhận dạng.',lambda:self._video_scan_missing_dialogue(full=True,recover=True))
            residuals=review_ranges(status)
            if residuals:
                def inspect_residuals():
                    from .residual_review_dialog import ResidualReviewDialog
                    def listen(a,b):
                        if self._video_recovery_current(source,identity,state):
                            lo,hi=audition_bounds(a,b,self._video_project_duration())
                            self._video_listen_interval(source,lo,hi,f'Vùng nghi thiếu: {a}–{b} ms')
                    window=ResidualReviewDialog(self,residuals,listen)
                    try:window.exec()
                    finally:window.deleteLater()
                add('residual',f'Nghe vùng cần kiểm tra ({len(residuals)})','Tất cả vùng chưa phủ, kể cả dưới 100 ms; thêm đề xuất ASR còn nghi vấn.',inspect_residuals)
                if guidance and guidance.get('review_truncated'):
                    report+='\nDanh sách bằng chứng ASR bổ sung giới hạn 256 vùng; báo cáo gốc giữ thống kê đầy đủ.'
            if cues:
                if content_type=='dialogue' and plan['regions']:
                    add('deep','02 · Kiểm chứng ưu tiên','Tối đa 32 câu / 120 giây gồm đối chứng; ưu tiên bằng chứng ASR và câu nghi vấn.',self._video_deep_content_review)
                add('full','Kiểm chứng toàn bộ nội dung','Nhận dạng lại nguyên ngữ; giữ vai và timecode.',self._video_completion_content)
                add('timing','03 · Căn chỉnh timecode','Đối chiếu timestamp từ; duyệt trước khi sửa.',self._video_align_existing)
                add('audit','04 · Kiểm tra cấu trúc','Xem lỗi, cảnh báo và nghe tại từng dòng.',self._video_audit_subtitles)
                def guarded_export():
                    if not gate['ready'] and QMessageBox.question(self,'Nghiệm thu phụ đề',
                        gate['message']+'\n'+'\n'.join(reason for _,reason in gate['issues'])+'\nVẫn xuất bản chưa nghiệm thu?')!=QMessageBox.Yes:
                        return
                    self._video_export_subtitles()
                add('export','05 · Xuất lại phụ đề','Kiểm tra bằng chứng trước khi xuất.',guarded_export)
            from .subtitle_completion import completion_dashboard, workspace_actions
            actions, setup_notes=workspace_actions(actions,content_type,self.video_asr_model.currentData(),
                lang_field.text() if lang_field is not None else 'auto', translated=link is not None)
            from .acoustic_acceptance import gap_triage
            groups=gap_triage(status['gaps'],cues,music=content_type!='dialogue')
            status=completion_dashboard(status,groups,plan,audit,evidence,timing,actions)
            from .subtitle_quality_gate import evaluate, resolution
            from .cue_risk import review_rows
            risks=review_rows(cues,spans if content_type=='dialogue' and link is None and status['speech_map_scope']=='full' else None,
                              word_groups,hints,evidence,locked)
            if risks:
                def inspect_risks():
                    from .cue_risk_dialog import RiskDialog
                    from .chinese_asr import MODELS
                    can_verify=(mixed is None and content_type=='dialogue' and link is None and
                                self.video_asr_model.currentData() not in MODELS and
                                language.lower() not in ('','auto'))
                    def listen(c):
                        if self._video_recovery_current(source,identity,state):
                            self._video_listen_interval(source,c.start_ms,c.end_ms,c.text)
                    reason=('Đóng phiên duyệt tập trung trước khi kiểm chứng riêng.' if mixed is not None else
                            'Kiểm chứng cần hội thoại và phụ đề nguyên ngữ chưa dịch.' if content_type!='dialogue' or link is not None else
                            'Chọn model Whisper trong tùy chọn Nhận dạng.' if self.video_asr_model.currentData() in MODELS else
                            'Chọn ngôn ngữ nguồn cụ thể (ví dụ zh cho tiếng Trung) trong tùy chọn Nhận dạng, rồi mở lại Đối chiếu.' if language.lower() in ('','auto') else None)
                    window=RiskDialog(self,cues,risks,listen,can_verify,reason)
                    try:
                        if window.exec()!=QDialog.Accepted or not window.request: return
                        mode,ids=window.request
                    finally:
                        window.deleteLater()
                    if not self._video_recovery_current(source,identity,state): return
                    if mode=='verify' and can_verify:
                        self._video_deep_content_review(selected_ids=ids)
                    elif mode=='jump':
                        i=next(iter(ids))
                        self.video_cues.selectRow(i)
                        self.video_cues.scrollToItem(self.video_cues.item(i,2))
                        self._video_seek_to(max(0,cues[i].start_ms))
                add('risks',f'Đối chiếu {len({r[0] for r in risks})} câu cần nghe','Lọc, chọn toàn bộ, nghe hoặc kiểm chứng nhóm đã chọn.',inspect_risks)
                report+='\n'+'\n'.join(f'Dòng {i+1} · {group} · {msg}' for i,group,msg,_ in risks[:40])
            gate=evaluate(status,plan,evidence,audit,timing,risks,word_report,matched_cues,len(cues),mixed)
            status['quality_gate']=gate['message']
            status['setup_notes']=setup_notes
            status['recommended_action'],status['recommendation_reason']=resolution(gate,actions,(status['recommended_action'],status['recommendation_reason']),status,timing,plan,word_report)
            if guidance and mixed is None:
                status['recommended_action'],status['recommendation_reason']=workspace_recommendation(
                    guidance,actions,(status['recommended_action'],status['recommendation_reason']))
            report+='\n'+gate['message']+'\n'+'\n'.join(reason for _,reason in gate['issues'])
            if content_type=='dialogue' and mixed is None and status.get('gaps') and self.video_asr_resume.isChecked():
                _,_,stop_key=self._video_pipeline_context(source,identity,cues)
                from .auto_recovery_ledger import restore_history
                from .recovery_stop import covers_current_gaps
                prior=restore_history(PROJECT_DIR,stop_key,self._video_project_duration())
                if prior:
                    from .interval_geometry import subtract
                    current=status['gaps']; pending=subtract(current,prior,1)
                    current_ms=sum(b-a for a,b in current); pending_ms=sum(b-a for a,b in pending)
                    report+=f'\nVùng thiếu hiện tại: {(current_ms-pending_ms)/1000:.2f}s đã thử · {pending_ms/1000:.2f}s chưa có xác nhận xử lý; không phải khoảng lặng.'
                if covers_current_gaps(prior,status['gaps']):
                    report+='\nTất cả vùng còn thiếu đã có lịch sử thử. Vùng thiếu vẫn chưa được xác minh; nghe đối chiếu hoặc chủ động thử chế độ khác.'
                    if status['recommended_action'] in ('recover','auto','mixed_auto','mixed_start'):
                        status['recommended_action']='residual' if 'residual' in handlers else 'audit' if 'audit' in handlers else None
                        status['recommendation_reason']='Đã thử phục hồi; cần nghe đối chiếu hoặc chủ động chọn tác vụ khác.'
            if risks and status['recommended_action']=='audit' and 'risks' in handlers:
                status['recommended_action']='risks'
                status['recommendation_reason']='Nghe đối chiếu các dòng có bằng chứng mâu thuẫn; không lặp nhận dạng tự động.'
            dialog=SubtitleCompletionDialog(self,status,report,actions)
            accepted=dialog.exec()==QDialog.Accepted
            action=handlers.get(dialog.action) if accepted else None
            dialog.deleteLater()
            if action and self._video_recovery_current(source,identity,state) and self._recognition_content()==content_type:
                if mixed is not None: mixed.automatic=False
                action()
        except Exception as exc: QMessageBox.warning(self,'Hoàn thiện phụ đề',str(exc))









    def _video_deep_review_key(self,source,identity,state):
        from .subtitle_evidence_store import review_scope
        from .independent_content import verifier_identity
        chosen=getattr(self,'video_asr_gap_verifier',None)
        engine=chosen.currentData() if chosen is not None else 'none'
        settings=self._video_auto_completion_settings()
        if engine!='none':settings=(*settings,verifier_identity(engine))
        return review_scope(source,identity,settings,self.video_asr_glossary.text(),self._recognition_content())

    def _video_deep_content_review(self, *, on_complete=None, collect_auto=False, auto_continue=False, selected_ids=None):
        from .subtitle_deep_review import plan_evidence_review as plan_review,evidence_results,publication_receipt
        from .speech_workspace import validated_speech_spans
        from .region_asr import recognize_cue_regions
        from .independent_content import independent_review_options
        from .cue_review_context import context_windows
        from .chinese_asr import MODELS
        try:
            source,identity,state,cues=self._video_recovery_context()
            model=self.video_asr_model.currentData(); lang=self.video_source_lang.text().strip() or 'auto'
            if self._recognition_content()!='dialogue' or model in MODELS or lang=='auto':
                raise ValueError('Chọn hội thoại, Whisper và ngôn ngữ nguồn cụ thể.')
            key=self._video_deep_review_key(source,identity,state)
            ledger=getattr(self,'_deep_review_ledger',None)
            from .subtitle_acceptance import current_evidence
            from .subtitle_evidence_store import restore_evidence, record_evidence
            ledger=restore_evidence(PROJECT_DIR,key,cues,ledger)
            previous=current_evidence(ledger,key,cues)
            stamp=getattr(self,'_speech_map_stamp',None) or {}
            spans=validated_speech_spans(stamp,source,self._video_project_duration()) if stamp.get('mode')!='music_gap_scan' else None
            locked=self._video_locked_speaker_rows(cues,source)
            if getattr(self,'_alignment_translation_link',None) is not None:
                raise ValueError('Cần phụ đề nguyên ngữ để đối chứng.')
            if selected_ids is None:
                plan=plan_review(cues,spans,self._video_project_duration(),locked,previous,stamp,lang)
            else:
                from .review_session import plan_session
                plan=plan_session(cues,spans,self._video_project_duration(),locked,previous,selected_ids,confirmation=True)
                if not plan['regions']:
                    raise ValueError('Các dòng đã chọn đã được kiểm chứng, bị khóa, chồng lấn hoặc ngoài giới hạn thời gian.')
            regions=plan['regions']
            if not regions: raise ValueError('Không còn câu đủ điều kiện tự động. Nghe đối chiếu vùng được chuyển sang PCM/VAD hoặc timecode; có thể chọn câu để kiểm chứng thủ công.')
            stats={}
            if selected_ids is not None:
                prompt=(f"Đã chọn {len(selected_ids)} câu · {plan['matched']} đã khớp · {plan['excluded']} không đủ điều kiện.\n"
                        f"Kiểm chứng {len(regions)} câu trong {len(plan['groups'])} nhóm, tối đa {2*plan['decode_seconds']:.1f} giây âm thanh gồm đối chứng. "
                        "Mỗi nhóm tối đa 32 câu hoặc 120 giây gồm đối chứng. Duyệt chung sau khi xử lý hết.")
            else:
                prompt=('Phiên tự động: tối đa 3 nhóm, 120 giây âm thanh mỗi nhóm. ' if on_complete is not None else '')+f"{len(regions)} câu / {plan['seconds']:.1f} giây đích / tối đa {plan['decode_seconds']:.1f} giây gồm ngữ cảnh. Còn {plan['remaining']} câu chưa tới lượt; {len(plan.get('routed',{}))} chuyển sang kiểm tra PCM/VAD hoặc timecode."
            if not collect_auto and not auto_continue and QMessageBox.question(self,'Kiểm chứng ưu tiên',prompt+' Xác nhận phụ đề nguyên ngữ?')!=QMessageBox.Yes: return
            if not self._video_recovery_current(source,identity,state) or self._video_deep_review_key(source,identity,state)!=key: return
            def review_result(results):
                if not self._video_recovery_current(source,identity,state) or self._video_deep_review_key(source,identity,state)!=key:
                    return publication_receipt(regions,stale=True)
                if self._video_locked_speaker_rows(cues,source)!=locked:
                    self.video_status.setText('Khóa vai đã đổi. Giữ nguyên phụ đề.')
                    return publication_receipt(regions,stale=True)
                results=list(results)
                evidence=evidence_results(cues,regions,results)
                if len(evidence)!=len(regions):
                    matches={i:v for i,v in evidence.items() if v=='match'}
                    if matches:
                        self._deep_review_ledger=record_evidence(PROJECT_DIR,key,cues,matches,ledger)
                    self.video_status.setText(f'Còn {len(regions)-len(evidence)} câu chưa trả kết quả. Giữ nguyên phụ đề.')
                    return publication_receipt(regions,evidence)
                mixed=getattr(self,'_mixed_subtitle_review',None)
                accepted=self._video_recognize_regions_done(results,source,identity,state,cues,evidence_kinds=evidence,review_details=stats.get("unresolved_rows",{}) if on_complete is None else None,**({"independent_hints":stats["independent_hints"]} if stats.get("independent_hints") else {}))
                # A dismissed or staged proposal must remain eligible for review.
                if accepted:
                    self._deep_review_ledger=record_evidence(PROJECT_DIR,key,cues,evidence,getattr(self,'_deep_review_ledger',None))
                staged=mixed is not None and 'content' in mixed.groups and self._video_recovery_current(source,identity,state)
                summary=(f"{stats['groups']} nhóm · dùng lại {stats['cached']} · ASR {stats['inferred']} · đối chứng {stats.get('confirmation_windows',0)} · ASR độc lập {stats.get('independent_calls',0)} · PCM bằng 0 {stats['silent']} · " if stats else '')
                if stats.get('independent_warning'):summary+=stats['independent_warning']+' · '
                if selected_ids is not None:
                    if accepted is True:self.video_status.setText(summary+self.video_status.text())
                elif accepted is True:
                    self.video_status.setText(summary+f'Đối chứng: {sum(v=="addition" for v in evidence.values())} nghi thiếu từ · {sum(v=="change" for v in evidence.values())} khác nội dung · {sum(v=="unknown" for v in evidence.values())} chưa đủ bằng chứng. Mở Hoàn thiện phụ đề để xem lại.')
                    # The callback itself executes while the ticket is finalizing.
                    # Only the NEXT stage waits until the worker is released.
                    if on_complete is not None:self._subtitle_completion_pending=on_complete
                return publication_receipt(regions,evidence,accepted=accepted is True,mixed=staged)
            def done(results):
                return review_result(results)
            self.enqueue(recognize_cue_regions,source,regions,lang,model,self.video_asr_beam.value(),self.video_asr_glossary.text(),PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None,context_bounds=plan.get('bounds') or context_windows(cues,regions),skip_exact_silence=True,original_texts={i:cues[i].text for i,_,_ in regions},success=done,review_stats=stats,risk_ids={i for i,_,_ in regions if plan.get('reasons',{}).get(i)},**independent_review_options(self))
        except Exception as exc: QMessageBox.warning(self,'Kiểm chứng ưu tiên',str(exc))

    def _video_completion_content(self):
        self._video_recognize_region(all_rows=True)







    def _video_ai_text_review(self):
        from .subtitle_context_review import managed_review
        from .subtitle_review_apply import PRESETS
        try:
            source, identity, state, cues = self._video_recovery_context()
            if not cues: raise ValueError('Chưa có phụ đề nguyên ngữ.')
            mode, ok = QInputDialog.getItem(self, 'AI kiểm chứng văn bản',
                'Chọn chế độ. Chỉ kiểm tra văn bản, không xác nhận âm thanh. Xác nhận đây là phụ đề nguyên ngữ.', list(PRESETS), 1, False)
            if not ok: return
            budget, size = PRESETS[mode]
            self.enqueue(managed_review, cues, budget=budget, batch_size=size,
                checkpoint=PROJECT_DIR/'subtitle_ai_checkpoint.sqlite3' if self.video_ai_review_resume.isChecked() else None,
                namespace=str(source),
                language=self.video_source_lang.text().strip() or 'auto',
                success=lambda report: self._video_ai_text_review_done(report, source, identity, state, cues))
        except Exception as exc: QMessageBox.warning(self, 'AI kiểm chứng', str(exc))

    @committed_edit
    def _video_ai_text_review_done(self, report, source, identity, state, cues):
        from .subtitle_review_apply import plan_approved
        if not self._video_recovery_current(source, identity, state):
            self.video_status.setText('Nguồn hoặc phụ đề đã đổi; bỏ kết quả AI.'); return
        suggestions = report['suggestions']
        locked = self._video_locked_speaker_rows(cues, source)
        candidates = dict(plan_approved(cues, suggestions, [x['id'] for x in suggestions], locked))
        dialog = QDialog(self); dialog.setWindowTitle('Duyệt đề xuất AI (nghe lại trước khi áp dụng)'); dialog.resize(900, 480)
        layout = QVBoxLayout(dialog)
        note = QLabel(f"Đã kiểm tra {report['reviewed']}/{report['eligible']} câu nghi vấn · còn {report['unreviewed']} · {report['calls']} lượt AI mới · {report.get('restored_batches',0)} nhóm khôi phục" + (' · lỗi checkpoint' if report.get('checkpoint_errors') else '') + (f' · {report["invalid_batches"]} nhóm phản hồi chưa hợp lệ' if report.get('invalid_batches') else '') + (' · AI lỗi, kết quả một phần' if report['failed'] else ''))
        note.setWordWrap(True); layout.addWidget(note)
        def export_audit():
            path, _ = QFileDialog.getSaveFileName(dialog, 'Lưu kết quả nghiệm thu AI', 'ai_text_review_done.json', 'JSON (*.json)')
            if path:
                try:
                    from .emotional_dubbing import atomic_json
                    atomic_json(path, report)
                except Exception as exc: QMessageBox.warning(dialog, 'Lưu kết quả AI', str(exc))
        audit_btn = QPushButton('Lưu kết quả nghiệm thu JSON'); audit_btn.clicked.connect(export_audit); layout.addWidget(audit_btn)
        table = QTableWidget(0, 5, dialog); table.setHorizontalHeaderLabels(['Áp dụng','Câu','Gốc','Đề xuất','Lý do'])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for item in suggestions:
            i = item['id']; row = i-1
            if row not in candidates: continue
            r = table.rowCount(); table.insertRow(r)
            check = QTableWidgetItem(); check.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable); check.setCheckState(Qt.Unchecked); check.setData(Qt.UserRole, i)
            table.setItem(r,0,check)
            for col, val in enumerate((str(i), cues[row].text, candidates[row], item['reason']),1): table.setItem(r,col,QTableWidgetItem(val))
        layout.addWidget(table); table.resizeRowsToContents()
        selection=QHBoxLayout(); layout.addLayout(selection)
        for label,value in [('Chọn toàn bộ',Qt.Checked),('Bỏ chọn toàn bộ',Qt.Unchecked)]:
            button=QPushButton(label); button.clicked.connect(lambda checked=False,v=value:[table.item(r,0).setCheckState(v) for r in range(table.rowCount())]); selection.addWidget(button)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); buttons.button(QDialogButtonBox.Ok).setText('Áp dụng câu đã chọn'); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
        if dialog.exec() != QDialog.Accepted or not self._video_recovery_current(source, identity, state): return
        approved = [table.item(r,0).data(Qt.UserRole) for r in range(table.rowCount()) if table.item(r,0).checkState()==Qt.Checked]
        edits = plan_approved(cues, suggestions, approved, self._video_locked_speaker_rows(cues, source))
        for row, text in edits: self.video_cues.item(row,2).setText(text)
        if edits:
            self._timeline_refresh(); self._video_refresh_caption_at(self.video_player.position()); self._video_autosave_session()
        self.video_status.setText(f'AI: đã sửa {len(edits)} câu · giữ timecode · còn {report["unreviewed"]} câu nghi vấn chưa kiểm tra.')

    def _video_recognize_region(self, _checked=False, *, all_rows=False, point_row=None):
        from .region_asr import recognize_cue_regions
        from .independent_content import independent_review_options
        from .cue_review_context import context_windows
        from .media_integrity import source_signature
        from .chinese_asr import MODELS
        try:
            source=str(Path(self.video_source.text().strip()).resolve())
            cues=self._video_collect_cues()
            if point_row is not None:
                selected=[point_row]
            else:
                selected=list(range(len(cues))) if all_rows else sorted({i.row() for i in self.video_cues.selectionModel().selectedRows()})
            if not selected: raise ValueError('Chọn câu phụ đề nguyên ngữ.')
            if self.pro_timeline.canvas.locked or self._queue_active or self.queue: raise ValueError('Mở khóa Timeline và chờ hàng đợi.')
            if getattr(self,'_alignment_translation_link',None) is not None: raise ValueError('Không nhận dạng lại trên bản dịch đã liên kết.')
            locked=self._video_locked_speaker_rows(cues,source)
            from .review_session import plan_session
            # Manual recheck intentionally includes prior matches.
            session=plan_session(cues,None,self._video_project_duration(),locked,{},selected,confirmation=True)
            regions=session['regions']
            excluded=session['excluded']
            stats={}
            if not regions: raise ValueError('Không có câu đủ điều kiện: kiểm tra timecode, câu khóa và karaoke.')
            model=self.video_asr_model.currentData(); lang=self.video_source_lang.text().strip() or 'auto'
            if model in MODELS or lang=='auto': raise ValueError('Chọn Whisper và ngôn ngữ nguyên ngữ cụ thể.')
            identity=source_signature(source); state=self._subtitle_table_state()
            key=self._video_deep_review_key(source,identity,state)
            origin=f'Điểm phát nằm trong câu {point_row+1}. ' if point_row is not None else ''
            if QMessageBox.question(self,'Kiểm chứng nguyên ngữ',origin+f'{len(regions)} câu đủ điều kiện / {len(selected)} đã chọn. {excluded} câu bị khóa, karaoke hoặc chưa đạt điều kiện thời gian. Số nhóm: {len(session["groups"])}.\nGiữ nguyên vai và timecode; nếu sửa nội dung cần kiểm tra lại lồng tiếng. Xác nhận phụ đề chưa dịch?')!=QMessageBox.Yes: return
            if not self._video_recovery_current(source,identity,state) or self._video_deep_review_key(source,identity,state)!=key: return
            def done(results):
                from .subtitle_deep_review import evidence_results,publication_receipt
                if not self._video_recovery_current(source,identity,state) or self._video_deep_review_key(source,identity,state)!=key:
                    return publication_receipt(regions,stale=True)
                from .subtitle_evidence_store import record_evidence
                if self._video_locked_speaker_rows(cues,source)!=locked:return publication_receipt(regions,stale=True)
                results=list(results)
                evidence=evidence_results(cues,regions,results)
                if len(evidence)!=len(regions):
                    self.video_status.setText('Thiếu kết quả. Giữ nguyên phụ đề.')
                    return publication_receipt(regions,evidence)
                accepted=self._video_recognize_regions_done(results,source,identity,state,cues,evidence_kinds=evidence,review_details=stats.get("unresolved_rows",{}),**({"independent_hints":stats["independent_hints"]} if stats.get("independent_hints") else {}))
                # A dismissed or staged proposal must remain eligible for review.
                if accepted:
                    self._deep_review_ledger=record_evidence(PROJECT_DIR,key,cues,evidence,getattr(self,'_deep_review_ledger',None))
                if accepted is True and stats:
                    self.video_status.setText((stats.get('independent_warning','')+' · ' if stats.get('independent_warning') else '')+f"{stats['groups']} nhóm · dùng lại {stats['cached']} · ASR {stats['inferred']} · đối chứng {stats.get('confirmation_windows',0)} · ASR độc lập {stats.get('independent_calls',0)} · PCM bằng 0 {stats['silent']} · "+self.video_status.text())
                mixed=getattr(self,'_mixed_subtitle_review',None)
                staged=mixed is not None and 'content' in mixed.groups and self._video_recovery_current(source,identity,state)
                return publication_receipt(regions,evidence,accepted=accepted is True,mixed=staged)
            self.enqueue(recognize_cue_regions,source,regions,lang,model,self.video_asr_beam.value(),self.video_asr_glossary.text(),PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None,
                         context_bounds=session["bounds"],review_stats=stats,skip_exact_silence=True,original_texts={i:cues[i].text for i,_,_ in regions},success=done,**independent_review_options(self))
        except Exception as exc: QMessageBox.warning(self,'Nhận dạng lại',str(exc))

    @committed_edit
    def _video_recognize_regions_done(self,results,source,identity,state,cues,*,evidence_kinds=None,review_details=None,independent_hints=None):
        def unchanged():
            return (source==getattr(self,'_video_loaded_path',None) and not self.pro_timeline.canvas.locked and self._video_result_source_matches(source,identity)
                    and self._subtitle_table_state()==state and getattr(self,'_alignment_translation_link',None) is None)
        if not unchanged(): return
        from dataclasses import replace
        from .speaker_director_pro import cue_keys
        approved=[]
        locked=self._video_locked_speaker_rows(cues,source)
        results=list(results)
        seen=set()
        # The validation loop never yields to Qt. Compare the full snapshot
        # at transaction boundaries rather than serializing the table per row.
        for row,text in results:
            if not isinstance(row,int) or not 0<=row<len(cues) or row in seen or not isinstance(text,str):
                self.video_status.setText('Kết quả kiểm chứng không hợp lệ; không thay đổi phụ đề.'); return
            seen.add(row)
        candidates=[]
        for row,text in results:
            if not text.strip() or text.strip()==cues[row].text.strip(): continue
            if row in locked or cues[row].karaoke or '\\k' in cues[row].text.lower(): continue
            candidates.append((row,text))
        if not candidates and getattr(self,'_mixed_subtitle_review',None) is not None:
            if self._video_stage_mixed('content',[],[],source,identity,state,cues): return
        if candidates or review_details:
            from .review_workspace import ReviewRow
            from .review_workspace_dialog import SubtitleReviewWorkspace
            rows=[]
            for row,text in candidates:
                cue=cues[row]
                kind=(evidence_kinds or {}).get(row)
                tag={'addition':'Nghi thiếu từ','change':'Khác nội dung','match':'Khác trình bày'}.get(kind,'Cần nghe đối chứng')
                rows.append(ReviewRow(cue.start_ms,cue.end_ms,cue.text,text,tag))
            if getattr(self,'_mixed_subtitle_review',None) is not None and self._video_stage_mixed('content',candidates,rows,source,identity,state,cues): return
            from .subtitle_deep_review import listening_rows
            from .review_alternatives import lookup
            hints=lookup(getattr(self,'_review_alternatives',None),identity,cues)
            rows.extend(listening_rows(cues,review_details,locked,{**(hints or {}),**(independent_hints or {})}))
            if not rows:return
            self.video_player.pause()
            dialog=SubtitleReviewWorkspace(self,source,rows,title='Duyệt nội dung nguyên ngữ',apply_label='Áp dụng')
            try:
                if dialog.exec()!=QDialog.Accepted and candidates: return
                approved=[candidates[i] for i in dialog.selected() if i<len(candidates)]
            finally: dialog.deleteLater()
        if not unchanged() or self._video_locked_speaker_rows(cues,source)!=locked: return
        expected=list(cues)
        for row,text in approved: expected[row]=replace(cues[row],text=text)
        # Content participates in speaker lock identity. Never create a duplicate
        # that would invalidate a protected row or resurrect a previous lock.
        if self._video_locked_speaker_rows(expected,source)!=locked:
            self.video_status.setText('Thay đổi có thể ảnh hưởng khóa vai; không áp dụng.'); return
        from collections import Counter
        old_keys=Counter(cue_keys(cues)); new_keys=Counter(cue_keys(expected))
        if any(count>1 and count>old_keys[key] for key,count in new_keys.items()):
            self.video_status.setText('Đề xuất tạo câu trùng timecode và nội dung; không áp dụng.'); return
        if approved:
            table=self.video_cues
            cells=[(table.item(row,2),text) for row,text in approved]
            if any(item is None for item,_ in cells): return
            from .subtitle_transaction import subtitle_transaction, plan_mixed
            try:
                plan_mixed(cues,content=approved,locked=locked)
                with subtitle_transaction(self):
                    blocked=table.blockSignals(True)
                    try:
                        for item,text in cells: item.setText(text)
                        self._invalidate_caption_index()
                        if self._video_collect_cues()!=expected: raise ValueError('Kết quả không khớp dự kiến.')
                    finally:
                        table.blockSignals(blocked)
                    self._timeline_refresh(); self._video_refresh_caption_at(self.video_player.position()); self._video_autosave_session(strict=True)
            except Exception as exc:
                QMessageBox.warning(self,'Kiểm chứng nội dung',str(exc)); return
        empty=sum(not text.strip() for _,text in results)
        same=sum(bool(text.strip()) and text.strip()==cues[row].text.strip() for row,text in results)
        self.video_status.setText(f'Đã sửa {len(approved)}/{len(results)} câu · {same} trùng nội dung · {empty} chưa đủ bằng chứng. Giữ vai và timecode.' + (' Kiểm tra lại track lồng tiếng nếu đã tạo.' if approved else ''))

        return True

    def _video_split_speakers(self):
        from .speaker_alignment import analyze_review, continuation_scope
        from .media_integrity import source_signature
        from .chinese_asr import MODELS
        try:
            source=str(Path(self.video_source.text().strip()).resolve())
            cues=self._video_collect_cues()
            if not cues or not Path(source).is_file(): raise ValueError('Cần video và phụ đề nguyên ngữ.')
            if self.pro_timeline.canvas.locked or self._queue_active or self.queue:
                raise ValueError('Mở khóa timeline và chờ hàng đợi hoàn tất.')
            if getattr(self,'_alignment_translation_link',None) is not None:
                raise ValueError('Không tách trên bản dịch đã liên kết. Hãy thực hiện trước bước dịch.')
            model=self.video_asr_model.currentData()
            if model in MODELS: raise ValueError('Chọn model Whisper để lấy timestamp từng từ.')
            if self.video_speaker_engine.currentData()!='sherpa_onnx': raise ValueError('Chọn Sherpa-ONNX để phân vai.')
            locked=self._video_locked_speaker_rows(cues,source)
            identity=source_signature(source)
            state=self._subtitle_table_state()
            selected=sorted({i.row() for i in self.video_cues.selectionModel().selectedRows()})
            language=self.video_source_lang.text().strip() or 'auto'
            if language=='auto': raise ValueError('Chọn ngôn ngữ nguồn cụ thể để kiểm chứng vùng.')
            beam=self.video_asr_beam.value(); sensitivity=self.video_asr_sensitivity.currentData(); count=self.video_speaker_count.value()
            split_clusters=(count == 0 and self.video_split_clusters.isChecked()) if hasattr(self, "video_split_clusters") else None
            key=(identity,state,tuple(sorted(locked)),language,model,beam,sensitivity,count,self.video_asr_resume.isChecked(),split_clusters)
            resume=continuation_scope(getattr(self,'_speaker_review_continuation',None),key) if not selected else None
            scope=selected or resume or None
            message=f'Kiểm tra {len(scope) if scope is not None else len(cues)} câu. Dùng timestamp hợp lệ trước; nhận dạng bổ sung tối đa 32 vùng / 120 giây mỗi lượt. Chỉ tách khi đủ bằng chứng.'
            if resume: message+=' Tiếp tục các vùng chưa tới lượt.'
            if selected: message+=' Câu được chọn có thể được kiểm tra lại dù đã gán vai.'
            if QMessageBox.question(self,'Đồng bộ người nói',message)!=QMessageBox.Yes: return
            self.enqueue(analyze_review,source,cues,locked,language,model,beam,sensitivity,count,'sherpa_onnx',selected=scope,regional=True,adaptive=True,review_assigned=bool(selected),allow_full_fallback=False,checkpoint_dir=PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None,alignment_evidence=getattr(self,"_shared_alignment_evidence",None) if self.video_asr_resume.isChecked() else None,split_clusters=split_clusters,cancel=self.cancel_event,progress=lambda d,t,m:self.progress_signal.emit(d,t,m),success=lambda proposals:self._video_split_speakers_done(proposals,source,cues,locked,identity,state,continuation_key=key if not selected else None))
        except Exception as exc:
            QMessageBox.warning(self,'Đồng bộ người nói',str(exc))

    @committed_edit
    def _video_split_speakers_done(self, proposals, source, cues, locked, identity, state, continuation_key=None):
        def unchanged():
            return (source==getattr(self,'_video_loaded_path',None) and not self.pro_timeline.canvas.locked and self._video_result_source_matches(source,identity)
                    and self._subtitle_table_state()==state and self._video_locked_speaker_rows(cues,source)==locked
                    and getattr(self,'_alignment_translation_link',None) is None)
        if not unchanged():
            self.video_status.setText('Nguồn hoặc phụ đề đã thay đổi; bỏ đề xuất tách câu.'); return
        from .speaker_alignment import SplitReview, review_summary, remap_pending_rows
        summary=review_summary(proposals) if isinstance(proposals,SplitReview) else ''
        if isinstance(proposals,SplitReview):
            if continuation_key is not None:
                self._speaker_review_continuation=(continuation_key,proposals.unattempted_rows) if proposals.unattempted_rows and proposals.asr_used else None
                if self._speaker_review_continuation:
                    self.video_status.setText(f'Còn {len(proposals.unattempted_rows)} vùng chưa tới lượt. Chạy lại khi không chọn dòng để tiếp tục.')
            proposals=proposals.proposals
        if not proposals:
            QMessageBox.information(self,'Đồng bộ người nói',summary or 'Không có câu đủ bằng chứng để tách an toàn.'); return
        dialog=QDialog(self); dialog.setWindowTitle('Duyệt tách câu theo người nói'); dialog.resize(760,480)
        layout=QVBoxLayout(dialog)
        note=QLabel('Chọn câu cần tách. Giữ nguyên nội dung; vai chỉ được giữ khi có mốc khóa đủ bằng chứng.'); note.setWordWrap(True); note.setToolTip(summary); layout.addWidget(note)
        if summary:
            details=QPushButton('Kết quả kiểm tra…'); details.clicked.connect(lambda: QMessageBox.information(dialog,'Kết quả kiểm tra',summary)); layout.addWidget(details)
        table=QTableWidget(len(proposals),3); table.setHorizontalHeaderLabels(['Áp dụng','Câu gốc','Đề xuất theo người nói'])
        table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for i,p in enumerate(proposals):
            check=QTableWidgetItem(str(p.row+1)); check.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable); check.setCheckState(Qt.Unchecked); table.setItem(i,0,check)
            table.setItem(i,1,QTableWidgetItem(cues[p.row].text))
            table.setItem(i,2,QTableWidgetItem(' | '.join(f'{part.speaker or label}: {part.text} [{srt_time(part.start_ms)} – {srt_time(part.end_ms)}]' for label,part in zip(p.speakers,p.parts))))
        table.resizeRowsToContents(); layout.addWidget(table)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); buttons.button(QDialogButtonBox.Ok).setText('Áp dụng câu đã chọn'); buttons.button(QDialogButtonBox.Cancel).setText('Hủy'); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
        if dialog.exec()!=QDialog.Accepted: return
        selected=[p for i,p in enumerate(proposals) if table.item(i,0).checkState()==Qt.Checked]
        if not selected or not unchanged(): return
        snapshot=self._editor_snapshot()
        expected=list(cues)
        for p in sorted(selected,key=lambda p:p.row,reverse=True):
            expected[p.row:p.row+1]=p.parts
        if self._video_locked_speaker_rows(expected,source)!=set(remap_pending_rows(sorted(locked),selected)):
            self.video_status.setText('Tách câu có thể ảnh hưởng khóa vai; không áp dụng.'); return
        table=self.video_cues; blocked=table.blockSignals(True)
        failed=None
        try:
            for p in sorted(selected,key=lambda p:p.row,reverse=True):
                original=[table.item(p.row,col).clone() if table.item(p.row,col) else None for col in range(table.columnCount())]
                table.removeRow(p.row)
                for offset,part in enumerate(p.parts):
                    row=p.row+offset; table.insertRow(row)
                    for col,value in enumerate((srt_time(part.start_ms),srt_time(part.end_ms),part.text,f'{part.x},{part.y}',part.speaker)):
                        item=original[col].clone() if original[col] is not None else QTableWidgetItem()
                        item.setText(value); item.setToolTip('')
                        if col == 0: item.setData(Qt.UserRole + 96, new_id())
                        table.setItem(row,col,item)
                    table.setRowHeight(row,42)
            self._invalidate_caption_index()
            if self._video_collect_cues()!=expected: raise ValueError('Kết quả tách không khớp dự kiến.')
        except Exception as exc:
            failed=exc
        finally:
            table.blockSignals(blocked)
        if failed is not None:
            self._editor_restore(snapshot)
            QMessageBox.warning(self,'Đồng bộ người nói',str(failed)); return
        self._video_refresh_speaker_voices(); self._timeline_refresh(); self._video_refresh_caption_at(self.video_player.position()); self._video_autosave_session()
        self._record_quality('Word speaker split',source,(),{'proposed':len(proposals),'applied':len(selected)},'ASR text and diarization evidence; not measured accuracy')
        remaining=0
        previous=getattr(self,'_speaker_review_continuation',None)
        if continuation_key is not None and previous is not None and previous[0]==continuation_key:
            try:
                pending=remap_pending_rows(previous[1],selected)
                new_cues=self._video_collect_cues()
                # Verify every remaining cue still equals its original before carrying state.
                if not all(new_cues[new]==cues[old] for old,new in zip(previous[1],pending)):
                    raise ValueError('Phụ đề đã thay đổi')
                new_key=(identity,self._subtitle_table_state(),tuple(sorted(self._video_locked_speaker_rows(new_cues,source))),*continuation_key[3:])
                self._speaker_review_continuation=(new_key,pending)
                remaining=len(pending)
            except (ValueError,IndexError):
                self._speaker_review_continuation=None
        resolved=sum(all(part.speaker for part in p.parts) for p in selected)
        self.video_status.setText(f'Đã tách {len(selected)} câu · {resolved} giữ vai theo mốc khóa · {len(selected)-resolved} cần phân vai · Còn {remaining} vùng chưa tới lượt. Có thể hoàn tác; kiểm tra lại lồng tiếng.')

    def _video_align_existing(self, *, on_complete=None, collect_auto=False):
        try:
            from .cue_alignment import valid_source_link
            from .media_integrity import source_signature
            cues=self._video_collect_cues()
            source=str(Path(self.video_source.text()).resolve())
            if not cues or not Path(source).is_file(): raise ValueError('Cần video và phụ đề.')
            if self.pro_timeline.canvas.locked: raise ValueError('Timeline đang khóa.')
            link=getattr(self,'_alignment_translation_link',None)
            original=valid_source_link(link,source,cues)
            msg='Đã có liên kết nguyên ngữ; căn timecode bằng nội dung gốc, giữ bản dịch.' if original is not None else 'Chưa có liên kết nguyên ngữ. Căn theo nội dung đang hiển thị; nếu đây là bản dịch, hãy liên kết phụ đề gốc trước.'
            if not collect_auto and QMessageBox.question(self,'Căn chỉnh timecode',msg+'\nTận dụng timestamp nhận dạng trong phiên nếu hợp lệ và bật tiếp tục; tắt tiếp tục để nhận dạng mới. Duyệt trước khi áp dụng.')!=QMessageBox.Yes: return
            locked=self._video_locked_speaker_rows(cues,source)
            identity=source_signature(source)
            model=self.video_asr_model.currentData()
            from .chinese_asr import MODELS
            if model in MODELS: raise ValueError('Căn theo từ cần chọn một model Whisper đã cài. Paraformer/SenseVoice chỉ có mốc vùng VAD.')
            language=link[4] if original is not None else (self.video_source_lang.text().strip() or 'auto')
            request_scope=(self._video_deep_review_key(source,identity,None),self.video_asr_sensitivity.currentData(),link)
            def review_result(words, cached=None):
                accepted=self._video_alignment_done(words,source,cues,locked,identity,link if original is not None else None,request_scope,cached=cached)
                if on_complete is not None and accepted is True: on_complete()
            def done(words):
                if on_complete is not None: self._subtitle_completion_pending=lambda:review_result(words)
                else: review_result(words)
            if self.video_asr_resume.isChecked() and not self._queue_active and not self.queue:
                from .speech_workspace import validated_timing_spans
                from .acoustic_acceptance import timing_snapshot
                from .timing_review_cache import restore_review
                duration=self._video_project_duration()
                stamp=getattr(self,'_speech_map_stamp',None) or {}
                spans=validated_timing_spans(stamp,source,duration)
                key=timing_snapshot(request_scope[0],cues,locked,spans,request_scope[1],request_scope[2])
                cached=restore_review(PROJECT_DIR,key,cues,locked,duration)
                if cached is not None:
                    review_result(None,cached)
                    return
            self.enqueue(transcribe_video,source,language,model,self.video_asr_beam.value(),self.video_asr_sensitivity.currentData(),return_words=True,
                         checkpoint_dir=PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None,
                         alignment_evidence=getattr(self,'_shared_alignment_evidence',None) if self.video_asr_resume.isChecked() else None,
                         success=done)
        except Exception as exc:
            QMessageBox.warning(self,'Căn chỉnh timecode',str(exc))

    @committed_edit
    def _video_alignment_done(self, words, source, cues, locked, identity, link=None, request_scope=None, cached=None):
        from .cue_alignment import propose_speech_alignment, validate_selection, valid_source_link, update_source_link
        from .media_integrity import source_unchanged
        try:
            def unchanged():
                return (not self.pro_timeline.canvas.locked and str(Path(self.video_source.text()).resolve())==source
                        and source_unchanged(source,identity) and self._video_collect_cues()==cues
                        and self._video_locked_speaker_rows(cues,source)==locked
                        and (link is None or getattr(self,'_alignment_translation_link',None)==link)
                        and (request_scope is None or request_scope==(self._video_deep_review_key(source,identity,None),self.video_asr_sensitivity.currentData(),getattr(self,'_alignment_translation_link',None))))
            if not unchanged():
                self.video_status.setText('Nguồn, phụ đề hoặc trạng thái khóa đã đổi; bỏ đề xuất cũ.'); return
            original=valid_source_link(link,source,cues)
            from .speech_workspace import validated_timing_spans
            duration = self._video_project_duration()
            speech_spans = validated_timing_spans(getattr(self,'_speech_map_stamp',None),source,duration)
            from time import perf_counter
            from .acoustic_acceptance import timing_snapshot, timing_evidence
            if cached is not None:
                proposals,timing_metrics,self._completion_timing_evidence=cached
                if request_scope is None or self._completion_timing_evidence['key']!=timing_snapshot(request_scope[0],cues,locked,speech_spans,request_scope[1],request_scope[2]):
                    self.video_status.setText('Bằng chứng timecode đã thay đổi; hãy tạo lại đề xuất.'); return
                self.video_status.setText('Đã khôi phục đề xuất timecode; không chạy lại ASR.')
                validate_selection(cues,proposals,locked,duration)
            else:
                started=perf_counter()
                proposals, timing_metrics=propose_speech_alignment(original if original is not None else cues,words,set(locked) | {i for i,c in enumerate(cues) if c.karaoke},duration_ms=duration,speech_spans=speech_spans or ())
                if request_scope is not None:
                    timing_key=timing_snapshot(request_scope[0],cues,locked,speech_spans,request_scope[1],request_scope[2])
                    self._completion_timing_evidence=timing_evidence(timing_key,proposals,timing_metrics,perf_counter()-started)
                    if self._completion_timing_evidence is not None and speech_spans is not None:
                        from .subtitle_completion import completion_status
                        from .boundary_sync import boundary_summary
                        boundary=boundary_summary(completion_status(speech_spans,cues)['gaps'],cues,proposals,timing_metrics,words)
                        if boundary is not None:
                            self._completion_timing_evidence['boundary']=boundary
                    from .completion_checkpoint import save_timing
                    save_timing(PROJECT_DIR,timing_key,self._completion_timing_evidence)
                    from .timing_review_cache import save_review
                    save_review(PROJECT_DIR,timing_key,cues,locked,duration,proposals,timing_metrics,self._completion_timing_evidence)
            if not proposals:
                if getattr(self,'_mixed_subtitle_review',None) is not None and link is None:
                    if self._video_stage_mixed('timing',[],[],source,identity,self._subtitle_table_state(),cues): return
                self._record_quality('Subtitle speech alignment',source,(),{'proposed':0,'selected':0,'changed':0,**timing_metrics},'ASR word timing evidence (exact or bounded near match); not acoustic certification')
                self.video_status.setText('Căn chỉnh: 0 câu đủ bằng chứng để thay đổi.')
                QMessageBox.information(self,'Căn chỉnh','Không có đề xuất an toàn. Giữ nguyên phụ đề. '+f"Không đủ bằng chứng: {timing_metrics['no_evidence']} · Mơ hồ: {timing_metrics['ambiguous']} · Xung đột: {timing_metrics['conflict']} · Đã gần đúng: {timing_metrics['unchanged']} · Bảo vệ: {timing_metrics['protected']}. "+' '+('' if original is not None else 'Nếu là bản dịch, hãy liên kết phụ đề gốc.'))
                return True
            if getattr(self,'_mixed_subtitle_review',None) is not None and link is None:
                from .mixed_review import timing_views
                if self._video_stage_mixed('timing',proposals,timing_views(cues,proposals),source,identity,self._subtitle_table_state(),cues): return
            from .alignment_review import AlignmentReview
            self.video_player.pause()
            review = AlignmentReview(self, source, cues, proposals, linked=original is not None, timing_metrics=timing_metrics)
            try:
                if review.exec() != QDialog.Accepted:
                    return
                selected = review.selected()
            finally:
                review.deleteLater()
            if not unchanged():
                self.video_status.setText('Nguồn hoặc phụ đề đã đổi. Hãy tạo lại đề xuất.')
                return
            if request_scope is not None:
                current_stamp=getattr(self,'_speech_map_stamp',None) or {}
                current_spans=validated_timing_spans(current_stamp,source,self._video_project_duration())
                if current_spans!=speech_spans:
                    self.video_status.setText('Bản đồ âm thanh đã đổi; hãy tạo lại đề xuất.'); return
            validate_selection(cues,selected,locked,self._video_project_duration())
            from .subtitle_transaction import subtitle_transaction, plan_mixed
            plan_mixed(cues,timing=selected,locked=locked,duration_ms=self._video_project_duration())
            from dataclasses import replace
            expected=list(cues)
            for p in selected: expected[p.row]=replace(cues[p.row],start_ms=p.start_ms,end_ms=p.end_ms)
            table=self.video_cues
            with subtitle_transaction(self):
                blocked=table.blockSignals(True)
                try:
                    for p in selected:
                        table.item(p.row,0).setText(srt_time(p.start_ms))
                        table.item(p.row,1).setText(srt_time(p.end_ms))
                finally:
                    table.blockSignals(blocked)
                self._invalidate_caption_index()
                updated=self._video_collect_cues()
                if updated!=expected: raise ValueError('Kết quả timecode không khớp dự kiến.')
                changed=sum((a.start_ms,a.end_ms)!=(b.start_ms,b.end_ms) for a,b in zip(cues,updated))
                refreshed=update_source_link(link,source,cues,updated)
                if refreshed: self._alignment_translation_link=refreshed
                self._video_select_cue()
                self._timeline_refresh()
                self._video_refresh_caption_at(self.video_player.position())
                self._video_autosave_session()
            self._record_quality('Subtitle speech alignment',source,(),{'proposed':len(proposals),'selected':len(selected),'changed':changed,'used_original_link':original is not None,**timing_metrics},'ASR word timing evidence (exact or bounded near match); not acoustic certification')
            self.video_status.setText(f'Căn chỉnh: đã áp dụng {changed}/{len(proposals)} đề xuất; có thể hoàn tác.')
            QMessageBox.information(self,'Căn chỉnh',f'Đã thay đổi thực tế {changed}/{len(proposals)} câu. Nội dung bản dịch giữ nguyên.')
            return True
        except Exception as exc:
            QMessageBox.warning(self,'Căn chỉnh timecode',str(exc))

    def _record_quality(self, task, source, issues=(), metrics=None, scope='rule-based'):
        from .quality_center import record
        try:
            record(PROJECT_DIR/'quality_reports', task, source, issues, metrics, scope=scope)
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning('Quality report not saved: %s', exc)

    def _quality_center_dialog(self):
        from .quality_center import recent
        dialog = QDialog(self); dialog.setWindowTitle('Trung tâm báo cáo chất lượng')
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel('Báo cáo cục bộ · Không thay thế nghiệm thu model thật'))
        only = QCheckBox('Chỉ nguồn video hiện tại'); layout.addWidget(only)
        status = QComboBox(); status.addItem('Tất cả trạng thái', '')
        for label, value in [('Cần xem lại','review'),('Không có cảnh báo','no_flags'),('Tác vụ hoàn tất','completed'),('Tác vụ thất bại','failed'),('Đã hủy','cancelled'),('Bị chặn','blocked')]: status.addItem(label,value)
        layout.addWidget(status)
        listing = QListWidget(); layout.addWidget(listing)
        details = QTextEdit(); details.setReadOnly(True); layout.addWidget(details)
        def refresh(*_):
            listing.clear(); details.clear()
            source = self.video_source.text().strip() if only.isChecked() else None
            for r in recent(PROJECT_DIR/'quality_reports', source, status=status.currentData()):
                item = QListWidgetItem(f"[{r['status']}] {r['created'][:19]} UTC · {r['task']} · {r['source_name']} · {len(r['issues'])} cảnh báo/thông tin")
                item.setData(Qt.UserRole, r); listing.addItem(item)
            if listing.count(): listing.setCurrentRow(0)
        def show(item, *_):
            if item is None: details.clear(); return
            import json
            details.setPlainText(json.dumps(item.data(Qt.UserRole), ensure_ascii=False, indent=2))
        listing.currentItemChanged.connect(show); only.toggled.connect(refresh); status.currentIndexChanged.connect(refresh)
        reload_btn = QPushButton('Làm mới'); reload_btn.clicked.connect(refresh); layout.addWidget(reload_btn)
        refresh(); dialog.resize(760,560); dialog.exec()

    def _video_audit_subtitles(self):
        """Report time overlaps and reading-speed problems without modifying cues."""
        try:
            cues = self._video_collect_cues()
            if not cues:
                self._quality_center_dialog()
                return
            from .production_audit import audit
            metrics = audit(cues, self._video_project_duration() or None)
            issues = metrics.pop('issues')
            self._record_quality('Subtitle audit', self.video_source.text(), issues, metrics)
            dialog = QDialog(self); dialog.setWindowTitle('Kiểm tra & sửa lỗi phụ đề')
            layout = QVBoxLayout(dialog)
            overview = QLabel(f'{len(cues)} câu · {metrics["short_under_1s"]} dưới 1 giây · {metrics["one_two_chars"]} có 1–2 ký tự\n'
                              f'{metrics["internal_gaps_2s"]} khoảng trống ≥ 2 giây · {len(issues)} cảnh báo/thông tin.\n'
                              'Khoảng trống chưa chứng minh thiếu lời nói. Chọn dòng để nghe kiểm tra.')
            overview.setWordWrap(True); layout.addWidget(overview)
            if not issues:
                layout.addWidget(QLabel('Chưa phát hiện bất thường theo quy tắc cấu trúc.'))
            listing = QListWidget(); layout.addWidget(listing)
            for row, severity, message in issues:
                item = QListWidgetItem(f'Dòng {row} [{severity}]: {message}')
                item.setData(Qt.UserRole, row-1); listing.addItem(item)
            def jump():
                item = listing.currentItem()
                if item is None: return
                row = item.data(Qt.UserRole)
                if 0 <= row < self.video_cues.rowCount():
                    self.video_cues.selectRow(row)
                    self.video_cues.scrollToItem(self.video_cues.item(row, 2))
                    self._video_seek_to(cues[row].start_ms)
                dialog.accept()
            buttons = QHBoxLayout()
            go = QPushButton('Đi tới câu'); go.setEnabled(bool(issues)); go.clicked.connect(jump); buttons.addWidget(go)
            open_history = False
            def show_history():
                nonlocal open_history
                open_history = True
                dialog.accept()
            history = QPushButton('Lịch sử báo cáo'); history.clicked.connect(show_history); buttons.addWidget(history)
            from .subtitle_repair import plan_repairs
            source = self.video_source.text().strip()
            repairs = plan_repairs(cues,self._video_locked_speaker_rows(cues,source),duration_ms=self._video_project_duration())
            repair_requested = False
            def request_repair():
                nonlocal repair_requested
                repair_requested = True
                dialog.accept()
            repair = QPushButton(f'Sửa lỗi cấu trúc ({len(repairs)})')
            repair.setEnabled(bool(repairs) and not self.pro_timeline.canvas.locked and not self._queue_active and not self.queue)
            repair.clicked.connect(request_repair); buttons.addWidget(repair)
            close = QPushButton('Đóng'); close.clicked.connect(dialog.accept); buttons.addWidget(close)
            layout.addLayout(buttons)
            listing.itemDoubleClicked.connect(lambda *_: jump())
            listing.setCurrentRow(0); dialog.resize(650,400); dialog.exec()
            if repair_requested:
                self._video_repair_small_overlaps(include_bounds=True)
            elif open_history:
                self._quality_center_dialog()
        except Exception as exc:
            QMessageBox.warning(self, 'Kiểm tra phụ đề', str(exc))

    def _gemini_quota_settings(self):
        import os
        from .gemini_quota import limit
        values = {}
        for name, default in [('RPM',7), ('TPM',0), ('RPD',0)]:
            value, ok = QInputDialog.getInt(self, 'Hạn mức Gemini', name + ' (0 = không giới hạn cục bộ)', limit(name,default), 0, 100000000)
            if not ok: return
            values[name] = value
        for name, value in values.items():
            os.environ['VNVOICE_GEMINI_'+name] = str(value)
        self.video_translate_diagnostic.setText('Đã áp dụng hạn mức cục bộ cho phiên này.')

    def _gemini_usage_summary(self):
        from .gemini_quota import summary
        key = self._effective_gemini_key()
        if not key: return
        try:
            calls, inp, out, thinking, total = summary(key, self.video_gemini_model.currentText().strip())
            QMessageBox.information(self, 'Thống kê Gemini', f'Yêu cầu: {calls}\nInput (gồm ước tính): {inp}\nOutput: {out}\nThinking: {thinking}\nTổng token API báo: {total}')
        except Exception as exc:
            QMessageBox.warning(self, 'Thống kê Gemini', str(exc))

    def _discover_gemini_models(self):
        from .gemini_adaptive import discover_models
        key = self._effective_gemini_key()
        if not key:
            QMessageBox.warning(self, 'Gemini', 'Chưa nhập API key')
            return
        def done(models):
            current = self.video_gemini_model.currentText()
            self.video_gemini_model.clear()
            for item in models:
                self.video_gemini_model.addItem(item['name'])
                self.video_gemini_model.setItemData(self.video_gemini_model.count()-1, f"Input: {item['input']} · Output: {item['output']}", Qt.ToolTipRole)
            self.video_gemini_model.setCurrentText(current)
        self.video_translate_diagnostic.setText("Đang cập nhật model Gemini…")
        def finished(models):
            done(models)
            self.video_translate_diagnostic.setText(f"Đã cập nhật {len(models)} model Gemini")
        self.enqueue(discover_models, key, success=finished,
                     on_error=lambda error: self.video_translate_diagnostic.setText("Cập nhật thất bại · giữ danh sách hiện tại"))

    def _video_translate(self):
        try:
            cues = self._video_collect_cues()
            if not cues: raise ValueError('Chưa có phụ đề để dịch')
            source = self._translation_language_code(self.video_translation_source)
            target = self._translation_language_code(self.video_target_lang)
            if not target: raise ValueError('Hãy nhập mã ngôn ngữ đích, ví dụ vi')
            mode = self.video_translate_mode.currentData()
            local = mode in ('local', 'hymt')
            if mode == 'hymt':
                from .hymt_translation import language_pair
                language_pair(source,target)
            if not local and not self._effective_gemini_key():
                raise ValueError('Chưa nhập Gemini API key.')
            if QMessageBox.question(self, 'Dịch phụ đề',
                'Bản dịch sẽ thay nội dung phụ đề hiện tại. Nên xuất bản gốc trước. Tiếp tục?') != QMessageBox.Yes:
                return
            self.video_status.setText('Đang dịch phụ đề…')
            self.video_ai_status.setText(self.video_status.text())
            from dataclasses import astuple
            source_path = getattr(self, '_video_loaded_path', None)
            from .media_integrity import source_signature
            signature = source_signature(source_path) if source_path else None
            snapshot = tuple(astuple(c) for c in cues)
            dialogue_ids = self._dialogue_ids()
            duration_aware = mode != 'hymt' and self.video_translation_preset.currentData() == "dubbing"
            def apply_translation(result):
                if self._dialogue_ids() != dialogue_ids:
                    self.video_ai_status.setText('Danh sách câu đã thay đổi; không áp dụng bản dịch cũ.')
                    from .workflow_outcome import receipt
                    return receipt('translation','incomplete','not_applied',total=len(cues),reasons=['stale_request'])
                return self._video_translate_done(result, source_path, snapshot, source, target, {}, signature, duration_aware=duration_aware)
            if mode == 'hymt':
                from .hymt_translation import translate_cues as hymt_translate_cues
                self.enqueue(hymt_translate_cues, cues, source, target,
                             reuse_completed=self.video_translation_reuse.isChecked(), success=apply_translation,
                             on_error=self._video_translate_failed)
                return
            if local:
                from .local_translation import local_translate_cues
                self.enqueue(local_translate_cues, cues, source, target,
                             self.video_translation_preset.currentData(), self.video_translation_prompt.toPlainText(),
                             reuse_completed=self.video_translation_reuse.isChecked(), success=apply_translation,
                             on_error=self._video_translate_failed)
                return
            self.enqueue(gemini_translate_cues, cues, source, target,
                         self._effective_gemini_key(),
                         self.video_gemini_model.currentText().strip(),
                         self.video_translation_preset.currentData(),
                         self.video_translation_prompt.toPlainText(),
                         80 if self.video_translation_strategy.currentData() == "batch" else 0,
                         strategy=self.video_translation_strategy.currentData(),
                         reuse_completed=self.video_translation_reuse.isChecked(),
                         success=apply_translation, on_error=self._video_translate_failed)
        except Exception as exc:
            QMessageBox.warning(self, 'Dịch phụ đề', str(exc))

    def _video_web_translation_export(self):
        from .smart_translation import export_bundle, write_export_bundle
        from .subtitle_ai import GEMINI_PRESETS
        from .video_tools import write_ass
        try:
            cues = self._video_collect_cues()
            if not cues: raise ValueError('Chưa có phụ đề để dịch')
            source = self._translation_language_code(self.video_translation_source)
            target = self._translation_language_code(self.video_target_lang)
            if not target: raise ValueError('Chưa chọn ngôn ngữ đích')
            style = GEMINI_PRESETS.get(self.video_translation_preset.currentData(), GEMINI_PRESETS['film'])
            bundle = export_bundle(cues, source, target, style, self.video_translation_prompt.toPlainText(), dubbing=self.video_translation_preset.currentData() == "dubbing")
            path, selected = QFileDialog.getSaveFileName(self, 'Xuất phụ đề để dịch trên Gemini Web', 'gemini_source.json', 'JSON có ID (*.json);;ASS (*.ass)')
            if not path: return
            if Path(path).suffix.lower() == '.ass' or (not Path(path).suffix and selected.startswith('ASS')):
                if not Path(path).suffix: path += '.ass'
                write_ass(cues, path, **self._video_style())
                from .contextual_translation import instructions
                prompt = f'Dịch phụ đề ASS đính kèm từ {source} sang {target}. {style} {self.video_translation_prompt.toPlainText()} Chỉ thay lời thoại; giữ nguyên số dòng Dialogue, mọi Start/End và định dạng. Trả file ASS đầy đủ, không lược bỏ. {instructions(self.video_translation_preset.currentData() == "dubbing")}'
            else:
                if not Path(path).suffix: path += '.json'
                if Path(path).suffix.lower() != '.json': raise ValueError('Chọn phần mở rộng JSON hoặc ASS.')
                write_export_bundle(path, bundle)
                prompt = bundle['instructions'] + ' Đọc toàn bộ file JSON đính kèm và trả file JSON kết quả hoàn chỉnh.'
            QApplication.clipboard().setText(prompt)
            self.video_translate_diagnostic.setText('Đã xuất file và sao chép prompt. Mở Gemini Web, đính kèm file, dán prompt rồi tải bản dịch.')
        except Exception as exc:
            QMessageBox.warning(self, 'Xuất cho Gemini Web', str(exc))

    def _video_web_translation_import(self):
        from .smart_translation import import_bundle, import_timed
        from .video_tools import read_subtitles
        from .media_integrity import source_signature
        from dataclasses import astuple
        try:
            cues = self._video_collect_cues()
            if not cues: raise ValueError('Nạp phụ đề gốc trước khi nhập bản dịch.')
            path, _ = QFileDialog.getOpenFileName(self, 'Nhập bản dịch Gemini Web', '', 'Bản dịch (*.json *.ass *.ssa *.srt)')
            if not path: return
            ext = Path(path).suffix.lower()
            if ext == '.json':
                result = import_bundle(cues, Path(path).read_text(encoding='utf-8-sig'))
            else:
                result = import_timed(cues, read_subtitles(path), ass=ext in ('.ass','.ssa'))
            source_path = getattr(self, '_video_loaded_path', None)
            signature = source_signature(source_path) if source_path else None
            snapshot = tuple(astuple(c) for c in cues)
            source = self._translation_language_code(self.video_translation_source)
            target = self._translation_language_code(self.video_target_lang)
            if QMessageBox.question(self, 'Nhập bản dịch', f'Đã đối chiếu đủ {len(result)} dòng. Hãy xác nhận đúng ngôn ngữ và nội dung; chỉ thay văn bản phụ đề?') != QMessageBox.Yes: return
            self._video_translate_done(result, source_path, snapshot, source, target, {}, signature, duration_aware=self.video_translation_preset.currentData() == "dubbing")
        except Exception as exc:
            QMessageBox.warning(self, 'Nhập bản dịch Web', str(exc))

    def _video_translate_failed(self, error):
        self.video_status.setText("Dịch gián đoạn · có thể chạy lại (khôi phục nếu có checkpoint hợp lệ)")
        self.video_ai_status.setText(self.video_status.text())
        self.video_translate_diagnostic.setText(str(error)[:500])

    def _video_translate_done(self, cues, source_path, snapshot, source_lang="", target_lang="", glossary=None, signature=None, *, duration_aware=False):
        from .workflow_outcome import receipt
        def rejected(reason='stale_request'):
            return receipt('translation','incomplete','not_applied',total=len(snapshot),reasons=[reason])
        if signature is not None and not self._video_result_source_matches(source_path, signature):
            self.video_ai_status.setText("Nguồn đã bị thay đổi; không áp dụng bản dịch cũ.")
            return rejected()
        from dataclasses import astuple
        if getattr(self, '_video_loaded_path', None) != source_path:
            self.video_ai_status.setText('Đã bỏ kết quả dịch vì video đã thay đổi.')
            return rejected()
        if tuple(astuple(c) for c in self._video_collect_cues()) != snapshot:
            self.video_ai_status.setText('Phụ đề đã được chỉnh sửa trong lúc dịch; không ghi đè kết quả.')
            return rejected()
        previous_cues = self._video_collect_cues()
        from .cue_alignment import valid_source_link, make_source_link
        old_link=getattr(self,'_alignment_translation_link',None)
        initial_source=valid_source_link(old_link,source_path,previous_cues) if source_path else None
        from .translation_quality import audit_translation
        try:
            issues = audit_translation(previous_cues, cues, source_lang, target_lang, glossary, duration_aware=duration_aware)
        except ValueError as exc:
            self.video_ai_status.setText(str(exc))
            QMessageBox.warning(self, 'Kiểm tra bản dịch', str(exc)); return rejected('invalid_result')
        self._record_quality('Translation', source_path or self.video_source.text(), [(issue['row']+1,'warning',w) for issue in issues for w in issue['warnings']], {'cue_count':len(cues)}, 'structural checks, not semantic accuracy')
        # Only text changes. Keep table items, selected row, roles, positions and bindings.
        skipped_locks = 0
        if source_path and Path(source_path).is_file():
            from .smart_translation import migrated_locks
            from .speaker_director_pro import cue_keys
            try:
                casting = load_casting(source_path, PROJECT_DIR) or {}
                if casting:
                    locks, skipped_locks = migrated_locks(previous_cues, cues, casting.get('locked_labels', {}))
                    save_casting(source_path, PROJECT_DIR, getattr(self, '_video_cast_profiles', []),
                                 getattr(self, '_video_saved_voice_bindings', {}),
                                 {str(i): c.speaker for i,c in enumerate(cues)}, cue_keys=cue_keys(cues), locks=locks)
            except (ValueError, OSError, TypeError, AttributeError) as exc:
                QMessageBox.warning(self, 'Bảo vệ khóa vai', f'Chưa áp dụng bản dịch vì không lưu được khóa vai: {exc}')
                return rejected('lock_save_failed')
        self._editor_history.clear()
        blocked = self.video_cues.blockSignals(True)
        try:
            for row, cue in enumerate(cues):
                self.video_cues.item(row, 2).setText(cue.text)
        finally:
            self.video_cues.blockSignals(blocked)
        self._schedule_timeline_refresh()
        for issue in issues:
            for col in range(self.video_cues.columnCount()):
                item = self.video_cues.item(issue['row'], col)
                if item:
                    item.setToolTip('Kiểm tra bản dịch: ' + '; '.join(issue['warnings']))
                    item.setBackground(QColor('#66541e'))
        if source_path and Path(source_path).is_file():
            try:
                self._alignment_translation_link=make_source_link(source_path,self._video_collect_cues(),initial_source if initial_source is not None else previous_cues,old_link[4] if initial_source is not None else source_lang)
            except (ValueError,OSError): self._alignment_translation_link=None
        row = self._video_selected_row()
        if 0 <= row < len(cues):
            self.video_caption_edit.setPlainText(cues[row].text)
            self._video_refresh_original_text(row)
        self._video_refresh_caption_at(self.video_player.position())
        saved=self._auto_subtitle_export(cues, source_path or self.video_source.text(), 'Translate', f'{source_lang}-{target_lang}')
        reasons=['semantic_review']
        if issues or skipped_locks: reasons.append('review_findings')
        if not saved: reasons.append('export_failed')
        try: self._video_autosave_session(strict=True)
        except (OSError,ValueError,TypeError,RecursionError):
            reasons.append('session_save_failed')
        if 'export_failed' in reasons or 'session_save_failed' in reasons:
            self.video_status.setText('Đã áp dụng bản dịch, nhưng chưa lưu đầy đủ; hãy lưu thủ công.')
            self.video_ai_status.setText(self.video_status.text())
            return receipt('translation','incomplete','partial',total=len(cues),done=len(cues),review=len(cues),reasons=reasons)
        self.video_status.setText(f'Đã dịch {len(cues)} dòng · {len(issues)} câu cần rà soát (kiểm tra hình thức).' + (f' · {skipped_locks} khóa trùng cần duyệt lại.' if skipped_locks else ''))
        self.video_ai_status.setText(self.video_status.text())
        return receipt('translation','needs_review','applied',total=len(cues),done=len(cues),review=len(cues),reasons=reasons)

    def _refresh_dub_limit(self):
        mode = self.video_dub_alignment.currentData()
        field = self.video_dub_fit_limit
        if field.isEnabled(): self._dub_custom_limit = field.value()
        field.setEnabled(mode == 'custom')
        field.setVisible(mode == 'custom')
        self.video_dub_limit_label.setVisible(mode == 'custom')
        field.setValue(getattr(self,'_dub_custom_limit',1.5) if mode=='custom' else (3.0 if mode=='adaptive' else 1.3))

    def _effective_dubbing_voices(self):
        from .dubbing_voice_policy import effective_voice_options
        return effective_voice_options(self.video_dub_use_cast.isChecked(),
                                       getattr(self, '_video_saved_voice_bindings', {}),
                                       '')

    def _current_dubbing_fingerprint(self):
        voice_map, _ = self._effective_dubbing_voices()
        settings = (self.video_dub_voice.currentData() or '', self.video_dub_rate.value(),
                    self.video_dub_alignment.currentData(), self.video_dub_fit_limit.value(),
                    False, '',
                    self.video_source_lang.text().strip(), self.video_dub_quality.isChecked())
        if not self.video_dub_use_cast.isChecked():
            settings += (False,)
        if self.video_dub_pronunciation.isChecked():
            from .narration_intelligence import narration_policy
            settings += (narration_policy(True),)
        return dubbing_fingerprint(self._dialogue_records(),
                                  voice_map, settings)

    def _video_regenerate_selected_dub(self):
        selected = sorted({item.row() for item in self.video_cues.selectionModel().selectedRows()})
        if len(selected) != 1 or self._queue_active or self.queue:
            QMessageBox.information(self,'Tạo lại lồng tiếng','Chọn đúng một câu và chờ hàng đợi hoàn tất.'); return
        self._video_generate_dubbing(regenerate_rows=tuple(selected))

    def _video_generate_dubbing(self, review_only=False, regenerate_rows=()):
        """Synthesize each cue and build a timestamp-aligned audio track in a worker."""
        try:
            if not self.video_dub_btn.isEnabled(): return
            cues = self._video_collect_cues()
            if not cues: raise ValueError('Hãy nạp phụ đề trước khi tạo lồng tiếng.')
            if not ffmpeg_available(): raise RuntimeError('Cần FFmpeg để ghép lời thoại theo thời gian.')
            if any(c.end_ms <= c.start_ms or not c.text.strip() for c in cues):
                raise ValueError('Phụ đề có dòng trống hoặc thời gian không hợp lệ.')
            # Match the actual source video, not cumulative speech duration.
            source_path = self.video_source.text().strip()
            # The Qt player can still report the previous video's duration.
            # Never silently switch to audio-only if a selected source is invalid.
            target_ms = None
            from .media_integrity import source_signature
            signature = source_signature(source_path) if source_path else None
            if source_path:
                from .video_tools import probe_media_duration_ms
                target_ms = probe_media_duration_ms(source_path)
            if review_only and target_ms is None:
                raise ValueError('Kiểm tra thời lượng TTS cần video nguồn.')
            from .pre_dub_timing import preflight
            timing_check = preflight(cues, self.video_source.text().strip(),
                target_ms or 0, speech_map=getattr(self, '_speech_map_stamp', None),
                audit_stamp=getattr(self, '_pre_dub_audit_stamp', None),
                speech_speed=self.video_dub_rate.value())
            if timing_check['errors']:
                raise ValueError('\n'.join(timing_check['errors']))
            out = '' if review_only else str(self._task_export(self.video_source.text() or self.video_srt.text(), 'Dub_phan_vai' if self.video_dub_use_cast.isChecked() else 'Dub_mot_giong', '.wav', language='vi'))
            voice = self.video_dub_voice.currentData() or ''
            speed = self.video_dub_rate.value()
            self._video_save_voice_bindings()
            voice_map, _ = self._effective_dubbing_voices()
            prompt = (f'Đo thời lượng TTS của {len(cues)} câu, lưu cache để dùng lại khi lồng tiếng? Không xuất track.' if review_only else f'Tạo {len(cues)} câu bằng VieNeu và ghép theo timecode? Có thể mất nhiều thời gian.')
            if regenerate_rows:
                prompt = f'Tạo lại câu {regenerate_rows[0]+1}, tận dụng cache hợp lệ các câu khác và ghép lại track đầy đủ? Câu chưa có cache vẫn phải tạo; file lồng tiếng cũ được giữ.'
            prompt += '\nGiọng: ' + ('theo phân vai (chưa gán dùng giọng chung)' if self.video_dub_use_cast.isChecked() else f'một giọng · {voice or "mặc định"}')
            if self.video_dub_alignment.currentData()=='natural_no_overlap':
                prompt += '\nGiữ tốc độ đã chọn, chỉ rút đệm số cuối câu khi cần, dời audio câu sau nếu vẫn thiếu khung; không đổi phụ đề. Có thể lệch lời với hình; từ chối xuất nếu vượt cuối video.'
            if self.video_dub_alignment.currentData()=='adaptive' and not review_only:
                prompt += '\nChế độ Thông minh có thể tăng tốc riêng câu dài tới 3× so với tốc độ đã chọn; giọng có thể giảm tự nhiên. Khi vượt giới hạn, có thể dịch mốc audio tối đa ±350 ms để tận dụng khoảng trống; không đổi timecode phụ đề. Không tự cắt lời hoặc sửa văn bản.'
            if timing_check['warnings']:
                prompt += '\n\nKiểm tra timecode trước TTS:\n• ' + '\n• '.join(timing_check['warnings'])
                prompt += '\nNên kiểm tra lời thoại gốc trước. Chọn Không để quay lại biên tập.'
            if QMessageBox.question(self, 'Tạo lồng tiếng', prompt,
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes: return
            self.video_dub_btn.setEnabled(False)
            self.video_dub_review_btn.setEnabled(False)
            self.video_dub_btn.setText('Đang đo TTS…' if review_only else 'Đang tạo lồng tiếng…')
            self.video_status.setText('Đang đo thời lượng từng câu…' if review_only else 'Đang tạo giọng cho từng câu và ghép theo thời gian…')
            dub_stamp = self._current_dubbing_fingerprint()
            dub_timing = {}
            def on_dub_result(result):
                try:
                    valid = self._current_dubbing_fingerprint() == dub_stamp
                except (ValueError, TypeError, AttributeError):
                    valid = False
                if not valid:
                    self._video_restore_dubbing_controls()
                    self.video_status.setText('Lời thoại hoặc cấu hình giọng đã đổi; không gắn kết quả cũ.' + ('' if review_only else ' File đã lưu: '+str(result)))
                    from .workflow_outcome import receipt
                    return receipt('dubbing_review' if review_only else 'dubbing','incomplete','not_applied',total=len(cues),reasons=['stale_request'])
                if review_only:
                    return self._video_dub_review_done(result, source_path, tuple(cues), signature)
                else:
                    published=self._video_dubbing_done(result, loaded_at_start, tuple(cues), signature, timing=dub_timing)
                    if published['disposition']=='applied' and self.video_narration.text().strip() == str(result):
                        self._dialogue_dub_stamp = (str(result), dub_stamp)
                        from .production_audit import make_stamp
                        try:
                            self._production_dub_stamp = make_stamp(source_path, result, dub_stamp)
                        except (OSError, ValueError):
                            self._production_dub_stamp = None
                        try: self._video_autosave_session(strict=True)
                        except (OSError,ValueError,TypeError,RecursionError):
                            from .workflow_outcome import receipt
                            self.video_status.setText('Track đã gắn, nhưng chưa lưu được phiên làm việc.')
                            return receipt('dubbing','incomplete','partial',total=len(cues),done=len(cues),reasons=['session_save_failed'])
                    return published
            loaded_at_start = getattr(self, '_video_loaded_path', None)
            self.enqueue(render_subtitle_dubbing, cues, out, voice, speed, voice_map,
                         target_ms, self.video_dub_fit_limit.value(),
                         self.video_dub_alignment.currentData(),
                         checkpoint_dir=folder_for(self.preferences, 'exports') / 'dubbing_cache', pcm_checkpoint_dir=PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None, cancel=self.cancel_event,
                         review_only=review_only, verify_fit=review_only, timing_out=dub_timing if not review_only else None,
                         cue_ids=self._dialogue_ids(), regenerate_rows=regenerate_rows,
                         auto_resume=not review_only and not regenerate_rows,
                         quality_check=self.video_dub_quality.isChecked(),
                         pronunciation=self.video_dub_pronunciation.isChecked(),
                         progress=lambda d,t,m:self.progress_signal.emit(d,t,m),
                         success=on_dub_result, on_error=self._video_dubbing_failed)
        except Exception as exc:
            self._video_restore_dubbing_controls()
            QMessageBox.warning(self, 'Lồng tiếng phụ đề', str(exc))

    def _video_dub_review_done(self, report, source, snapshot, signature):
        from .workflow_outcome import receipt
        self._video_restore_dubbing_controls()
        from .media_integrity import source_unchanged
        if not source_unchanged(source,signature) or str(Path(self.video_source.text()).resolve()) != str(Path(source).resolve()) or tuple(self._video_collect_cues()) != snapshot:
            self.video_status.setText('Nguồn hoặc phụ đề đã đổi; không áp dụng báo cáo TTS cũ.')
            return receipt('dubbing_review','incomplete','not_applied',total=len(snapshot),reasons=['stale_request'])
        rows=report['rows']
        if len(rows)!=len(snapshot) or {r['row'] for r in rows}!=set(range(1,len(snapshot)+1)):
            return receipt('dubbing_review','incomplete','not_applied',total=len(snapshot),reasons=['invalid_result'])
        blocked=[r for r in rows if r['status']=='review']
        recovered=sum(r['status']=='recovered' for r in rows)
        suspect=[r for r in rows if r.get('quality',{}).get('review')]
        from .cue_risk import nearby_duplicates
        repeat_rows={i+1:j+1 for j,i in nearby_duplicates(snapshot)}
        suspect_ids={r['row'] for r in suspect} | set(repeat_rows)
        details=lambda r: f"Câu {r['row']}: {r['before_ms']/1000:.2f}s → {r['audio_ms']/1000:.2f}s / khung {r['available_ms']/1000:.2f}s · cần {r['required_speed']:.2f}× · nghỉ nội câu giảm {r.get('pause_removed_ms',0)} ms" + (f" · sau FFmpeg {r['fitted_ms']/1000:.2f}s · vượt {r['overflow_ms']} ms" if 'fitted_ms' in r else f" · trước căn khớp vượt {max(0, r['audio_ms']-r['available_ms'])} ms")
        tail_details=details
        details=lambda r: tail_details(r) + (f" · bỏ đệm cuối {r['tail_removed_ms']:.1f} ms" if r.get('tail_removed_ms') else '')
        clause_labels={'shorter':'Đã tạo lại theo cụm','cached':'Dùng lại audio theo cụm','failed':'Thử tạo lại thất bại','not_shorter':'Bản thử không ngắn hơn','not_eligible':'Không có cụm phù hợp'}
        original_details=details
        details=lambda r: original_details(r) + (' · '+clause_labels[r['clause_recovery']] if r.get('clause_recovery') in clause_labels else '')
        timing_details=details
        details=lambda r: timing_details(r) + (f" · CER {r['quality']['cer']:.1%} · ASR: {r['quality']['observed']}" if 'quality' in r else '')
        transcript_details=details
        lexical_labels={'word_boundary_mismatch':'Khác ranh giới từ', 'numeric_marker_mismatch':'Khác dấu số/tỷ lệ'}
        def lexical_details(r):
            reasons=r.get('quality',{}).get('review_reasons', ())
            labels=[lexical_labels[k] for k in reasons if k in lexical_labels]
            return transcript_details(r) + (' · '+', '.join(labels)+'; cần nghe đối chiếu' if labels else '')
        details=lexical_details
        shift_details=details
        details=lambda r: shift_details(r) + (f" · mốc audio dịch {r['shift_ms']:+d} ms" if r.get('shift_ms') else '')
        quality_details=details
        details=lambda r: quality_details(r) + (f" · chồng giọng tối đa {r['overlap_ms']} ms · {r.get('overlap_count', 1)} câu khác (tắt căn khớp)" if r.get('overlap_ms') else '')
        speed_details=details
        details=lambda r: speed_details(r) + (f" · tốc độ lọc kết hợp {r['combined_filter_speed']:.2f}×" if 'combined_filter_speed' in r else '')
        fit_details=details
        details=lambda r: fit_details(r) + (f" · gần trùng câu {repeat_rows[r['row']]} cùng vai, cần nghe" if r['row'] in repeat_rows else '')
        self._record_quality('Dubbing timing review', source, [(r['row'],'warning',details(r)) for r in rows if r['status']=='review' or r['row'] in suspect_ids or r.get('accelerated') or r.get('high_combined_speed') or r.get('shift_ms')], {'rows':rows,'limit':report['limit'],'recovered':recovered,'blocked':len(blocked)}, 'Measured TTS and FFmpeg fit; final mix verified on render')
        dialog=QDialog(self); dialog.setWindowTitle('Kiểm tra chất lượng TTS')
        layout=QVBoxLayout(dialog)
        layout.addWidget(QLabel(f"{len(rows)} câu · {recovered} phục hồi thời lượng · {len(blocked)} cần sửa thời lượng · {len(suspect_ids)} nghi vấn nội dung hoặc gần trùng. Đã đo audio TTS và thử căn khớp FFmpeg; chưa xuất WAV cuối."))
        layout.addWidget(QLabel(f"Căn thời lượng: {report.get('fit_cache_hits',0)} lượt tái sử dụng · {report.get('fit_cache_misses',0)} lượt tính mới (cache)."))
        if "synthesized_cues" in report:
            summary=QLabel(f"Giọng mới: {report['synthesized_cues']} · Cache: {report.get('base_cache_hits',0)} · Cache chung: {report.get('shared_audio_hits',0)} · Dùng lại trong tác vụ: {report.get('base_task_reuses',0)} · Bỏ đệm: {report.get('trimmed_cues',0)} · Rút khoảng lặng: {report.get('pause_compressed_cues',0)}")
            summary.setWordWrap(True); layout.addWidget(summary)
        listing=QListWidget(); layout.addWidget(listing)
        for r in sorted(rows,key=lambda r:(r['status']!='review' and not r.get('quality',{}).get('review'),r['row'])):
            label={'review':'Cần sửa','recovered':'Đã phục hồi thời lượng','fit':'Đã thử căn khớp'}[r['status']]
            if r.get('accelerated'): label += ' · Tăng tốc trên 1.30×'
            if r.get('high_combined_speed'): label += ' · Kiểm tra độ tự nhiên'
            if r.get('shift_ms'): label += ' · Đã cân bằng mốc audio'
            item=QListWidgetItem(label+' · '+details(r)); item.setData(Qt.UserRole,r['row']-1)
            if r['row'] in suspect_ids: label='Nghi vấn nội dung · '+label; item.setText(label+' · '+details(r))
            if r['status']=='review' or r['row'] in suspect_ids or r.get('accelerated') or r.get('high_combined_speed') or r.get('shift_ms'): item.setForeground(QColor('#efb96a'))
            listing.addItem(item)
        def jump():
            item=listing.currentItem()
            if item is None: return
            row=item.data(Qt.UserRole)
            if 0<=row<self.video_cues.rowCount():
                self.video_cues.selectRow(row); self.video_cues.scrollToItem(self.video_cues.item(row,2))
                self._video_seek_to(snapshot[row].start_ms)
            dialog.accept()
        go=QPushButton('Đi tới câu'); go.clicked.connect(jump); layout.addWidget(go)
        listing.itemDoubleClicked.connect(lambda *_:jump())
        def save_quality():
            path,_=QFileDialog.getSaveFileName(dialog,'Lưu báo cáo TTS','tts_quality.json','JSON (*.json)')
            if path:
                try:
                    from .emotional_dubbing import atomic_json
                    atomic_json(path,report)
                except Exception as exc: QMessageBox.warning(dialog,'Lưu báo cáo',str(exc))
        save=QPushButton('Lưu báo cáo JSON'); save.clicked.connect(save_quality); layout.addWidget(save)
        if listing.count(): listing.setCurrentRow(0)
        self.video_status.setText(f'Kiểm tra TTS: {len(blocked)} lỗi thời lượng · {len(suspect)} nghi vấn nội dung · đã giữ cache giọng.')
        dialog.resize(820,460); dialog.exec()
        flagged={r['row'] for r in blocked} | suspect_ids | {r['row'] for r in rows if r.get('accelerated') or r.get('high_combined_speed') or r.get('shift_ms')}
        return receipt('dubbing_review','needs_review' if flagged else 'completed','reported',total=len(rows),done=len(rows),review=len(flagged),reasons=['review_findings'] if flagged else [])

    def _video_restore_dubbing_controls(self):
        self.video_dub_btn.setEnabled(True)
        self.video_dub_review_btn.setEnabled(True)
        self.video_dub_btn.setText('🎙 Tạo lồng tiếng từ phụ đề')

    def _video_dubbing_failed(self, error):
        self._video_restore_dubbing_controls()
        import re
        match = re.search(r'Câu\s+(\d+)', str(error))
        if match:
            number = int(match.group(1))
            if 1 <= number <= self.video_cues.rowCount():
                self.video_cues.selectRow(number - 1)
                self.video_cues.scrollToItem(self.video_cues.item(number - 1, 2))
        self.video_status.setText('Không thể hoàn tất lồng tiếng. Xem danh sách lỗi hoặc chạy Kiểm tra thời lượng TTS; các đoạn cache hợp lệ được giữ lại.')
        if hasattr(self, 'video_ai_status'):
            self.video_ai_status.setText(self.video_status.text())

    def _video_dubbing_done(self, output, source_at_start=None, cue_snapshot=None, signature=None, timing=None):
        from .workflow_outcome import receipt
        count=len(cue_snapshot) if cue_snapshot is not None else 1
        def stale(): return receipt('dubbing','incomplete','not_applied',total=count,reasons=['stale_request'])
        self._video_restore_dubbing_controls()
        from .media_integrity import source_unchanged
        if signature is not None and (not source_at_start or not source_unchanged(source_at_start, signature)):
            QMessageBox.information(self, "Lồng tiếng hoàn tất", "Nguồn đã thay đổi; không gắn track cũ. File đã lưu: "+str(output))
            return stale()
        reasons=[]
        try:
            import soundfile as sf
            info = sf.info(str(output))
            if info.frames<=0 or info.samplerate<=0 or info.channels<=0:
                raise ValueError('Invalid audio metadata')
            self._record_quality('Dubbing output', source_at_start or output, (), {'frames':info.frames,'sample_rate':info.samplerate,'channels':info.channels,'duration':info.duration}, 'WAV metadata only; not speech or sync certification')
        except Exception as exc:
            reasons.append('metadata_unavailable')
            self._record_quality('Dubbing output', source_at_start or output, [(0,'warning','Không đọc được metadata WAV')], scope='WAV metadata only')
        if source_at_start and (source_at_start != getattr(self, '_video_loaded_path', None) or source_at_start != str(Path(self.video_source.text()).resolve())):
            QMessageBox.information(self, 'Lồng tiếng hoàn tất', 'Video đã thay đổi; không gắn track cũ. File đã lưu: '+str(output))
            return stale()
        if cue_snapshot is not None:
            try: same_cues = tuple(self._video_collect_cues()) == cue_snapshot
            except Exception: same_cues = False
            if not same_cues:
                QMessageBox.information(self, 'Lồng tiếng hoàn tất', 'Phụ đề đã thay đổi; không gắn track cũ. File đã lưu: '+str(output))
                return stale()
        if not Path(output).is_file() or Path(output).stat().st_size<=0:
            return receipt('dubbing','failed','not_applied',total=count,reasons=['invalid_result'])
        self.video_narration.setText(output)
        self.video_audio_mode.setCurrentIndex(0)
        note = ''
        if timing:
            from .stage_report import dubbing_stages
            measured = dubbing_stages(timing)
            if measured:
                self._record_quality('Dubbing stages', source_at_start or output, metrics=measured, scope='execution stages; inclusive; not output quality')
            accelerated = [r for r in timing.get('rows',[]) if r['actual_speed']>1.3]
            self._record_quality('Dubbing measured timing', source_at_start or output, [(r['row'],'warning',f"Tăng tốc {r['actual_speed']:.2f}×; cần nghe kiểm tra độ tự nhiên") for r in accelerated], timing, 'Measured FFmpeg fitting; not speech quality certification')
            if accelerated: note = f"\n{len(accelerated)} câu tăng tốc trên 1.30× (cao nhất {timing['max_actual_speed']:.2f}×). Xem Trung tâm báo cáo chất lượng và nghe kiểm tra."
            repeated=timing.get('repeated_clips',[])
            if repeated:
                sample=', '.join(f"{p['first']}–{p['second']}" for p in repeated[:6])
                note+=f"\n{len(repeated)} cặp trùng âm thanh có lời khác nhau hoặc chồng thời gian ({sample}). Hãy nghe lại trước khi xuất video."
                self._record_quality('Repeated dubbing clips',source_at_start or output,[(p['second'],'warning',f"Âm thanh giống câu {p['first']}") for p in repeated],{'pairs':repeated},'Exact clip comparison before summation')
            if timing.get('natural_tail_trimmed_cues'):
                note += f"\nĐã rút đệm số cuối {timing['natural_tail_trimmed_cues']} câu, giữ tốc độ và lời nói."
            shifted = [r for r in timing.get('rows',[]) if r.get('shift_ms')]
            if accelerated or repeated or shifted: reasons.append('review_findings')
            if shifted: note += f"\n{len(shifted)} câu đã dịch mốc audio tối đa {max(abs(r['shift_ms']) for r in shifted)} ms. Timecode phụ đề không đổi."
        self.video_status.setText('Đã tạo track lồng tiếng: ' + output)
        QMessageBox.information(self, 'Lồng tiếng hoàn tất',
            ('Đã tạo track theo thời lượng video.\n' if source_at_start else 'Đã tạo track âm thanh.\n') + output + note)
        return receipt('dubbing','needs_review' if reasons else 'completed','applied',total=count,done=count,review=count if reasons else 0,reasons=reasons)

    def _video_render(self, preview=False):
        video = self.video_source.text().strip()
        audio_mode = self.video_audio_mode.currentData()
        narration = (self.video_narration.text().strip() or None) if audio_mode != 'original' else None
        if not (Path(video).is_file() if video else False):
            QMessageBox.warning(self,'Nguồn video','Hãy chọn video gốc hợp lệ. Nếu dùng ảnh tĩnh hoặc slideshow JSON, hãy chuyển sang tab Ghép video & audio.'); return
        try:
            cues = self._video_collect_cues()
            if not narration and not (cues and self.video_burn.isChecked()):
                raise ValueError('Không có phụ đề hoặc track thuyết minh đang được sử dụng để xuất video.')
            if not ffmpeg_available(): raise RuntimeError('Chưa tìm thấy FFmpeg. Hãy cài FFmpeg và mở lại ứng dụng.')
            if narration and not Path(narration).is_file(): raise FileNotFoundError(narration)
            stamp = getattr(self, '_dialogue_dub_stamp', None)
            fingerprint = self._current_dubbing_fingerprint() if narration else None
            stale_dialogue = bool(narration and stamp and narration == stamp[0] and fingerprint != stamp[1])
            if stale_dialogue:
                if QMessageBox.warning(self, 'Thuyết minh cần kiểm tra',
                    'Nội dung, timecode hoặc giọng đã thay đổi sau khi tạo track. Nên tạo lại lồng tiếng. Vẫn dùng track cũ?',
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                    return
            from .production_audit import stamp_status
            if narration and not stale_dialogue and stamp_status(
                    getattr(self, '_production_dub_stamp', None), video, narration,
                    fingerprint) == 'stale':
                if QMessageBox.warning(self, 'Kiểm chứng lồng tiếng',
                    'Track đã lưu không còn khớp nguồn, nội dung hoặc cấu hình. Vẫn xuất?',
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                    return
            from .video_tools import inspect_subtitle_export
            if self.video_burn.isChecked() and cues:
                warnings = inspect_subtitle_export(
                    cues, source_has_hard_subtitles=self.video_source_hardsub.isChecked())
                if warnings:
                    details = '\n'.join(warnings[:12])
                    if len(warnings) > 12:
                        details += f'\n… và {len(warnings)-12} cảnh báo khác.'
                    if QMessageBox.warning(self, 'Kiểm tra trước khi xuất video',
                            details + '\n\nVẫn xuất video?',
                            QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                        return
            subtitle_snapshot = tuple(self._video_presentation_cues(cues, portrait=bool(self.video_output_frame.currentData()))) if self.video_burn.isChecked() else ()
            subtitle_style = self._video_style() if subtitle_snapshot else {}
            render_fn = render_video
            audio_options = {'audio_mode': audio_mode, 'limit_to_video': True}
            pro_enabled = audio_mode == 'mix' and self.video_pro_mix.isChecked()
            if pro_enabled:
                if not narration:
                    raise ValueError('Mixer Pro cần thuyết minh và chế độ trộn âm thanh.')
                from .video_mixer import render_mixed_video
                render_fn = render_mixed_video
                audio_options = {'music': self.video_mix_music.text().strip() or None,
                                 **self._video_mastering_options()}
            gains = self._video_mix_gains() if pro_enabled else dict(original_volume=self.video_original_volume.value()/100, narration_volume=self.video_narration_volume.value()/100)
            from .render_snapshot import render_with_snapshot
            from .media_integrity import source_signature
            inputs = (video, narration, audio_options.get('music'))
            signatures = tuple((path, source_signature(path)) for path in inputs if path)
            frame=self.video_output_frame.currentData() if hasattr(self,'video_output_frame') else None
            frame_options=dict(output_frame=tuple(frame),frame_fit=self.video_frame_fit.currentData()) if frame else {}
            if preview:
                self._queue_mix_audition(render_with_snapshot,(render_fn,video),dict(cues=subtitle_snapshot,style=subtitle_style,narration=narration,expected_sources=signatures,**audio_options,burn_subtitles=self.video_burn.isChecked(),include_soft_subtitles=False,**gains,**frame_options,preview_seconds=20,stop_event=self.cancel_event),'Xem thử khung xuất · 20 giây đầu',0,video_preview=True)
                return
            source_for_name = video
            output = self._task_export(source_for_name, 'Render', '.mp4', field=self.video_output)
            self.video_status.setText('Đang xuất video…')
            self.enqueue(render_with_snapshot, render_fn, video, str(output), cues=subtitle_snapshot, style=subtitle_style, narration=narration,
                         expected_sources=signatures,
                         **audio_options,
                         **frame_options,
                         burn_subtitles=self.video_burn.isChecked(),
                         include_soft_subtitles=False,
                         **gains,
                         stop_event=self.cancel_event,
                         success=lambda path, source=video: self._video_render_done(path, source),
                         on_error=lambda error: self.video_status.setText(f'Xuất video gián đoạn · {error}'))
        except Exception as exc: QMessageBox.warning(self,'Không thể xuất video',str(exc))

    def _video_render_done(self, path, source=None):
        from .workflow_outcome import receipt
        if not Path(path).is_file() or Path(path).stat().st_size<=0:
            self.video_status.setText('Không tìm thấy đầu ra hợp lệ.')
            return receipt('render','failed','not_applied',total=1,reasons=['invalid_result'])
        reasons=[]
        try:
            from .media_integrity import probe_video
            metrics = probe_video(path)
            self._record_quality('Video render', source, [], metrics, 'container and stream metadata; not visual or sync certification')
        except Exception:
            reasons.append('metadata_unavailable')
            self._record_quality('Video render', source, [(0,'warning','Không đọc được file đầu ra')], scope='output existence only')
        self.video_status.setText(('Đã xuất · cần kiểm tra metadata: ' if reasons else 'Hoàn thành: ') + path)
        QMessageBox.information(self,'Video đã xuất',path)
        return receipt('render','needs_review' if reasons else 'completed','reported',total=1,done=1,review=int(bool(reasons)),reasons=reasons)

    def _audio_studio_workspace(self):
        """Single scrollable production workspace; disclose tools without reparenting."""
        w = QWidget(); w.setObjectName('audioStudioWorkspace')
        layout = QVBoxLayout(w); layout.setContentsMargins(8,8,8,8); layout.setSpacing(8)
        header = QFrame(); header.setObjectName('audioStudioHero')
        top = QVBoxLayout(header); top.setContentsMargins(12,10,12,10)
        title = QLabel('Studio Âm thanh'); title.setObjectName('audioStudioTitle'); top.addWidget(title)
        hint = QLabel('Sáng tạo nhạc · Biên tập · Phối âm · Thư viện'); hint.setWordWrap(True); top.addWidget(hint)
        layout.addWidget(header)
        self.audio_studio_sections = {}
        def section(key, caption, page, opened=False):
            frame = QFrame(); frame.setObjectName('audioStudioCard')
            body = QVBoxLayout(frame); body.setContentsMargins(8,8,8,8); body.setSpacing(6)
            toggle = QToolButton(); toggle.setProperty('audioDisclosure',True)
            toggle.setText(caption); toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            toggle.setCheckable(True); toggle.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
            body.addWidget(toggle); body.addWidget(page)
            if page.layout(): page.layout().setContentsMargins(4,4,4,4)
            def change(checked):
                page.setVisible(checked); toggle.setArrowType(Qt.DownArrow if checked else Qt.RightArrow)
            toggle.toggled.connect(change); toggle.setChecked(opened); change(opened)
            self.audio_studio_sections[key]=(toggle,page,frame); layout.addWidget(frame)
        section('create','Tạo nhạc AI',self._music_tab(),True)
        section('edit','Biên tập & xuất âm thanh',self._music_edit_tab())
        section('mix','Phối âm & mastering',self._audio_tab())
        section('library','Thư viện âm nhạc',self._music_library_tab())
        layout.addStretch(1)
        return w

    def _open_audio_studio_section(self,key):
        toggle, page, frame = self.audio_studio_sections[key]
        toggle.setChecked(True)
        parent=frame.parentWidget()
        while parent is not None and not isinstance(parent,QScrollArea):
            parent=parent.parentWidget()
        if parent is not None: parent.ensureWidgetVisible(toggle,0,8)

    def _music_library_tab(self):
        w=QWidget(); layout=QVBoxLayout(w)
        hint=QLabel('Nhấp đúp để nghe thử.'); hint.setToolTip('Nhạc đã tạo và nhạc nền nhập vào.'); hint.setWordWrap(True);layout.addWidget(hint)
        listing=QListWidget();listing.setMinimumHeight(150);listing.setMaximumHeight(260);layout.addWidget(listing,1)
        search=QLineEdit();search.setPlaceholderText("Tìm tên nhạc…");layout.insertWidget(1,search)
        def filter_music():
            for i in range(listing.count()):
                item=listing.item(i);item.setHidden(search.text().casefold() not in item.text().casefold())
        search.textChanged.connect(filter_music)
        folder=PROJECT_DIR/'music_library'; folder.mkdir(parents=True,exist_ok=True)
        def refresh():
            listing.clear()
            for base in (folder,PROJECT_DIR/'reports'):
                if base.is_dir():
                    for path in sorted(base.rglob('*')):
                        if path.is_file() and path.suffix.lower() in ('.wav','.mp3','.flac','.ogg'):
                            if any(part.startswith('acestep_long_') for part in path.parts) and (path.name!='music.wav' or not (path.parent/'benchmark.json').is_file()):continue
                            item=QListWidgetItem(path.name);item.setData(Qt.UserRole,str(path));item.setToolTip(str(path));listing.addItem(item)
            filter_music()
        def add():
            import shutil
            paths,_=QFileDialog.getOpenFileNames(self,'Nhập nhạc nền','','Audio (*.wav *.mp3 *.flac *.ogg)')
            try:
                for path in paths:
                    src=Path(path);target=folder/src.name
                    if src.resolve()==target.resolve():continue
                    target=available_path(target);shutil.copy2(src,target)
                refresh()
            except OSError as exc:QMessageBox.warning(self,'Thư viện',str(exc))
        def play(item):
            try:self.preview_audio(item.data(Qt.UserRole))
            except Exception as exc:QMessageBox.warning(self,'Thư viện',str(exc))
        listing.itemDoubleClicked.connect(play)
        row=QHBoxLayout()
        for name,fn in [('Nhập nhạc',add),('Làm mới',refresh)]:
            b=QPushButton(name);b.clicked.connect(fn);row.addWidget(b)
        def use_music():
            item=listing.currentItem()
            if item and not item.isHidden() and Path(item.data(Qt.UserRole)).is_file():
                self.video_mix_music.setText(item.data(Qt.UserRole));self._navigate_to_page(5)
        def edit_selected():
            item=listing.currentItem()
            if item and not item.isHidden() and hasattr(self,'_load_music_edit'):
                self._load_music_edit(item.data(Qt.UserRole)); self._open_audio_studio_section('edit')
        for name,fn in [('Dùng làm nhạc nền',use_music),('Biên tập',edit_selected)]:
            b=QPushButton(name);b.clicked.connect(fn);row.addWidget(b)
        row.addStretch(1);layout.addLayout(row);self._refresh_music_library=refresh;refresh();return w

    def _music_tab(self):
        from .native_music import verify, install, DEFAULT_ROOT, lyric_density, memory_policy
        from .music_long import generate
        from .music_options import PRESETS, estimate_duration, production_options, summary
        import psutil
        w=QWidget(); layout=QVBoxLayout(w)
        hint=QLabel('Tạo nhạc AI · ACE-Step CPU'); hint.setWordWrap(True); layout.addWidget(hint)
        layout.setSpacing(8)
        form=QFormLayout(); form.setRowWrapPolicy(QFormLayout.WrapLongRows); layout.addLayout(form)
        advanced=QWidget(); advanced_form=QFormLayout(advanced); advanced_form.setContentsMargins(4,4,4,4); advanced_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        advanced_toggle=QToolButton(); advanced_toggle.setText('Engine & nâng cao'); advanced_toggle.setProperty('audioDisclosure',True); advanced_toggle.setCheckable(True); advanced_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); advanced_toggle.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed); advanced_toggle.setArrowType(Qt.RightArrow)
        def show_advanced(checked):
            advanced.setVisible(checked); advanced_toggle.setArrowType(Qt.DownArrow if checked else Qt.RightArrow)
        advanced_toggle.toggled.connect(show_advanced); advanced.hide()
        root=QLineEdit(str(self._ui_settings.value('ace_native_root',str(DEFAULT_ROOT)))); browse=QPushButton('Chọn…'); browse.clicked.connect(lambda:self._choose_folder(root))
        row=QHBoxLayout();row.addWidget(root,1);row.addWidget(browse)
        self.music_model_panel=QWidget(); music_model_layout=QVBoxLayout(self.music_model_panel); music_model_layout.addLayout(row)
        mode=QComboBox();mode.addItem('Nhạc không lời',False);mode.addItem('Bài hát',True);form.addRow('Chế độ',mode)
        duration=QSpinBox();duration.setRange(15,2147483647);duration.setValue(30);duration.setSuffix(' giây')
        auto_time=QCheckBox('Tự động');auto_time.setChecked(True);auto_time.setToolTip('Ước tính thời lượng bài theo lời, BPM và cấu trúc; bỏ chọn để nhập tay.');time_row=QHBoxLayout();time_row.addWidget(auto_time);time_row.addWidget(duration,1);form.addRow('Thời lượng',time_row)
        structure=QComboBox();structure.addItem('Ngắn','short');structure.addItem('Tiêu chuẩn','standard');structure.addItem('Mở rộng','extended');structure.setCurrentIndex(1);form.addRow('Cấu trúc',structure)
        production=QComboBox();
        for name,key in [('Tự động theo RAM','auto'),('Tiết kiệm RAM','safe'),('Chi tiết hơn (thử nghiệm)','detail'),('Tùy chỉnh','manual')]:production.addItem(name,key)
        form.addRow('Cấu hình sản xuất',production);production.setToolTip('Tự chọn độ dài đoạn theo RAM; Tùy chỉnh để sửa thông số engine.')
        segment=QComboBox()
        for seconds in (30,60,120,180):segment.addItem(f'{seconds} giây / đoạn',seconds)
        segment.setCurrentIndex(1);advanced_form.addRow('Độ dài mỗi đoạn',segment)
        segment.setToolTip('Bài dài được tạo từng đoạn độc lập rồi nối chuyển tiếp; không bảo đảm giai điệu liên tục.')
        overlap=QSpinBox();overlap.setRange(0,5);overlap.setValue(1);overlap.setSuffix(' giây');advanced_form.addRow('Chuyển tiếp',overlap)
        resume_path=QLineEdit();resume_path.setPlaceholderText('Để trống nếu tạo bài mới');resume_button=QPushButton('Chọn checkpoint…');resume_button.clicked.connect(lambda:self._choose_folder(resume_path));resume_row=QHBoxLayout();resume_row.addWidget(resume_path,1);resume_row.addWidget(resume_button);advanced_form.addRow('Khôi phục',resume_row)
        profile=QComboBox();profile.addItem('An toàn · VAE 256','safe');profile.addItem('Cân bằng · VAE 384 (thử)','balanced');profile.addItem('Nhanh · VAE 512 (thử)','fast');advanced_form.addRow('Giải mã VAE',profile)
        low=QCheckBox('RAM thấp · thử nghiệm (VAE An toàn)');advanced_form.addRow(low)
        ram=QLabel();ram.setWordWrap(True)
        def refresh_ram(*_):
            if profile.currentData()!='safe':low.setChecked(False)
            low.setEnabled(profile.currentData()=='safe')
            need,_=memory_policy(min(duration.value(),segment.currentData()),profile.currentData(),low.isChecked())
            ram.setText(f'RAM còn: {psutil.virtual_memory().available/1024**3:.2f} GiB\nCần: {need/1024**3:.0f} GiB / đoạn')
        low.toggled.connect(refresh_ram);profile.currentIndexChanged.connect(refresh_ram);duration.valueChanged.connect(refresh_ram);segment.currentIndexChanged.connect(refresh_ram);refresh_ram()
        language=QComboBox();
        for label,code in [('Tiếng Việt','vi'),('Tiếng Anh','en'),('Tiếng Trung','zh'),('Nhật','ja'),('Hàn','ko'),('Tự động/khác','unknown')]:language.addItem(label,code)
        form.addRow('Ngôn ngữ hát',language)
        caption=QPlainTextEdit();caption.setPlaceholderText('Phong cách âm nhạc');caption.setMaximumHeight(90);form.addRow('Mô tả',caption)
        preset=QComboBox()
        for key,values in PRESETS.items():preset.addItem(values[0],key)
        form.insertRow(1,'Phong cách mẫu',preset)
        bpm=QSpinBox();bpm.setRange(30,240);bpm.setValue(90);form.addRow('BPM',bpm)
        seed=QSpinBox();seed.setRange(0,2147483647);seed.setValue(42);seed_row=QHBoxLayout();seed_row.addWidget(seed,1);random_seed=QPushButton('Ngẫu nhiên');random_seed.clicked.connect(lambda:seed.setValue(__import__('secrets').randbelow(2147483648)));seed_row.addWidget(random_seed);advanced_form.addRow('Seed',seed_row)
        steps=QSpinBox();steps.setRange(1,16);steps.setValue(8);advanced_form.addRow('Bước suy luận (thử nghiệm)',steps)
        lyrics=QPlainTextEdit();lyrics.setPlaceholderText('Lời bài hát');lyrics.setMaximumHeight(120);form.addRow('Lời',lyrics);lyrics.setEnabled(False)
        density=QLabel();density.setWordWrap(True);form.addRow(density)
        lyric_actions=QHBoxLayout();import_lyrics=QPushButton('Nhập lời TXT');ai_lyrics=QPushButton('AI sáng tác lời');lyric_actions.addWidget(import_lyrics);lyric_actions.addWidget(ai_lyrics);form.addRow(lyric_actions)
        def load_lyrics():
            path,_=QFileDialog.getOpenFileName(self,'Nhập lời','','Text (*.txt)')
            if path:
                try: lyrics.setPlainText(Path(path).read_text(encoding='utf-8-sig'))
                except (OSError,UnicodeError) as exc:QMessageBox.warning(self,'Nhập lời',str(exc))
        def compose():
            from .music_post import draft_lyrics
            key=self._effective_gemini_key()
            if not key:QMessageBox.warning(self,'AI sáng tác','Lưu Gemini API key trong Nhận dạng & Dịch trước.');return
            brief,ok=QInputDialog.getMultiLineText(self,'AI sáng tác lời','Chủ đề mới (gửi tới Gemini):')
            if not ok or not brief.strip():return
            original=lyrics.toPlainText()
            def accept(text):
                if lyrics.toPlainText()!=original or original.strip():
                    if QMessageBox.question(self,'Lời mới','Thay lời hiện tại bằng bản nháp AI?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
                lyrics.setPlainText(text)
            self.enqueue(draft_lyrics,brief,language.currentText(),duration.value(),key,self.video_gemini_model.currentText().strip(),success=accept)
        import_lyrics.clicked.connect(load_lyrics);ai_lyrics.clicked.connect(compose)
        def apply_preset(*_):
            key=preset.currentData()
            if key!='custom':
                _,prompt,tempo,_,_=PRESETS[key]
                caption.setPlainText(prompt);bpm.setValue(tempo)
            update_options()
        def update_options(*_):
            song=bool(mode.currentData()); automatic=auto_time.isChecked()
            duration.setEnabled(not automatic);structure.setEnabled(automatic)
            for field in (lyrics,language):
                field.setVisible(song);field.setEnabled(song)
                label=form.labelForField(field)
                if label:label.setVisible(song)
            for field in (import_lyrics,ai_lyrics):field.setVisible(song)
            if automatic:
                estimate=estimate_duration(song,lyrics.toPlainText(),bpm.value(),preset.currentData(),structure.currentData(),language.currentData())
                duration.setValue(min(duration.maximum(),estimate['seconds']))
            opts=production_options(production.currentData(),psutil.virtual_memory().available/1024**3,duration.value())
            if opts:
                segment.setCurrentIndex(segment.findData(opts['segment_limit']));overlap.setValue(opts['overlap']);profile.setCurrentIndex(profile.findData(opts['profile']));low.setChecked(False);steps.setValue(opts['steps'])
            for field in (segment,overlap,profile,low,steps):field.setEnabled(opts is None and (field is not low or profile.currentData()=='safe'))
            info=lyric_density(lyrics.toPlainText(),duration.value())
            stats=summary(duration.value(),segment.currentData(),overlap.value())
            secs=duration.value();density.setText(f'{secs//60} phút {secs%60:02d} giây · {stats["segments"]} đoạn · WAV ~{stats["wav_mib"]:.1f} MiB'+(' · ước tính tự động' if automatic else '')+(' · lời có thể quá dày' if song and info['warning'] else ''))
            refresh_ram();low.setEnabled(opts is None and profile.currentData()=='safe')
        preset.currentIndexChanged.connect(apply_preset)
        for signal in (mode.currentIndexChanged,auto_time.toggled,structure.currentIndexChanged,production.currentIndexChanged,bpm.valueChanged,lyrics.textChanged,language.currentIndexChanged):signal.connect(update_options)
        # Manual edits update the summary without recursively applying automatic settings.
        def manual_summary(*_):
            if not auto_time.isChecked() or production.currentData()=='manual':
                stats=summary(duration.value(),segment.currentData(),overlap.value());secs=duration.value()
                density.setText(f'{secs//60} phút {secs%60:02d} giây · {stats["segments"]} đoạn · WAV ~{stats["wav_mib"]:.1f} MiB')
        duration.valueChanged.connect(manual_summary);segment.currentIndexChanged.connect(manual_summary);overlap.valueChanged.connect(manual_summary)
        duration.editingFinished.connect(update_options)
        update_options()
        layout.addWidget(ram)
        preview_plan=QPushButton('Xem kế hoạch bài nhạc…'); layout.addWidget(preview_plan)
        def show_plan():
            from .music_long import plan, split_lyrics
            from .music_arrangement import arrangement_rows
            from .native_music import request_data
            update_options()
            stats=summary(duration.value(),segment.currentData(),overlap.value())
            if stats['segments']>10000:
                QMessageBox.information(self,'Kế hoạch',f'{stats["segments"]} đoạn; quá nhiều để xem toàn bộ.');return
            text=lyrics.toPlainText()
            if mode.currentData() and not text.strip(): text=request_data(15,True)['lyrics']
            rows=arrangement_rows(plan(duration.value(),segment.currentData(),overlap.value()),overlap.value(),text,bool(mode.currentData()))
            if resume_path.text().strip():
                import json
                try:
                    saved=json.loads((Path(resume_path.text())/'production.json').read_text(encoding='utf-8'))
                    if saved.get('arrangement_version',1)==1 and mode.currentData():
                        for r,chunk in zip(rows,split_lyrics(text,len(rows)),strict=True):r['lyrics']=chunk
                except (OSError,ValueError,TypeError) as exc:
                    QMessageBox.warning(self,'Checkpoint',str(exc));return
            dialog=QDialog(self);dialog.setWindowTitle('Kế hoạch sản xuất · các đoạn độc lập');dialog.resize(660,480)
            panel=QVBoxLayout(dialog);view=QPlainTextEdit();view.setReadOnly(True)
            view.setPlainText('\n\n'.join(f"Đoạn {r['index']+1} · {r['start']}–{r['end']} giây\n{r['lyrics']}" for r in rows));panel.addWidget(view)
            close=QPushButton('Đóng');close.clicked.connect(dialog.accept);panel.addWidget(close);dialog.exec()
        preview_plan.clicked.connect(show_plan)
        layout.addWidget(advanced_toggle); layout.addWidget(advanced)
        status=QLabel('Chưa kiểm tra engine');status.setWordWrap(True);layout.addWidget(status)
        music_setup_status=QLabel('Chưa kiểm tra engine');music_setup_status.setWordWrap(True);music_model_layout.addWidget(music_setup_status)
        check=QPushButton('Kiểm tra engine'); setup=QPushButton('Tải engine & model'); run=QPushButton('Tạo nhạc');run.setEnabled(False)
        actions=QHBoxLayout();actions.addWidget(run,1);layout.addLayout(actions);engine_actions=QHBoxLayout();engine_actions.addWidget(check);engine_actions.addWidget(setup);music_model_layout.addLayout(engine_actions)
        model_link=QPushButton("Quản lý engine…");model_link.clicked.connect(self._open_model_center);layout.addWidget(model_link)
        listen=QPushButton('Nghe kết quả');listen.setEnabled(False);actions.addWidget(listen)
        stop=QPushButton('Dừng');actions.addWidget(stop);stop.clicked.connect(self.request_cancel)
        last_audio=[]
        def play_result():
            if last_audio:self.preview_audio(last_audio[0])
        listen.clicked.connect(play_result)
        root.textChanged.connect(lambda _:run.setEnabled(False))
        def checked(result):
            current=str(Path(root.text()).resolve())
            ok=result['ready'] and current==result['root'];run.setEnabled(ok)
            message='Engine sẵn sàng · chưa thử suy luận' if ok else '\n'.join(result['issues'])
            status.setText(message);music_setup_status.setText(message)
        def check_now():
            if not root.text().strip():return
            self._ui_settings.setValue('ace_native_root',root.text());run.setEnabled(False)
            self.enqueue(verify,root.text(),deep=True,cancel=self.cancel_event,success=checked)
        def run_now():
            if not root.text().strip():return
            update_options()
            if low.isChecked() and QMessageBox.question(self,'RAM thấp (thử nghiệm)','Cho phép bắt đầu từ 4 GiB RAM khả dụng, dừng nếu dưới 1 GiB. Bài dài có thể chậm hoặc thất bại. Tiếp tục?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            if mode.currentData() and lyric_density(lyrics.toPlainText(),duration.value())['warning']:
                if QMessageBox.question(self,'Lời quá dài','Lời có thể không được hát đầy đủ. Tăng thời lượng hoặc tiếp tục thử nghiệm?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            snapshot=str(Path(root.text()).resolve());run.setEnabled(False);check.setEnabled(False);setup.setEnabled(False);listen.setEnabled(False);last_audio.clear();status.setText('Đã đưa yêu cầu tạo nhạc vào hàng đợi')
            def reset():
                check.setEnabled(True);setup.setEnabled(True);run.setEnabled(str(Path(root.text()).resolve())==snapshot)
            def failed(message):
                reset();status.setText(str(message))
            def finished(path):
                import json
                reset()
                result=json.loads(Path(path).read_text(encoding='utf-8'));last_audio[:]=[result['audio']];listen.setEnabled(True)
                status.setText(f"Đã tạo WAV {result['actual_seconds']} giây · {result.get('segments',1)} đoạn · xử lý {result['elapsed_seconds']} giây · RTF {result['rtf']}× · RSS {result['peak_sampled_rss_mib']} MiB\nBáo cáo: {path}")
                quality=result.get('quality',{})
                if quality:
                    status.setText(status.text()+f"\nPeak {quality['peak_dbfs']} dBFS · RMS {quality['rms_dbfs']} dBFS · "+(' · '.join(quality['warnings']) or 'Tín hiệu hợp lệ; cần nghe kiểm chứng'))
                if hasattr(self,'_refresh_music_library'):self._refresh_music_library()
            self.enqueue(generate,snapshot,PROJECT_DIR/'reports',duration.value(),bool(mode.currentData()),caption.toPlainText(),lyrics.toPlainText(),cancel=self.cancel_event,language=language.currentData(),bpm=bpm.value(),seed=seed.value(),steps=steps.value(),profile=profile.currentData(),low_memory=low.isChecked(),segment_limit=segment.currentData(),overlap=overlap.value(),resume=resume_path.text().strip() or None,progress=lambda d,t,msg:self.progress_signal.emit(d,t,msg),success=finished,on_error=failed)
        def setup_now():
            if not root.text().strip():return
            if QMessageBox.question(self,'Cài Music Engine','Tải engine CPU và khoảng 2,6 GB model GGUF?') != QMessageBox.Yes:return
            self._ui_settings.setValue('ace_native_root',root.text());run.setEnabled(False)
            self.enqueue(install,root.text(),cancel=self.cancel_event,progress=lambda done,total,msg:self.progress_signal.emit(int(done*100/max(total,1)) if total else 0,100 if total else 0,msg),success=checked)
        def restore_settings():
            if not resume_path.text().strip():return
            try:
                import json
                data=json.loads((Path(resume_path.text())/'production.json').read_text(encoding='utf-8'))['settings']
                auto_time.setChecked(False);production.setCurrentIndex(production.findData('manual'));preset.setCurrentIndex(preset.findData('custom'))
                root.setText(data['root']);mode.setCurrentIndex(mode.findData(data['song']));duration.setValue(data['duration']);caption.setPlainText(data['caption']);lyrics.setPlainText(data['lyrics']);language.setCurrentIndex(language.findData(data['language']));bpm.setValue(data['bpm']);seed.setValue(data['seed']);steps.setValue(data['steps']);profile.setCurrentIndex(profile.findData(data['profile']));low.setChecked(data['low_memory']);segment.setCurrentIndex(segment.findData(data['segment_limit']));overlap.setValue(data['overlap']);update_options()
                status.setText('Đã nạp thông số checkpoint. Kiểm tra engine trước khi tiếp tục.')
            except (OSError,ValueError,KeyError,TypeError) as exc:QMessageBox.warning(self,'Checkpoint',str(exc))
        restore=QPushButton('Nạp thông số checkpoint');advanced_form.addRow(restore);restore.clicked.connect(restore_settings)
        check.clicked.connect(check_now);setup.clicked.connect(setup_now);run.clicked.connect(run_now);layout.addStretch(1)
        return w

    def _music_edit_tab(self):
        from .music_post import waveform, edit_music
        w=QWidget();layout=QVBoxLayout(w);form=QFormLayout();layout.addLayout(form)
        path=QLineEdit();path.setReadOnly(True);choose=QPushButton('Mở audio…');row=QHBoxLayout();row.addWidget(path,1);row.addWidget(choose);form.addRow('Nguồn',row)
        class WaveView(QWidget):
            def __init__(self):
                super().__init__();self.peaks=[];self.setMinimumHeight(100)
            def paintEvent(self,event):
                painter=QPainter(self);painter.fillRect(self.rect(),self.palette().base());painter.setPen(QPen(self.palette().highlight().color(),1))
                for i,v in enumerate(self.peaks):
                    x=int(i*self.width()/max(1,len(self.peaks)));h=int(v*self.height()*.45);mid=self.height()//2;painter.drawLine(x,mid-h,x,mid+h)
        view=WaveView();layout.addWidget(view)
        start=QDoubleSpinBox();end=QDoubleSpinBox();gain=QDoubleSpinBox();fadein=QDoubleSpinBox();fadeout=QDoubleSpinBox()
        for field in (start,end,fadein,fadeout):field.setDecimals(3);field.setRange(0,86400);field.setSuffix(' s')
        gain.setRange(-30,12);gain.setSuffix(' dB')
        for label,field in [('Từ',start),('Đến',end),('Âm lượng',gain),('Fade in',fadein),('Fade out',fadeout)]:form.addRow(label,field)
        norm=QCheckBox('Chuẩn hóa loudness -16 LUFS (một lượt)');form.addRow(norm)
        status=QLabel('Chọn file để xem waveform');status.setWordWrap(True);layout.addWidget(status)
        save=QPushButton('Xuất WAV / MP3 / FLAC');save.setEnabled(False);play=QPushButton('Nghe nguồn');play.setEnabled(False);actions=QHBoxLayout();actions.addWidget(play);actions.addWidget(save);layout.addLayout(actions)
        def load(file):
            if not file:return
            path.setText(file);save.setEnabled(False);play.setEnabled(False);view.peaks=[];view.update()
            def ready(info):
                if str(Path(path.text()).resolve())!=info['source']:return
                view.peaks=info['peaks'];view.update();start.setMaximum(info['seconds']);end.setMaximum(info['seconds']);start.setValue(0);end.setValue(info['seconds']);fadein.setValue(0);fadeout.setValue(0);save.setEnabled(True);play.setEnabled(True);status.setText(f"Thời lượng: {info['seconds']:.3f} s")
            self.enqueue(waveform,file,success=ready,on_error=lambda msg:status.setText(str(msg)))
        self._load_music_edit=load
        choose.clicked.connect(lambda:load(QFileDialog.getOpenFileName(self,'Mở audio','','Audio (*.wav *.mp3 *.flac *.ogg)')[0]))
        play.clicked.connect(lambda:self.preview_audio(path.text()))
        def export():
            target,_=QFileDialog.getSaveFileName(self,'Xuất âm nhạc',str(Path(path.text()).with_name(Path(path.text()).stem+'_edit.wav')),'Audio (*.wav *.mp3 *.flac)')
            if not target:return
            save.setEnabled(False)
            def done(file):
                save.setEnabled(True);status.setText('Đã xuất: '+file);self.preview_audio(file)
                if hasattr(self,'_refresh_music_library'):self._refresh_music_library()
            def failed(msg):save.setEnabled(True);status.setText(str(msg))
            self.enqueue(edit_music,path.text(),target,start.value(),end.value(),gain.value(),fadein.value(),fadeout.value(),norm.isChecked(),success=done,on_error=failed)
        save.clicked.connect(export);layout.addStretch(1);return w

    def _audio_tab(self):
        w = QWidget(); layout = QVBoxLayout(w)
        layout.addWidget(QLabel("Công cụ hậu kỳ cơ bản cần cài FFmpeg và thêm FFmpeg vào PATH."))
        self.audio_files = QTextEdit(); self.audio_files.setPlaceholderText("Mỗi dòng là một đường dẫn WAV cần ghép…")
        layout.addWidget(self.audio_files, 1)
        self.audio_output = QLineEdit()
        self.audio_output.setPlaceholderText("Tự đặt tên khi để trống")
        layout.addWidget(self.audio_output)
        row = QHBoxLayout()
        b1 = QPushButton("Ghép WAV"); b1.clicked.connect(self.do_concat)
        b2 = QPushButton("Chuẩn hóa âm lượng"); b2.clicked.connect(self.do_normalize)
        b3=QPushButton("Chuyển sang MP3");b3.clicked.connect(self.do_mp3)
        row.addWidget(b1); row.addWidget(b2);row.addWidget(b3); layout.addLayout(row)
        mixer = QGroupBox("Audio Mixer — trộn âm thanh độc lập")
        form = QFormLayout(mixer)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.mix_paths = []
        self.mix_gains = []
        self.mix_source_labels = []
        for label, gain in (("Âm thanh gốc", 35), ("Thuyết minh", 100), ("Nhạc nền (tùy chọn)", 15)):
            field = QLineEdit(); field.setPlaceholderText(label)
            browse = QPushButton("…")
            browse.clicked.connect(lambda checked=False, f=field: self._mix_browse(f))
            line = QHBoxLayout(); line.addWidget(field, 1); line.addWidget(browse)
            form.addRow(label, line)
            volume = QSpinBox(); volume.setRange(0, 200); volume.setSuffix(" %"); volume.setValue(gain)
            status = QLabel(); status.setWordWrap(True)
            settings = QHBoxLayout(); settings.addWidget(QLabel("Âm lượng")); settings.addWidget(volume); settings.addWidget(status, 1)
            form.addRow(settings)
            self.mix_source_labels.append(status)
            self.mix_paths.append(field); self.mix_gains.append(volume)
        self.mix_duck = QCheckBox("Giảm nền khi có lời thoại"); self.mix_duck.setChecked(True)
        self.mix_normalize = QCheckBox("Chuẩn hóa mục tiêu -16 LUFS"); self.mix_normalize.setChecked(True)
        self.mix_duck.setToolTip("Giảm nền theo giọng lồng tiếng; giảm 20 ms, phục hồi 300 ms. Không tách giọng gốc.")
        self.mix_normalize.setToolTip("Mục tiêu -16 LUFS cho bản phối cuối; có thêm lượt phân tích âm lượng.")
        form.addRow(self.mix_duck); form.addRow(self.mix_normalize)
        self.mix_fades = []
        for label in ("Fade In", "Fade Out"):
            fade = QDoubleSpinBox(); fade.setRange(0, 30); fade.setDecimals(2); fade.setSuffix(" s"); fade.setSingleStep(.25)
            fade.setToolTip("Tăng hoặc giảm dần âm lượng bản phối ở đầu hoặc cuối. 0 = tắt.")
            form.addRow(label, fade); self.mix_fades.append(fade)
        mix_button = QPushButton("Trộn và xuất WAV"); mix_button.clicked.connect(self.do_mix_audio)
        buttons = QHBoxLayout(); buttons.addWidget(mix_button)
        preview_button = QPushButton('Nghe thử bản trộn'); preview_button.clicked.connect(self._audio_mix_audition)
        buttons.addWidget(preview_button); form.addRow(buttons)
        self.mix_ready_label = QLabel(); self.mix_ready_label.setWordWrap(True)
        form.addRow(self.mix_ready_label)
        self.mix_export_btn = mix_button
        self.mix_preview_btn = preview_button
        for field in self.mix_paths:
            field.textChanged.connect(self._refresh_audio_mix_sources)
        self._refresh_audio_mix_sources()
        layout.addWidget(mixer)
        return w


    def _refresh_video_mix_music(self, *_):
        from .track_mix import source_status
        path = self.video_mix_music.text().strip()
        detail, ok = source_status(path, optional=True)
        self.video_mix_music_status.setText(detail)
        self.video_mix_music_gain.setEnabled(bool(path) and ok)

    def _refresh_audio_mix_sources(self, *_):
        from .track_mix import mixer_source_status
        paths = [f.text().strip() for f in self.mix_paths]
        states = mixer_source_status(paths)
        for label, (detail, _) in zip(self.mix_source_labels, states):
            label.setText(detail)
        self.mix_gains[2].setEnabled(bool(paths[2]) and states[2][1])
        ready = all(ok for _, ok in states)
        self.mix_export_btn.setEnabled(ready)
        self.mix_preview_btn.setEnabled(ready)
        self.mix_ready_label.setText('Có đủ tệp nguồn · kiểm tra audio khi xử lý.' if ready else 'Chọn đủ nguồn hợp lệ trước khi trộn.')

    def _update_video_mix_controls(self):
        mix_mode = getattr(self, 'video_audio_mode', None) is not None and self.video_audio_mode.currentData() == 'mix'
        pro_enabled = mix_mode and self.video_pro_mix.isChecked()
        if hasattr(self, 'video_pro_mix'):
            self.video_pro_mix.setVisible(mix_mode)
            self.video_pro_mix.setEnabled(mix_mode)
        if hasattr(self, 'video_mix_panel'):
            self.video_mix_panel.setVisible(pro_enabled)
            self._mix_volume_row.setVisible(not pro_enabled)
            # Move shared controls only when their destination changes.
            if getattr(self, '_mix_controls_in_pro', False) != pro_enabled:
                if pro_enabled:
                    self._mix_track_grid.addWidget(self.video_original_volume, 1, 1)
                    self._mix_track_grid.addWidget(self.video_narration_volume, 2, 1)
                else:
                    self._mix_basic_volumes.insertWidget(1, self.video_original_volume)
                    self._mix_basic_volumes.insertWidget(self._mix_basic_volumes.indexOf(self._mix_narration_label)+1, self.video_narration_volume)
                self._mix_controls_in_pro = pro_enabled
            self.video_original_volume.setHidden(False)
            use_narration = self.video_audio_mode.currentData() != 'original'
            self.video_narration_volume.setVisible(use_narration)
            self._mix_narration_label.setVisible(use_narration)
        tooltip = 'Áp dụng khi xuất video bằng chế độ trộn âm thanh.' if mix_mode else 'Chọn chế độ trộn âm thanh gốc + thuyết minh để bật.'
        if hasattr(self, 'video_pro_mix'):
            self.video_pro_mix.setToolTip(tooltip + ' Bật để hiện các tùy chọn nâng cao của Mixer Pro.')

    def _video_live_toggle(self, enabled):
        if enabled:
            if not self._video_open_preview():
                self.video_live_mix_btn.setChecked(False);return
            self.video_live_mix_btn.blockSignals(True)
            self.video_live_mix_btn.setChecked(True)
            self.video_live_mix_btn.blockSignals(False)
            self._live_mix.enable({'narration_volume':self.video_narration.text(),'music_gain':self.video_mix_music.text()})
        else:self._live_mix.disable()

    def _video_mix_gains(self):
        from .track_mix import effective_gains
        gains = dict(original_volume=self.video_original_volume.value()/100,
                     narration_volume=self.video_narration_volume.value()/100,
                     music_gain=self.video_mix_music_gain.value()/100)
        return effective_gains(gains,
            muted=[k for k,(m,s) in self.video_mix_tracks.items() if m.isChecked()],
            solo=[k for k,(m,s) in self.video_mix_tracks.items() if s.isChecked()])

    def _video_mastering_options(self):
        return dict(duck=self.video_mix_duck.isChecked(), normalize=self.video_mix_normalize.isChecked(),
                    fade_in=self.video_mix_fade_in.value(), fade_out=self.video_mix_fade_out.value())

    def _video_mix_audition(self):
        from .video_mixer import render_mixed_preview
        if not self.video_pro_mix.isChecked() or self.video_audio_mode.currentData() != 'mix':
            QMessageBox.information(self, 'Mixer Pro', 'Bật Mixer Pro và chọn chế độ trộn âm thanh trước.'); return
        video = self.video_source.text().strip()
        voice = self.video_narration.text().strip()
        from .track_mix import mixer_source_status
        audio_paths = [voice, self.video_mix_music.text().strip()]
        if not (Path(video).is_file() if video else False) or not all(ok for _, ok in mixer_source_status(audio_paths)):
            QMessageBox.warning(self, 'Mixer Pro', 'Chọn video hợp lệ và track thuyết minh; kiểm tra thêm nhạc nền nếu đã chọn.'); return
        try:
            frame = self.video_output_frame.currentData()
            cues = self._video_presentation_cues(self._video_collect_cues(), portrait=bool(frame)) if self.video_burn.isChecked() else []
            style = self._video_style() if cues else None
        except Exception as exc:
            QMessageBox.warning(self, 'Phụ đề xem thử', str(exc)); return
        self._queue_mix_audition(render_mixed_preview, (video,), dict(narration=voice, cues=cues, subtitle_style=style,
            music=self.video_mix_music.text().strip() or None,
            **(dict(output_frame=tuple(frame), frame_fit=self.video_frame_fit.currentData()) if frame else {}),
            **self._video_mix_gains(), **self._video_mastering_options(), stop_event=self.cancel_event),
            'Xem thử video và bản trộn', self.video_player.position(), video_preview=True)

    def _audio_mix_audition(self):
        from .audio_mixer import mix_audio
        paths = [f.text().strip() for f in self.mix_paths]
        from .track_mix import mixer_source_status
        if not all(ok for _, ok in mixer_source_status(paths)):
            QMessageBox.warning(self, 'Mixer', 'Kiểm tra âm thanh gốc, thuyết minh và nhạc nền đã chọn.'); return
        gains = [f.value()/100 for f in self.mix_gains]
        self._queue_mix_audition(mix_audio, tuple(paths[:2]), dict(music=paths[2] or None,
            original_gain=gains[0], narration_gain=gains[1], music_gain=gains[2],
            duck=self.mix_duck.isChecked(), normalize=self.mix_normalize.isChecked(),
            fade_in=self.mix_fades[0].value(), fade_out=self.mix_fades[1].value(), cancel=self.cancel_event),
            'Nghe thử bản trộn Audio Mixer', 0)

    def _queue_mix_audition(self, fn, args, options, title, start_ms, video_preview=False):
        import tempfile
        if self._queue_active or self.queue:
            QMessageBox.information(self, 'Mixer', 'Chờ tác vụ hiện tại hoàn tất trước khi tạo bản nghe thử.'); return
        folder = tempfile.TemporaryDirectory(prefix='vnvoice-audition-')
        target = Path(folder.name)/('preview.mp4' if video_preview else 'preview.wav')
        def build():
            fn(*args, str(target), **options, progress=lambda d,t,s:self.progress_signal.emit(d,t,s))
            return target  # Path avoids automatic loading into the persistent global player.
        def ready(path):
            try:
                self.video_player.pause()
                self.player_panel.pause()
                dlg = QDialog(self); dlg.setWindowTitle(title); dlg.resize(500,180)
                layout = QVBoxLayout(dlg)
                layout.addWidget(QLabel('Bản nghe thử theo thông số lúc bấm nút. Thay đổi thông số cần tạo lại.'))
                if video_preview:
                    dlg.resize(900, 560)
                    video_widget = QVideoWidget(dlg)
                    layout.addWidget(video_widget, 1)
                preview = AudioPreview(dlg); layout.addWidget(preview)
                if video_preview:
                    preview.player.setVideoOutput(video_widget)
                # Avoid scanning an entire long WAV on the GUI thread.
                preview.wave.hide(); preview.path = str(path)
                preview.caption.setText('Video + bản trộn đồng bộ' if video_preview else 'Bản trộn WAV tạm')
                def initial_seek(duration):
                    if duration > 0:
                        preview.player.durationChanged.disconnect(initial_seek)
                        preview.player.setPosition(min(start_ms, max(0,duration-1)))
                preview.player.durationChanged.connect(initial_seek)
                preview.player.setSource(QUrl.fromLocalFile(str(path)))
                try: dlg.exec()
                finally:
                    preview.player.stop(); preview.player.setSource(QUrl())
                    dlg.deleteLater()
            finally:
                try: folder.cleanup()
                except OSError: logging.warning('Không thể dọn bản nghe thử tạm', exc_info=True)
        def failed(_):
            try: folder.cleanup()
            except OSError: logging.warning('Không thể dọn bản nghe thử tạm', exc_info=True)
        self.enqueue(build, success=ready, on_error=failed)

    def _mix_browse(self, field):
        path, _ = QFileDialog.getOpenFileName(self, "Chọn âm thanh", "", "Media (*.wav *.mp3 *.flac *.ogg *.m4a *.mp4 *.mkv);;All files (*)")
        if path: field.setText(path)

    def do_mix_audio(self):
        from .audio_mixer import mix_audio
        paths = [f.text().strip() for f in self.mix_paths]
        from .track_mix import mixer_source_status
        if not all(ok for _, ok in mixer_source_status(paths)):
            QMessageBox.warning(self, "Mixer", "Kiểm tra âm thanh gốc, thuyết minh và nhạc nền đã chọn."); return
        target, _ = QFileDialog.getSaveFileName(self, "Xuất bản trộn", str(self._named_export(paths[0], "Mix", ".wav")), "WAV (*.wav)")
        if not target: return
        try: target = self._reserve_dialog_output(target, '.wav', paths)
        except (ValueError, OSError, RuntimeError) as exc:
            QMessageBox.warning(self, 'Đầu ra', str(exc)); return
        gains = [f.value()/100 for f in self.mix_gains]
        self._run_async(mix_audio, paths[0], paths[1], str(target), music=paths[2] or None, original_gain=gains[0], narration_gain=gains[1], music_gain=gains[2], duck=self.mix_duck.isChecked(), normalize=self.mix_normalize.isChecked(), fade_in=self.mix_fades[0].value(), fade_out=self.mix_fades[1].value())

    def do_concat(self):
        inputs = [x.strip() for x in self.audio_files.toPlainText().splitlines() if x.strip()]
        if inputs:
            try: target = self._task_export(inputs[0], "Merge", ".wav", field=self.audio_output)
            except Exception as exc: QMessageBox.warning(self, "Đường dẫn", str(exc)); return
            self.audio_output.setText(str(target))
            self._run_async(concat_audio, inputs, str(target))

    def do_normalize(self):
        inputs = [x.strip() for x in self.audio_files.toPlainText().splitlines() if x.strip()]
        if inputs:
            try: target = self._task_export(inputs[0], "Normalize", ".wav", field=self.audio_output)
            except Exception as exc: QMessageBox.warning(self, "Đường dẫn", str(exc)); return
            self.audio_output.setText(str(target))
            self._run_async(normalize_audio, inputs[0], str(target))

    def _api_tab(self):
        w = QWidget(); layout = QVBoxLayout(w)
        layout.addWidget(QLabel("REST API chạy riêng trên máy local."))
        layout.addWidget(QLabel("Khởi động bằng run_api.ps1 hoặc: uv run vnvoice-api"))
        layout.addWidget(QLabel("Swagger: http://127.0.0.1:8000/docs"))
        layout.addWidget(QLabel("POST /v1/tts · GET /v1/voices · POST /v1/voices"))
        layout.addStretch(1)
        return w

    def _training_tab(self):
        w = QWidget(); layout = QVBoxLayout(w)
        layout.addWidget(QLabel("Chuẩn bị dữ liệu huấn luyện / fine-tuning"))
        layout.addWidget(QLabel("Quản lý và chuẩn bị dataset: kiểm tra file âm thanh, transcript và xuất manifest. Fine-tuning tự động chưa được tích hợp."))
        self.train_dir = QLineEdit()
        row = QHBoxLayout(); row.addWidget(self.train_dir, 1)
        b = QPushButton("Chọn thư mục dataset"); b.clicked.connect(self.choose_train_dir); row.addWidget(b)
        layout.addLayout(row)
        self.train_info = QTextEdit(); self.train_info.setReadOnly(True); layout.addWidget(self.train_info, 1)
        actions = QHBoxLayout()
        scan = QPushButton("Kiểm tra dữ liệu"); scan.clicked.connect(self.scan_dataset)
        manifest = QPushButton("Xuất manifest CSV"); manifest.clicked.connect(self.export_manifest)
        actions.addWidget(scan); actions.addWidget(manifest); layout.addLayout(actions)
        return w

    def choose_train_dir(self):
        p = QFileDialog.getExistingDirectory(self, "Chọn thư mục dataset")
        if p: self.train_dir.setText(p)

    def scan_dataset(self):
        p = Path(self.train_dir.text())
        if not p.is_dir(): return
        audio = [x for x in p.rglob("*") if x.suffix.lower() in (".wav", ".flac", ".mp3")]
        self._dataset_audio = audio
        missing = [x for x in audio if not x.with_suffix(".txt").exists()]
        self.train_info.setPlainText(
            f"Tổng file âm thanh: {len(audio)}\nCó transcript .txt cùng tên: {len(audio)-len(missing)}\nThiếu transcript: {len(missing)}\n\n" +
            "\n".join(str(x) for x in audio[:100]) +
            "\n\nĐây là bước kiểm tra/chuẩn bị dữ liệu, chưa thực hiện fine-tuning model."
        )

    def export_manifest(self):
        audio = getattr(self, "_dataset_audio", None)
        if audio is None:
            self.scan_dataset(); audio = getattr(self, "_dataset_audio", None)
        if not audio:
            QMessageBox.information(self, "Dataset", "Chưa tìm thấy file âm thanh để lập manifest."); return
        p, _ = QFileDialog.getSaveFileName(self, "Lưu manifest", str(self._named_export(None, "Dataset", ".csv")), "CSV (*.csv)")
        if not p: return
        target = output_path(p, ".csv")
        with target.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["audio", "transcript", "has_transcript"])
            writer.writeheader()
            for audio_file in audio:
                transcript = audio_file.with_suffix(".txt")
                writer.writerow({"audio": str(audio_file), "transcript": str(transcript) if transcript.exists() else "", "has_transcript": transcript.exists()})
        QMessageBox.information(self, "Đã tạo manifest", str(target))

    def open_audio(self, widget):
        p, _ = QFileDialog.getOpenFileName(self, "Chọn âm thanh", "", "Audio (*.wav *.mp3 *.flac *.m4a)")
        if p: widget.setText(p)

    def preview_audio(self,path):
        try:
            audio_input_path(path)
            self.player_panel.load(path)
        except Exception as exc:QMessageBox.warning(self,'Nghe thử',str(exc))

    def tag_voice(self):
        item=self.voice_list.currentItem()
        if item is None:return
        name=item.data(Qt.UserRole)['name']
        tags,ok=QInputDialog.getText(self,'Nhãn giọng',f'Nhãn cho {name} (phân cách dấu phẩy):')
        if ok:
            set_voice_tags(name,tags)
            QMessageBox.information(self,'Đã lưu',f'Đã gắn nhãn cho {name}.')

    def play_selected_voice(self):
        item=self.voice_list.currentItem()
        if item is not None:self.preview_audio(item.data(Qt.UserRole)['reference_path'])

    def do_ocr(self):
        from .ocr_tools import export_ocr_text
        source=self.doc_path.text().strip()
        if not source.lower().endswith('.pdf'):
            QMessageBox.warning(self,'OCR','Chọn file PDF trước.');return
        p,_=QFileDialog.getSaveFileName(self,'Lưu văn bản OCR',str(self._named_export(source,'OCR','.txt')),'Text (*.txt)')
        if not p: return
        previous=self.doc_text.toPlainText()
        def apply_text(path):
            if self.doc_path.text().strip()!=source or self.doc_text.toPlainText()!=previous:
                QMessageBox.information(self,'OCR PDF','Đã lưu TXT: '+path); return
            self.doc_path.setText(path)
            self.doc_chapter_selection.clear()
            self.doc_regenerate.clear()
            self._doc_overview=None; self.doc_text.clear(); self.doc_chapters.clear()
            self.doc_stats.setText('Đang mở văn bản OCR đã lưu…')
            self.enqueue(document_overview,path,self.preferences['doc_preview_chars'],success=self._show_document_overview)
        self.enqueue(export_ocr_text,source,str(output_path(p,'.txt')),language=self.doc_pdf_language.currentData(),
                     cancel=self.cancel_event,progress=lambda done,total:self.progress_signal.emit(done,total,'OCR PDF → TXT'),success=apply_text)

    def export_chapters(self):
        path = self.doc_path.text().strip()
        if not Path(path).is_file():
            QMessageBox.warning(self, 'Tài liệu', 'Hãy mở file tài liệu trước.'); return
        target = self.doc_output.text().strip()
        if not target:
            QMessageBox.warning(self, 'Đầu ra', 'Hãy chọn thư mục audiobook.'); return
        from .narration_intelligence import parse_chapter_selection
        selection = self.doc_chapter_selection.text().strip()
        regeneration = self.doc_regenerate.text().strip()
        try:
            ranges = parse_chapter_selection(selection)
            if parse_chapter_selection(regeneration) and (len(ranges)!=1 or ranges[0][0]!=ranges[0][1]):
                raise ValueError('Tạo lại đoạn yêu cầu chọn đúng một chương.')
        except ValueError as exc:
            QMessageBox.warning(self,'Phạm vi chương',str(exc)); return
        voice = self.doc_voice.currentText()
        from .book_worker import run_isolated_audiobook
        _low_stable = bool(getattr(self, 'doc_low_ram_stable', None) is not None and self.doc_low_ram_stable.isChecked())
        if _low_stable:
            trim_process_memory()
            if not self.doc_isolated.isChecked():
                self.doc_isolated.setChecked(True)
        _book_chunk = min(self.doc_chunk.value(), 420) if _low_stable else self.doc_chunk.value()
        fn = run_isolated_audiobook if self.doc_isolated.isChecked() else run_audiobook
        self._last_tts_retry_state = {'kind': 'audiobook', 'retries': 0, 'fn': fn, 'args': (path, target), 'kwargs': dict(voice=voice, chunk_size=_book_chunk, format=self.doc_format.currentText(), semantic=self.doc_semantic.isChecked(), pronunciation=self.doc_pronunciation.isChecked(), adaptive=self.doc_adaptive.isChecked(), chapter_selection=selection, regenerate_selection=regeneration, narration_review=self.doc_quality.isChecked(), selective_asr=self.doc_quality_asr.isChecked(), edit_plan_path=self.doc_edit_plan.text().strip(), content_cache=self.doc_isolated.isChecked() and self.doc_content_cache.isChecked(), **({'auto_resume': self.doc_auto_resume.isChecked()} if self.doc_isolated.isChecked() else {}), pdf_ocr=self.doc_pdf_ocr.isChecked(), pdf_language=self.doc_pdf_language.currentData(), cancel=self.cancel_event, overall_progress=lambda done,total,stage: self.progress_signal.emit(done,total,stage), success=self._audiobook_export_done)}
        self.enqueue(fn, path, target, voice=voice,
                     chunk_size=_book_chunk, format=self.doc_format.currentText(),
                     semantic=self.doc_semantic.isChecked(), pronunciation=self.doc_pronunciation.isChecked(), adaptive=self.doc_adaptive.isChecked(), chapter_selection=selection, regenerate_selection=regeneration,
                     narration_review=self.doc_quality.isChecked(), selective_asr=self.doc_quality_asr.isChecked(), edit_plan_path=self.doc_edit_plan.text().strip(),
                     content_cache=self.doc_isolated.isChecked() and self.doc_content_cache.isChecked(),
                     **({'auto_resume':self.doc_auto_resume.isChecked()} if self.doc_isolated.isChecked() else {}),
                     pdf_ocr=self.doc_pdf_ocr.isChecked(), pdf_language=self.doc_pdf_language.currentData(), cancel=self.cancel_event,
                     overall_progress=lambda done,total,stage: self.progress_signal.emit(done,total,stage),
                     success=self._audiobook_export_done)

    def do_audio_srt(self):
        chunks=[x.strip() for x in self.srt_text.toPlainText().splitlines() if x.strip()]
        paths=[x.strip() for x in self.srt_audio_files.toPlainText().splitlines() if x.strip()]
        if not chunks or len(chunks)!=len(paths):
            QMessageBox.warning(self,'SRT','Số dòng transcript phải bằng số file WAV.');return
        p,_=QFileDialog.getSaveFileName(self,'Lưu SRT',str(self._named_export(paths[0], 'Aligned', '.srt')),'SRT (*.srt)')
        if p:
            try: target = self._reserve_dialog_output(p, '.srt', paths)
            except (ValueError, OSError, RuntimeError) as exc:
                QMessageBox.warning(self, 'Đầu ra', str(exc)); return
            self._run_async(make_audio_srt,chunks,paths,str(target))

    def do_mp3(self):
        lines=[x.strip() for x in self.audio_files.toPlainText().splitlines() if x.strip()]
        if not lines:return
        p,_=QFileDialog.getSaveFileName(self,'Lưu MP3',str(self._named_export(lines[0], 'Convert', '.mp3')),'MP3 (*.mp3)')
        if p:
            try: target = self._reserve_dialog_output(p, '.mp3', lines)
            except (ValueError, OSError, RuntimeError) as exc:
                QMessageBox.warning(self, 'Đầu ra', str(exc)); return
            self._run_async(transcode_audio,lines[0],str(target))

    def _performance_tab(self):
        from .performance_view import PerformanceView
        from .config import DATA_DIR
        return PerformanceView(DATA_DIR / 'projects' / 'quality_reports')

    def _tasks_tab(self):
        """Responsive task monitor filling the available workspace.

        The outer page scrolls vertically, while the table consumes remaining
        space. No fixed-height widget can force the whole window to overflow.
        """
        outer = QWidget()
        outer.setObjectName('tasksWorkspace')
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(10)
        content = QWidget()
        content.setMinimumWidth(0)
        content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        title = QLabel('Trung tâm tác vụ')
        title.setStyleSheet('font-size: 18px; font-weight: 700;')
        layout.addWidget(title)
        self.task_summary = QLabel('Đang tải trạng thái tác vụ…')
        self.task_summary.setWordWrap(True)
        layout.addWidget(self.task_summary)
        self.task_live = QLabel('Tác vụ hiện tại: không có')
        self.task_live.setWordWrap(True)
        layout.addWidget(self.task_live)
        self.task_resources = QLabel('Tài nguyên: đang kiểm tra')
        self.task_resources.setWordWrap(True)
        layout.addWidget(self.task_resources)
        self.task_progress = QProgressBar()
        self.task_progress.setRange(0, 100)
        layout.addWidget(self.task_progress)
        # Cancellation is available once in the persistent global player/task dock.
        refresh = QPushButton('Làm mới')
        refresh.setToolTip('Cập nhật hàng đợi và lịch sử tác vụ')
        refresh.clicked.connect(self._refresh_tasks)
        batch = QPushButton('Video hàng loạt')
        batch.setToolTip('Tạo, tiếp tục hoặc xem hàng đợi video đã lưu.')
        batch_menu = QMenu(batch)
        batch_menu.addAction('Thêm video hàng loạt…', self._create_media_batch)
        batch_menu.addAction('Tiếp tục hàng đợi…', self._resume_media_batch)
        batch_menu.addSeparator()
        batch_menu.addAction('Chi tiết hàng đợi…', self._inspect_media_batch)
        batch.setMenu(batch_menu)
        layout.addWidget(_CompactCommandBar(batch, refresh))
        self.task_history = QTableWidget(0, 4)
        self.task_history.setHorizontalHeaderLabels(['Loại', 'Trạng thái', 'Thời gian', 'Đầu ra / ghi chú'])
        self.task_history.setMinimumHeight(160)
        self.task_history.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.task_history.setWordWrap(False)
        self.task_history.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.task_history.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.task_history.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        header = self.task_history.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Interactive)
        header.setSectionResizeMode(1, QHeaderView.Interactive)
        header.setSectionResizeMode(2, QHeaderView.Interactive)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        self.task_history.setColumnWidth(0, 125)
        self.task_history.setColumnWidth(1, 140)
        self.task_history.setColumnWidth(2, 190)
        self.task_history.verticalHeader().setVisible(False)
        self.task_history.setAlternatingRowColors(True)
        self.task_history.itemSelectionChanged.connect(self._show_task_detail)
        layout.addWidget(self.task_history, 1)
        self.task_detail = QLabel('Chọn một tác vụ để xem ý nghĩa trạng thái và bước tiếp theo.')
        self.task_detail.setWordWrap(True)
        self.task_detail.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.task_detail.setObjectName('taskDetailGuidance')
        self.task_detail.setStyleSheet('QLabel#taskDetailGuidance { padding: 9px; border: 1px solid palette(mid); border-radius: 6px; }')
        layout.addWidget(self.task_detail)
        self._task_records = []
        
        alignment = QHBoxLayout()
        alignment.setContentsMargins(0, 0, 0, 0)
        alignment.addWidget(content, 1)
        outer_layout.addLayout(alignment, 1)
        self._refresh_tasks()
        return outer

    def _video_auto_summary_text(self, options):
        if not options:
            return 'Quy trình tự động: chưa cấu hình · khi chạy sẽ hỏi cấu hình hoặc dùng cài đặt đã lưu.'
        steps = []
        if options.get('auto_check_source_audio'): steps.append('kiểm tra SBR tự động')
        if options.get('normalize_source_audio'): steps.append('chuẩn hóa AAC-LC')
        steps.append('nhận dạng / nạp phụ đề')
        if options.get('speakers'):
            count = options.get('speaker_count', 0)
            detail = str(count) if count else 'tự động'
            if options.get('speaker_mode') != 'speaker': detail += ' / ' + str(options.get('speaker_classifier_variant') or 'model mặc định')
            if not count and options.get('speaker_split_clusters'): detail += ' / sửa cụm thử nghiệm'
            steps.append('phân vai (' + detail + ')')
        if options.get('target'): steps.append('dịch Gemini → ' + options['target'])
        if options.get('remove'):
            if options.get('removal_method') == 'pro':
                steps.append('xóa Pro' + (' / bù chuyển động' if options.get('remove_motion_aware', True) else ' / không gian'))
            else:
                steps.append('xóa phụ đề gốc')
        if options.get('dub'): steps.append('lồng tiếng theo vai' if options.get('use_cast_voices', True) else 'lồng tiếng một giọng')
        if options.get('dub') and options.get('dub_pronunciation'): steps.append('cách đọc tiếng Việt')
        steps.append('xuất video')
        voice = options.get('voice') or 'mặc định'
        return 'Tự động từ đầu tới cuối: ' + ' → '.join(steps) + f" · nguồn {options.get('language','auto')} · giọng {voice} · model {options.get('model_size','medium')}"

    def _video_refresh_production_summary(self, *_):
        from .production_presets import source_bound_options
        options = getattr(self, '_video_auto_options', None)
        if options is None:
            return
        _, needs_confirmation = source_bound_options(options, self.video_source.text().strip(),
                                                     getattr(self, '_video_auto_source_signature', None))
        self.video_auto_summary.setText('Nguồn đã đổi · cần xác nhận lại vùng xóa chữ.' if needs_confirmation else self._video_auto_summary_text(options))

    def _remember_production_options(self, scope, options):
        from .production_presets import save_production_preset
        try:
            save_production_preset(scope, options)
            return True
        except (OSError, ValueError) as exc:
            logging.warning('Không lưu được cấu hình sản xuất %s: %s', scope, exc)
            QMessageBox.warning(self, 'Lưu cấu hình', 'Cấu hình chỉ dùng trong phiên này; không lưu được mẫu: ' + str(exc))
            return False

    def _accept_video_production_options(self, options, source_signature):
        self._video_auto_options = options
        self._video_auto_source_signature = source_signature
        if hasattr(self, 'video_auto_summary'):
            self.video_auto_summary.setText(self._video_auto_summary_text(options))
        saved = self._remember_production_options('video', options)
        self.video_status.setText('Đã lưu mẫu cấu hình · vùng xóa chữ chỉ dùng cho nguồn hiện tại.' if saved else 'Đã áp dụng cấu hình trong phiên này.')

    def _video_configure_production(self):
        from .batch_settings import configure_batch
        from .production_presets import load_production_preset, source_bound_options
        from .media_integrity import source_signature, source_unchanged
        source = self.video_source.text().strip()
        try: stamp = source_signature(source) if source and Path(source).is_file() else None
        except OSError: stamp = None
        initial, _ = source_bound_options(getattr(self, '_video_auto_options', None), source,
                                          getattr(self, '_video_auto_source_signature', None))
        options = configure_batch(self, list_voices(), initial=initial or load_production_preset('video'))
        if options is None:
            return
        if options.get('remove') and (stamp is None or self.video_source.text().strip() != source or not source_unchanged(source, stamp)):
            QMessageBox.warning(self, 'Cấu hình sản xuất', 'Chọn nguồn video ổn định trước khi xác nhận vùng xóa chữ.'); return
        self._accept_video_production_options(options, stamp)

    def _video_start_production(self):
        """Use the same resumable production runner as the Task Center."""
        from .autonomous import Production
        from .batch_production import create_batch
        from .batch_settings import configure_batch, validate_runtime_options
        from .production_presets import load_production_preset, source_bound_options
        from .media_integrity import source_signature, source_unchanged
        source = self.video_source.text().strip()
        if not source or not Path(source).is_file():
            QMessageBox.warning(self, 'Xử lý tự động', 'Chọn video nguồn hợp lệ trước.'); return
        if self._queue_active or self.queue:
            QMessageBox.information(self, 'Xử lý tự động', 'Chờ tác vụ hiện tại hoàn tất.'); return
        try: stamp = source_signature(source)
        except OSError as exc:
            QMessageBox.warning(self, 'Xử lý tự động', str(exc)); return
        subtitle = ''
        if self.video_cues.rowCount():
            choice = QMessageBox.question(self, 'Xử lý tự động', 'Dùng nội dung phụ đề đang chỉnh sửa? Chọn Không để nhận dạng lại từ video. Nếu bật dịch Gemini, phụ đề đang dùng phải là nguyên ngữ để tránh dịch hai lần.', QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel, QMessageBox.Yes)
            if choice == QMessageBox.Cancel: return
            if choice == QMessageBox.Yes:
                try:
                    subtitle = self._video_collect_cues()
                except (ValueError, TypeError) as exc:
                    QMessageBox.warning(self, 'Phụ đề không hợp lệ', str(exc)); return
        path, _ = QFileDialog.getSaveFileName(self, 'Lưu hàng đợi sản xuất', '', 'Hàng đợi (*.json)')
        if not path: return
        path = Path(path).with_suffix('.json')
        options, needs_confirmation = source_bound_options(getattr(self, '_video_auto_options', None), source,
                                                               getattr(self, '_video_auto_source_signature', None))
        if needs_confirmation:
            options = configure_batch(self, list_voices(), initial=options or load_production_preset('video'))
            if options is None: return
            if not source_unchanged(source, stamp):
                QMessageBox.warning(self, 'Xử lý tự động', 'Nguồn video đã thay đổi. Hãy cấu hình lại.'); return
            self._accept_video_production_options(options, stamp)
        try:
            validate_runtime_options(options, list_voices(), self._load_gemini_key)
        except ValueError as exc:
            QMessageBox.warning(self, 'Kiểm tra cấu hình', str(exc)); return
        snapshot = None
        try:
            if path.exists():
                raise FileExistsError('Hàng đợi đã tồn tại; hãy chọn tên mới hoặc tiếp tục hàng đợi cũ.')
            if subtitle:
                from .video_tools import write_ass
                import uuid
                snapshot = path.parent / (path.stem + '.captions.' + uuid.uuid4().hex + '.ass')
                write_ass(subtitle, snapshot)
                subtitle = str(snapshot)
            production_options = dict(options) | {"subtitle_style": self._video_style(), "caption_layout": self._video_caption_policy()}
            if self.video_output_frame.currentData():
                production_options.update(output_frame=tuple(self.video_output_frame.currentData()),frame_fit=self.video_frame_fit.currentData())
            if production_options.get('dub'):
                production_options['dub_speed'] = self.video_dub_rate.value()
                production_options['dub_alignment'] = self.video_dub_alignment.currentData()
                production_options['max_fit_speed'] = self.video_dub_fit_limit.value()
                if self.video_audio_mode.currentData() == 'mix' and self.video_pro_mix.isChecked():
                    from .production_mix import validate_mixer
                    production_options['mixer'] = validate_mixer(dict(music=self.video_mix_music.text().strip() or None,
                        **self._video_mix_gains(), **self._video_mastering_options()), True)
            if self.video_source.text().strip() != source or not source_unchanged(source, stamp):
                raise ValueError('Nguồn video đã thay đổi. Hãy chạy lại.')
            create_batch(str(path), [Production(source, str(path.parent / 'production'), subtitles=subtitle, **production_options)])
        except Exception as exc:
            if snapshot is not None:
                try: snapshot.unlink(missing_ok=True)
                except OSError: logging.warning('Không thể dọn snapshot %s', snapshot)
            QMessageBox.warning(self, 'Xử lý tự động', str(exc)); return
        self._enqueue_media_batch(str(path))

    def _create_media_batch(self):
        from .batch_production import create_batch
        from .autonomous import Production
        files, _ = QFileDialog.getOpenFileNames(self, 'Chọn video', '', 'Video (*.mp4 *.mkv *.mov *.avi *.webm)')
        if not files: return
        path, _ = QFileDialog.getSaveFileName(self, 'Lưu hàng đợi mới', '', 'Hàng đợi (*.json)')
        if not path: return
        path = str(Path(path).with_suffix('.json'))
        from .batch_settings import configure_batch
        from .production_presets import load_production_preset
        options = configure_batch(self, list_voices(), initial=load_production_preset('batch'))
        if options is None: return
        self._remember_production_options('batch', options)
        configs = [Production(f, str(Path(path).parent / 'production'), subtitles=str(Path(f).with_suffix('.srt')) if Path(f).with_suffix('.srt').is_file() else '', **options) for f in files]
        try: create_batch(path, configs)
        except Exception as exc:
            QMessageBox.warning(self, 'Hàng đợi', str(exc)); return
        self._enqueue_media_batch(path)

    def _resume_media_batch(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Mở hàng đợi', '', 'Hàng đợi (*.json)')
        if path: self._enqueue_media_batch(path)

    def _inspect_media_batch(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Xem hàng đợi', '', 'Hàng đợi (*.json)')
        if path:
            from .batch_view import show_batch
            show_batch(self, path, resume=self._enqueue_media_batch)

    def _enqueue_media_batch(self, path):
        from .batch_production import run_batch_report,batch_publication
        def show(result):
            status=batch_publication(result)
            lines=[f'{label}: {result.get(key,0)}' for key,label in
                   [('completed','Đã xuất'),('failed','Lỗi'),('paused','Tạm dừng'),('queued','Đang chờ'),('running','Đang chạy'),('review','Cần duyệt/thiếu bằng chứng')]]
            QMessageBox.information(self,'Kết quả hàng loạt',status['outcome_label']+'\n'+'\n'.join(lines)+'\nMở Chi tiết batch để kiểm tra từng video.')
            return status
        self.enqueue(run_batch_report,path,cancel=self.cancel_event,
                     progress=lambda d,t,s:self.progress_signal.emit(d,t,s),success=show)

    def _show_task_detail(self):
        """Explain the selected history row without inventing replay actions."""
        if not hasattr(self, 'task_detail'):
            return
        row = self.task_history.currentRow() if hasattr(self, 'task_history') else -1
        records = getattr(self, '_task_records', [])
        if row < 0 or row >= len(records):
            self.task_detail.setText('Chọn một tác vụ để xem ý nghĩa trạng thái và bước tiếp theo.')
            return
        record = records[row]
        status = str(record.get('status') or 'Chưa rõ')
        explanation = str(record.get('explanation') or 'Chưa có giải thích chi tiết.')
        next_step = str(record.get('next_step') or 'Mở chức năng gốc để kiểm tra nhật ký.')
        note = str(record.get('output_path') or '')
        self.task_detail.setText(f'Trạng thái: {status}\n{explanation}\nBước tiếp theo: {next_step}' + (f'\nGhi chú: {note}' if note else ''))

    def _refresh_tasks(self):
        if not hasattr(self, 'task_history'):
            return
        active = bool(getattr(self, '_queue_active', False))
        queued = len(getattr(self, 'queue', []))
        summary = f'Đang chạy: {int(active)}  ·  Chờ: {queued}  ·  Lịch sử: 60 mục gần nhất'
        if active and getattr(self, '_task_started_at', None) is not None:
            from .task_dashboard import elapsed_label
            summary += ' · ' + elapsed_label(self._task_started_at, getattr(self, '_task_admitted_at', None), time.monotonic())
        if self.task_summary.text() != summary:
            self.task_summary.setText(summary)
        cancelling = active and self.cancel_event.is_set()
        if hasattr(self, "stop_task"):
            self.stop_task.setEnabled(active and not cancelling)
        if not active or cancelling: self.task_live.setToolTip('')
        if cancelling:
            self.task_live.setText('Đã yêu cầu dừng · đang chờ tác vụ kết thúc')
        elif active:
            message = self.statusBar().currentMessage()
            self.task_live.setText('Đang chạy · ' + message.split(' · Worker RSS', 1)[0])
            self.task_live.setToolTip(message)
        else:
            self.task_live.setText('Không có tác vụ đang chạy')
        if hasattr(self, 'progress_bar'):
            self.task_progress.setRange(self.progress_bar.minimum(), self.progress_bar.maximum())
            self.task_progress.setFormat(self.progress_bar.format())
            self.task_progress.setValue(self.progress_bar.value())
            self.task_progress.setToolTip(self.progress_bar.toolTip())
        if not self.task_history.isVisible():
            return
        from .task_dashboard import TaskSnapshotWorker
        worker = getattr(self, '_task_snapshot_worker', None)
        if worker is None:
            worker = self._task_snapshot_worker = TaskSnapshotWorker()
        key = (str(self.preferences.get('export_dir') or EXPORT_DIR), bool(getattr(self, '_active_task_name', None)))
        try:
            snapshot = worker.poll(key)
        except Exception as exc:
            self.task_summary.setToolTip(f'Không đọc được dữ liệu tác vụ: {exc}')
            snapshot = None
        worker.start(key)
        if snapshot is None:
            return
        short_details, full_details, warnings, records = snapshot
        self.task_resources.setText(short_details + (' · Cần kiểm tra tài nguyên' if warnings else ''))
        self.task_resources.setToolTip(full_details + ('\n' + '\n'.join(warnings) if warnings else ''))
        self.task_summary.setToolTip('')
        fingerprint = tuple(tuple(str(record.get(key) or '') for key in ('kind', 'status', 'created_at', 'output_path', 'explanation', 'next_step')) for record in records)
        if fingerprint == getattr(self, '_task_history_fingerprint', None):
            return
        self._task_records = list(records)
        self.task_history.setUpdatesEnabled(False)
        try:
            self.task_history.setRowCount(len(records))
            for row, record in enumerate(records):
                for col, key in enumerate(('kind', 'status', 'created_at', 'output_path')):
                    value = str(record.get(key) or '')
                    cell = QTableWidgetItem(value)
                    guidance = str(record.get('explanation') or '') + ('\nBước tiếp theo: ' + str(record.get('next_step')) if record.get('next_step') else '')
                    cell.setToolTip(value + ('\n\n' + guidance if guidance else ''))
                    self.task_history.setItem(row, col, cell)
        finally:
            self.task_history.setUpdatesEnabled(True)
        self._task_history_fingerprint = fingerprint
        if records and self.task_history.currentRow() < 0:
            self.task_history.selectRow(0)
        self._show_task_detail()

    def _projects_tab(self):
        w=QWidget();layout=QVBoxLayout(w)
        layout.addWidget(QLabel('Dự án và lịch sử xử lý được lưu cục bộ. Các đoạn TTS có thể tái sử dụng khi chạy lại cùng cấu hình.'))
        self.projects_list=QListWidget();layout.addWidget(self.projects_list)
        self.projects_list.itemDoubleClicked.connect(self.open_history_item)
        layout.addWidget(QLabel('Nhấp đúp vào lịch sử âm thanh để nghe thử.'))
        b=QPushButton('Làm mới danh sách');b.clicked.connect(self.refresh_projects);layout.addWidget(b)
        self.refresh_projects()
        return w

    def open_history_item(self,item):
        text=item.text()
        if text.startswith('LỊCH SỬ'):
            path=text.rsplit('  ·  ',1)[-1]
            if Path(path).is_file():
                try:self.preview_audio(path)
                except Exception as exc:QMessageBox.warning(self,'Xem trước',str(exc))

    def refresh_projects(self):
        self.projects_list.clear()
        for p in list_projects():self.projects_list.addItem('DỰ ÁN  '+p['name']+'  ·  '+p['voice'])
        for j in list_jobs(60):self.projects_list.addItem('LỊCH SỬ  '+j['kind']+'  ·  '+j['status']+'  ·  '+str(j['output_path']))

    def _choose_folder(self, widget):
        selected = QFileDialog.getExistingDirectory(self, 'Chọn thư mục', widget.text())
        if selected: widget.setText(selected)

    def _settings_tab(self):
        w = QWidget(); layout = QVBoxLayout(w)
        intro = QLabel('Giao diện · Lưu trữ · Model & môi trường'); intro.setWordWrap(True); layout.addWidget(intro)
        self.model_center_toggle = QToolButton()
        self.model_center_toggle.setText('Model & môi trường')
        self.model_center_toggle.setToolTip('Mở hoặc thu gọn quản lý model, thư viện và môi trường')
        self.model_center_toggle.setCheckable(True)
        self.model_center_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.model_center_toggle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.model_center_toggle.setMinimumHeight(31)
        self.model_center_toggle.setProperty('studioRole', 'secondary')
        layout.addWidget(self.model_center_toggle)
        model_center = QFrame()
        model_center.setObjectName('modelCenterBody')
        center_layout = QVBoxLayout(model_center)
        center_layout.setContentsMargins(8, 6, 8, 8)
        center_layout.setSpacing(6)
        def toggle_model_center(opened):
            model_center.setVisible(opened)
            self.model_center_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)
            self._ui_settings.setValue('model_center_open', opened)
            if opened:
                self._refresh_whisper_models()
                self._refresh_sherpa()
        try:
            opened = self._ui_settings.value('model_center_open', False, type=bool)
        except (TypeError, ValueError, RuntimeError):
            opened = False
        if os.getenv('VNVOICE_SAFE_START') == '1': opened = False
        self.model_center_toggle.setChecked(opened)
        model_center.setVisible(opened)
        self.model_center_toggle.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)
        self.model_center_toggle.toggled.connect(toggle_model_center)
        version_button = QPushButton('Thông tin phiên bản')
        version_button.setToolTip('Phiên bản và đường dẫn mã thực tế đang chạy.')
        def show_version():
            from .release_info import active_install_report
            report = active_install_report()
            dialog = QMessageBox(self)
            dialog.setWindowTitle('Thông tin phiên bản')
            dialog.setTextFormat(Qt.PlainText)
            dialog.setText(report)
            copy = dialog.addButton('Sao chép', QMessageBox.ActionRole)
            dialog.addButton(QMessageBox.Close)
            dialog.exec()
            if dialog.clickedButton() == copy:
                QApplication.clipboard().setText(report)
        version_button.clicked.connect(show_version)
        diagnostics_button = QPushButton('Kiểm tra môi trường')
        diagnostics_button.setToolTip('Kiểm tra thư viện và công cụ, không tải hoặc suy luận AI.')
        diagnostics_button.clicked.connect(lambda: QMessageBox.information(self, 'Kiểm tra môi trường', _vnvoice_environment_report()))
        center_layout.addWidget(_RecognitionActions(version_button, diagnostics_button))
        setup_tools = QGroupBox('Công cụ & thư viện')
        setup_form = QFormLayout(setup_tools); setup_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        setup_choice = QComboBox()
        from .setup_catalog import SETUP_COMMANDS
        for label, command, hint in SETUP_COMMANDS:
            setup_choice.addItem(label, command)
            setup_choice.setItemData(setup_choice.count()-1, hint, Qt.ToolTipRole)
        setup_form.addRow('Thành phần', setup_choice)
        copy_setup = QPushButton('Sao chép lệnh PowerShell')
        copy_setup.setToolTip('Đóng VNVoice trước khi cài hoặc sửa thư viện. Chạy lệnh trong thư mục mã nguồn; không tự thay đổi môi trường đang chạy.')
        def copy_setup_command():
            from .setup_catalog import powershell_command
            project = Path(__file__).resolve().parents[2]
            command = powershell_command(project, setup_choice.currentData())
            if command is None:
                QMessageBox.information(self, 'Cài đặt', 'Không tìm thấy script trong bản này. Hãy dùng ZIP mã nguồn hoặc bộ cài tương ứng.'); return
            QApplication.clipboard().setText(command)
            QMessageBox.information(self, 'Cài đặt', 'Đã sao chép lệnh. Đóng VNVoice, mở PowerShell và dán lệnh để chạy.')
        copy_setup.clicked.connect(copy_setup_command); setup_form.addRow(copy_setup)
        center_layout.addWidget(setup_tools)
        center_layout.addWidget(self.asr_model_panel)
        music_group=QGroupBox("ACE-Step"); music_layout=QVBoxLayout(music_group); music_layout.addWidget(self.music_model_panel); center_layout.addWidget(music_group)
        layout.addWidget(model_center)
        from .resource_runtime import set_performance_profile, cpu_budget
        perf = QGroupBox('Hiệu năng CPU')
        perf_form = QFormLayout(perf)
        perf_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        perf_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.performance_combo = QComboBox()
        for label, key in [('Tiết kiệm', 'eco'), ('Cân bằng', 'balanced'), ('Hiệu suất cao', 'performance')]:
            self.performance_combo.addItem(label, key)
        self.performance_combo.setCurrentIndex(max(0, self.performance_combo.findData(self._ui_settings.value('performance_profile', 'balanced'))))
        perf_info = QLabel()
        def update_performance():
            key = self.performance_combo.currentData()
            set_performance_profile(key)
            self._ui_settings.setValue('performance_profile', key)
            perf_info.setText(f'Ngân sách CPU: {cpu_budget()} luồng · áp dụng cho tác vụ khởi tạo tiếp theo')
        self.performance_combo.currentIndexChanged.connect(update_performance)
        update_performance()
        perf_form.addRow('Chế độ:', self.performance_combo)
        perf_info.setWordWrap(True)
        perf_form.addRow(perf_info)
        resource_note = QLabel('Bảo vệ RAM tự động · luôn bật.\nTTS Adaptive · RAM Balanced · model cache Balanced.')
        resource_note.setToolTip('TTS Adaptive · RAM Balanced · model cache Balanced. Với máy 8 GB: ngưỡng RAM khả dụng 1 GiB khi model đã nạp, 2 GiB khi nạp mới; cache giữ tối đa 20–30 giây khi RAM khả dụng đủ rộng và thu hồi sớm khi áp lực tăng. Kiểm tra tại ranh giới suy luận, giữ checkpoint nếu tác vụ hỗ trợ. VieNeu chạy ONNX/CPU, không tự giảm chất lượng âm thanh.')
        resource_note.setWordWrap(True)
        perf_form.addRow(resource_note)
        layout.addWidget(perf)
        storage = QGroupBox('Cache nhận dạng · Lưu trữ')
        storage_form = QFormLayout(storage)
        storage_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        storage_summary = QLabel('Chưa thống kê'); storage_summary.setWordWrap(True)
        storage_form.addRow(storage_summary)
        quota = QSpinBox(); quota.setRange(0, 1024); quota.setValue(128); quota.setSuffix(' MiB')
        quota.setToolTip('Giới hạn mềm dùng chung cho PCM, bằng chứng ASR và embedding Sherpa. Không áp dụng tự động.')
        storage_form.addRow('Dung lượng giữ lại', quota)
        scan_storage = QPushButton('Thống kê'); trim_storage = QPushButton('Dọn theo giới hạn')
        storage_form.addRow(scan_storage, trim_storage)
        def storage_action(trim=False):
            if self._queue_active or self.queue:
                QMessageBox.information(self, 'Cache', 'Chờ tác vụ hiện tại hoàn tất.'); return
            if trim and QMessageBox.question(self, 'Dọn cache', 'Chỉ dọn bằng chứng nhận dạng có thể tạo lại. Không xóa checkpoint lồng tiếng, dự án hay model. Tiếp tục?') != QMessageBox.Yes:
                return
            from .storage_director import manage_storage
            from .speaker_diarization import _root
            speaker_dir = Path(os.environ.get('VNVOICE_SPEAKER_CACHE', str(_root() / 'data' / 'speaker_cache')))
            def done(report):
                parts = [f'{name}: {size/1024**2:.1f} MiB' for name,size in report['categories'].items()]
                parts.append(f"Tổng: {report['total']/1024**2:.1f} MiB · Đã dọn: {report['removed']} file · Bỏ qua: {report['skipped']}")
                if report['errors']: parts.append('Quét chưa đủ; không dọn nếu kiểm tra ban đầu lỗi.')
                if report['limit'] is not None and report['total'] > report['limit']: parts.append('Chưa đạt giới hạn mềm.')
                storage_summary.setText('\n'.join(parts))
            self.enqueue(manage_storage, PROJECT_DIR, speaker_dir, limit_bytes=quota.value()*1024**2 if trim else None, cancel=self.cancel_event, success=done)
        scan_storage.clicked.connect(lambda: storage_action(False))
        trim_storage.clicked.connect(lambda: storage_action(True))
        layout.addWidget(storage)
        appearance = QGroupBox('Giao diện')
        form = QFormLayout(appearance)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.theme_combo = QComboBox()
        for key, name in THEME_NAMES.items(): self.theme_combo.addItem(name, key)
        self._custom_theme_draft = dict(self.preferences.get('custom_theme', {}))
        self.theme_combo.setCurrentIndex(max(0, self.theme_combo.findData(self.preferences['theme'])))
        self.theme_combo.currentIndexChanged.connect(self._preview_theme_choice)
        form.addRow('Chế độ:', self.theme_combo)
        theme_buttons = []
        for label, action in (('Tùy chỉnh màu…', self._edit_custom_theme), ('Nhập theme…', self._import_theme), ('Xuất theme…', self._export_theme)):
            btn=QPushButton(label); btn.setProperty('studioRole','secondary'); btn.clicked.connect(action); theme_buttons.append(btn)
        form.addRow(_RecognitionActions(*theme_buttons))
        self.theme_preview_label=QLabel('Chọn bảng màu để xem trước trực tiếp. Nhấn Lưu cài đặt để ghi nhớ.')
        self.theme_preview_label.setWordWrap(True)
        self.theme_preview_label.setMinimumWidth(0)
        self.theme_preview_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        form.addRow(self.theme_preview_label)
        color_row = QHBoxLayout()
        self.font_color = QLineEdit(self.preferences['font_color'])
        self.font_color.setPlaceholderText('Tự động theo giao diện')
        color_row.addWidget(self.font_color)
        color_button = QPushButton('Chọn màu chữ')
        color_button.clicked.connect(self._pick_font_color)
        color_row.addWidget(color_button)
        reset = QPushButton('Mặc định'); reset.clicked.connect(lambda:self.font_color.setText(''))
        color_row.addWidget(reset)
        form.addRow('Màu chữ:', color_row)
        wallpaper_row = QHBoxLayout()
        self.wallpaper_edit = QLineEdit(self.preferences['wallpaper'])
        self.wallpaper_edit.setPlaceholderText('Không dùng hình nền')
        wallpaper_row.addWidget(self.wallpaper_edit)
        pick = QPushButton('Chọn ảnh'); pick.clicked.connect(self._pick_wallpaper)
        wallpaper_row.addWidget(pick)
        clear = QPushButton('Xóa'); clear.clicked.connect(lambda:self.wallpaper_edit.clear())
        wallpaper_row.addWidget(clear)
        form.addRow('Ảnh nền:', wallpaper_row)
        self._appearance_timer = QTimer(self)
        self._appearance_timer.setSingleShot(True)
        self._appearance_timer.setInterval(120)
        self._appearance_timer.timeout.connect(self._preview_appearance)
        self.button_finish_combo = QComboBox()
        for key, label in FINISHES.items(): self.button_finish_combo.addItem(label, key)
        self.button_finish_combo.setCurrentIndex(max(0, self.button_finish_combo.findData(self.preferences['button_finish'])))
        self.button_finish_combo.currentIndexChanged.connect(self._queue_appearance_preview)
        self.button_finish_combo.setToolTip('Hiệu ứng tĩnh cho nút, tab được chọn và thanh điều hướng; Matte để tắt.')
        form.addRow('Hiệu ứng bề mặt:', self.button_finish_combo)
        self.button_strength_spin = QSpinBox(); self.button_strength_spin.setRange(0, 100); self.button_strength_spin.setSuffix('%')
        self.button_strength_spin.setValue(self.preferences['button_strength'])
        self.button_strength_spin.valueChanged.connect(self._queue_appearance_preview)
        form.addRow('Cường độ hiệu ứng:', self.button_strength_spin)
        self.button_radius_spin = QSpinBox(); self.button_radius_spin.setRange(3, 12); self.button_radius_spin.setSuffix(' px')
        self.button_radius_spin.setValue(self.preferences['button_radius'])
        self.button_radius_spin.valueChanged.connect(self._queue_appearance_preview)
        form.addRow('Bo góc nút:', self.button_radius_spin)
        self.opacity_sliders = {}
        for key, label, minimum, tip in (
            ('panel_opacity', 'Độ đậm lớp nền:', 35, 'Giảm để nhìn rõ ảnh nền trong ứng dụng; chữ không bị làm mờ.'),
            ('window_opacity', 'Độ đậm cửa sổ:', 55, 'Giảm để nhìn thấy desktop phía sau; cả chữ và video cũng sẽ mờ theo.'),
        ):
            row = QHBoxLayout()
            slider = QSlider(Qt.Horizontal)
            slider.setRange(minimum, 100)
            slider.setValue(self.preferences[key])
            slider.setToolTip(tip)
            value = QLabel(f'{slider.value()}%')
            value.setMinimumWidth(48)
            row.addWidget(slider, 1); row.addWidget(value)
            self.opacity_sliders[key] = slider
            slider.valueChanged.connect(lambda n, v=value: v.setText(f'{n}%'))
            if key == "window_opacity":
                slider.valueChanged.connect(lambda n: self.setWindowOpacity(n / 100.0))
            else:
                slider.valueChanged.connect(self._queue_appearance_preview)
                slider.sliderReleased.connect(self._flush_appearance_preview)
            form.addRow(label, row)
        restore = QPushButton('Khôi phục độ đậm 100%')
        restore.clicked.connect(lambda: [slider.setValue(100) for slider in self.opacity_sliders.values()])
        form.addRow('', restore)
        self.wallpaper_edit.editingFinished.connect(self._preview_appearance)
        self.wallpaper_edit.textChanged.connect(self._queue_appearance_preview)

        layout.addWidget(appearance)
        storage = QGroupBox('Thư mục lưu trữ')
        folder_form = QFormLayout(storage)
        folder_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        folder_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        folder_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        folder_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.folder_edits = {}
        for key, label in [('voice_dir','Thư viện giọng'),('export_dir','File xuất'),('audiobook_dir','Audiobook')]:
            row = QHBoxLayout()
            edit = QLineEdit(self.preferences[key]); row.addWidget(edit,1)
            choose = QPushButton('Duyệt…'); choose.clicked.connect(lambda checked=False, e=edit:self._choose_folder(e))
            row.addWidget(choose)
            folder_form.addRow(label+':',row)
            self.folder_edits[key] = edit
        layout.addWidget(storage)
        models_group = QGroupBox('Whisper')
        models_layout = QVBoxLayout(models_group)
        self.whisper_model_status = QTableWidget(0, 3)
        self.whisper_model_status.setHorizontalHeaderLabels(['Model', 'Trạng thái', 'Dung lượng'])
        self.whisper_model_status.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.whisper_model_status.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.whisper_model_status.verticalHeader().hide()
        self.whisper_model_status.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.whisper_model_status.setMinimumHeight(190)
        self.whisper_model_status.setMaximumHeight(245)
        self.whisper_inventory_summary = QLabel()
        self.whisper_inventory_summary.setWordWrap(True)
        models_layout.addWidget(self.whisper_inventory_summary)
        models_layout.addWidget(self.whisper_model_status)
        model_actions = QHBoxLayout()
        self.model_install_choice = QComboBox()
        for model_name in ('tiny','base','small','medium','large-v3-turbo','large-v3'):
            self.model_install_choice.addItem(model_name, model_name)
            from .model_manager import MODEL_HINTS
            self.model_install_choice.setItemData(self.model_install_choice.count()-1, MODEL_HINTS[model_name], Qt.ToolTipRole)
        self.model_install_choice.setCurrentIndex(self.model_install_choice.findData('large-v3-turbo'))
        model_actions.addWidget(self.model_install_choice, 1)
        refresh_models = QPushButton('Quét lại mô hình')
        refresh_models.clicked.connect(self._refresh_whisper_models)
        install_model = QPushButton('Tải mô hình đã chọn')
        install_model.setToolTip('Cần Internet, chỉ tải sau khi bạn xác nhận. Có thể tốn vài GB.')
        install_model.clicked.connect(self._download_selected_whisper)
        models_layout.addLayout(model_actions)
        models_layout.addWidget(_CompactCommandBar(refresh_models, install_model))
        self.whisper_model_status.cellClicked.connect(lambda row, col: self.model_install_choice.setCurrentIndex(row))
        center_layout.addWidget(models_group)
        self.whisper_inventory_summary.setText('Mở quản lý model để quét danh sách.')
        sherpa_group = QGroupBox('Sherpa-ONNX')
        sherpa_layout = QVBoxLayout(sherpa_group)
        self.sherpa_status = QLabel(); self.sherpa_status.setWordWrap(True)
        sherpa_layout.addWidget(self.sherpa_status)
        actions = QHBoxLayout()
        self.sherpa_variant = QComboBox(); self.sherpa_variant.addItems(['fp32', 'int8'])
        actions.addWidget(self.sherpa_variant)
        sherpa_commands=[]
        for label, callback in [('Chọn thư mục', self._choose_sherpa_root), ('Quét lại', self._refresh_sherpa), ('Tải model', self._install_sherpa)]:
            button = QPushButton(label); button.clicked.connect(callback); sherpa_commands.append(button)
        sherpa_layout.addLayout(actions)
        sherpa_layout.addWidget(_CompactCommandBar(*sherpa_commands)); center_layout.addWidget(sherpa_group)
        self.sherpa_status.setText('Chưa quét model.')
        if opened:
            self._refresh_whisper_models()
            self._refresh_sherpa()
        audit_group = QGroupBox('Kiểm tra model & môi trường')
        audit_layout = QVBoxLayout(audit_group)
        audit_hint = QLabel('Kiểm tra cache Hugging Face, cách ly và khôi phục model có xác nhận. Không tự động xóa.')
        audit_hint.setWordWrap(True)
        audit_layout.addWidget(audit_hint)
        audit_button = QPushButton('Kiểm tra model & thư viện')
        audit_button.clicked.connect(self._audit_shared_model_cache)
        audit_layout.addWidget(audit_button)
        center_layout.addWidget(audit_group)
        local_api=QGroupBox('Nâng cao · API cục bộ (tùy chọn)')
        local_api.setCheckable(True)
        local_api.setChecked(False)
        local_api_layout=QVBoxLayout(local_api)
        api_body = self._api_tab()
        local_api_layout.addWidget(api_body)
        api_body.setVisible(False)
        local_api.toggled.connect(api_body.setVisible)
        layout.addWidget(local_api)
        layout.addWidget(QLabel('Thay đổi thư mục không tự chuyển dữ liệu cũ. Hãy sao lưu trước khi di chuyển thư viện.'))
        apply_button = QPushButton('✓ Lưu và áp dụng cài đặt')
        apply_button.clicked.connect(self._save_settings)
        layout.addWidget(apply_button)
        layout.addStretch(1)
        return w

    def _audit_shared_model_cache(self):
        from .model_cache_audit import audit_environment, format_report
        from .model_quarantine import quarantine, restore, purge
        def show_report(result):
            dialog = QDialog(self)
            dialog.setWindowTitle('Quản lý model & môi trường')
            dialog.resize(820, 580)
            panel = QVBoxLayout(dialog)
            cache = result['cache']
            tabs = QTabWidget(dialog)
            panel.addWidget(tabs)
            table = QTableWidget(0, 3, tabs)
            table.setHorizontalHeaderLabels(['Model', 'GiB', 'Trạng thái'])
            table.setSelectionBehavior(QAbstractItemView.SelectRows)
            table.setSelectionMode(QAbstractItemView.SingleSelection)
            table.setEditTriggers(QAbstractItemView.NoEditTriggers)
            table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
            table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
            repos = cache['repos']
            table.setRowCount(len(repos))
            for i, r in enumerate(repos):
                for j, value in enumerate((r['name'], f"{r['bytes']/2**30:.3f}", r['status'])):
                    cell = QTableWidgetItem(value)
                    cell.setToolTip(r['path'])
                    table.setItem(i, j, cell)
            tabs.addTab(table, 'Model HF')
            held = result.get('quarantine', [])
            history = QTableWidget(len(held), 3, tabs)
            history.setHorizontalHeaderLabels(['Model cách ly', 'GiB', 'Trạng thái'])
            history.setSelectionBehavior(QAbstractItemView.SelectRows)
            history.setSelectionMode(QAbstractItemView.SingleSelection)
            history.setEditTriggers(QAbstractItemView.NoEditTriggers)
            history.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
            for i, r in enumerate(held):
                for j, value in enumerate((r['name'], '—' if r.get('bytes') is None else f"{r['bytes']/2**30:.3f}", {'ready':'Có thể khôi phục','conflict':'Đã có model đích','no_payload':'Không có dữ liệu cách ly','invalid':'Không hợp lệ','purged':'Đã xóa','purge_interrupted':'Xóa gián đoạn – kiểm tra thủ công'}.get(r['status'], r['status']))):
                    cell = QTableWidgetItem(value)
                    cell.setToolTip(r['path'])
                    history.setItem(i, j, cell)
            tabs.addTab(history, 'Cách ly')
            view = QPlainTextEdit(tabs)
            view.setReadOnly(True)
            view.setPlainText(format_report(result))
            tabs.addTab(view, 'Báo cáo & thư viện')
            deps = result.get('dependencies', {})
            packages = deps.get('packages', [])
            dependency_table = QTableWidget(len(packages), 3, tabs)
            dependency_table.setHorizontalHeaderLabels(['Thư viện', 'Phiên bản', 'Phân loại'])
            dependency_table.setSelectionBehavior(QAbstractItemView.SelectRows)
            dependency_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
            dependency_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
            dependency_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
            for i, r in enumerate(packages):
                for j, value in enumerate((r['name'], r['version'], r['status'])):
                    dependency_table.setItem(i, j, QTableWidgetItem(value))
            tabs.addTab(dependency_table, 'Phụ thuộc')
            impact_button = QPushButton('Mô phỏng gỡ thư viện')
            duplicate_button = QPushButton('Tìm model trùng')
            pip_info = QPushButton('Kiểm tra cache pip')
            pip_purge = QPushButton('Dọn cache pip')
            def show_impact():
                from .dependency_audit import removal_impact
                selected = [packages[x.row()]['name'] for x in dependency_table.selectionModel().selectedRows()]
                r = removal_impact(deps, selected)
                lines = [r['policy'], 'Đã chọn: ' + ', '.join(r['selected']),
                         'Được bảo vệ: ' + ', '.join(r['protected']),
                         'Gói phụ thuộc bị ảnh hưởng: ' + ', '.join(r['affected']),
                         'Không rõ: ' + ', '.join(r['unknown']),
                         'Cảnh báo: ' + '; '.join(r['warnings'])]
                QMessageBox.information(dialog, 'Mô phỏng tác động', '\n'.join(lines))
            def choose_pip(action):
                from .cache_cleanup import pip_cache
                confirmation = ''
                if action == 'purge':
                    confirmation, ok = QInputDialog.getText(dialog, 'Dọn cache pip',
                        'Xóa bộ cài cache pip dùng chung, không gỡ thư viện. Có thể phải tải lại khi cài offline. Nhập PURGE PIP để xác nhận.')
                    if not ok or confirmation != 'PURGE PIP': return
                pending.append((lambda _arg, _path: pip_cache(action, confirmation=confirmation), None))
                dialog.accept()
            def choose_duplicates():
                from .model_duplicates import audit_duplicates, format_duplicates
                folder = QFileDialog.getExistingDirectory(dialog, 'Chọn thư mục model cần đối chiếu', cache['path'])
                if not folder: return
                roots = [folder] + [r['path'] for r in cache['repos'] if r['type'] == 'model']
                pending.append((lambda _arg, _path: format_duplicates(audit_duplicates(roots)), None))
                dialog.accept()
            duplicate_button.clicked.connect(choose_duplicates)
            impact_button.clicked.connect(show_impact)
            pip_info.clicked.connect(lambda: choose_pip('info'))
            pip_purge.clicked.connect(lambda: choose_pip('purge'))
            panel.addWidget(_CompactCommandBar(impact_button, duplicate_button, pip_info, pip_purge))

            hint = QLabel('Đóng ứng dụng AI khác và không chạy tác vụ VNVoice khi di chuyển cache. Cách ly cùng ổ đĩa chưa giải phóng dung lượng.')
            hint.setWordWrap(True)
            panel.addWidget(hint)
            move = QPushButton('Cách ly model đã chọn')
            undo = QPushButton('Khôi phục model đã chọn')
            delete = QPushButton('Xóa vĩnh viễn')
            close = QPushButton('Đóng')
            panel.addWidget(_CompactCommandBar(move, undo, delete, close))
            pending = []
            def eligible():
                i = table.currentRow()
                return tabs.currentIndex() == 0 and 0 <= i < len(repos) and repos[i]['type'] == 'model' and not repos[i]['status'].startswith('Bảo vệ') and not cache['warnings']
            def restorable():
                i = history.currentRow()
                return tabs.currentIndex() == 1 and 0 <= i < len(held) and held[i]['status'] == 'ready'
            def refresh_buttons(*_):
                move.setEnabled(eligible())
                undo.setEnabled(restorable())
                delete.setEnabled(restorable() and not cache['warnings'])
            def choose_move():
                if not eligible(): return
                r = repos[table.currentRow()]
                if QMessageBox.question(dialog, 'Xác nhận cách ly', f"{r['name']}\n{r['path']}\n\nCó thể được ứng dụng khác sử dụng. Bạn đã đóng các ứng dụng AI và muốn cách ly?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes: return
                pending.append((quarantine, 'models--' + r['name'].replace('/', '--')))
                dialog.accept()
            def choose_restore():
                if not restorable(): return
                r = held[history.currentRow()]
                if QMessageBox.question(dialog, 'Xác nhận khôi phục', f"Khôi phục {r['name']}? Không ghi đè model hiện có.", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes: return
                pending.append((restore, r['id']))
                dialog.accept()
            def choose_purge():
                if not restorable() or cache['warnings']: return
                r = held[history.currentRow()]
                name = r['name']
                text, ok = QInputDialog.getText(dialog, 'Xóa vĩnh viễn model',
                    f'Không thể khôi phục. Đóng các ứng dụng AI trước khi xóa.\nNhập chính xác tên repository:\n{name}')
                if not ok or text != name: return
                pending.append((lambda token, path: purge(token, path, confirmation=text), r['id']))
                dialog.accept()
            delete.clicked.connect(choose_purge)
            move.clicked.connect(choose_move)
            undo.clicked.connect(choose_restore)
            close.clicked.connect(dialog.reject)
            tabs.currentChanged.connect(refresh_buttons)
            table.itemSelectionChanged.connect(refresh_buttons)
            history.itemSelectionChanged.connect(refresh_buttons)
            refresh_buttons()
            dialog.exec()
            if pending:
                fn, arg = pending[0]
                def show_action_result(value):
                    output = QDialog(self)
                    output.setWindowTitle('Kết quả quản lý model')
                    output.resize(820, 580)
                    layout = QVBoxLayout(output)
                    text = QPlainTextEdit(output)
                    text.setReadOnly(True)
                    text.setPlainText(str(value))
                    layout.addWidget(text)
                    close_result = QPushButton('Đóng', output)
                    close_result.clicked.connect(output.accept)
                    layout.addWidget(close_result)
                    output.exec()
                self._run_async(fn, arg, cache['path'], success=show_action_result)
        self._run_async(audit_environment, success=show_report)

    def _refresh_sherpa(self):
        from .sherpa_models import model_root, missing
        absent = missing()
        self.sherpa_status.setText('Thiếu: ' + ', '.join(absent) if absent else 'Đủ file · chưa thử suy luận')
        self.sherpa_status.setToolTip(str(model_root()))

    def _choose_sherpa_root(self):
        from .sherpa_models import model_root, set_root
        if self.thread is not None and self.thread.isRunning(): return
        folder = QFileDialog.getExistingDirectory(self, 'Thư mục model dùng chung', str(model_root()))
        if folder:
            try: set_root(folder); self._refresh_sherpa()
            except Exception as exc: QMessageBox.warning(self, 'Sherpa', str(exc))

    def _install_sherpa(self):
        from .sherpa_models import install
        if self.thread is not None and self.thread.isRunning(): return
        if QMessageBox.question(self, 'Sherpa', 'Tải model chính thức từ GitHub?') != QMessageBox.Yes: return
        self._run_async(install, self.sherpa_variant.currentText(), cancel=self.cancel_event,
                        progress=lambda d,t,p: self.progress_signal.emit(int(d//1024), int(t//1024), p),
                        success=lambda *_: self._refresh_sherpa())

    def _refresh_whisper_models(self):
        from .model_manager import inventory, inventory_summary, model_display
        items = inventory()
        summary = inventory_summary(items)
        self.whisper_inventory_summary.setText(f"{summary['ready']}/{summary['total']} đủ file · {summary['bytes']/1048576:.0f} MiB" + ('' if summary['scan_complete'] else ' · Quét chưa đủ'))
        self.whisper_inventory_summary.setToolTip('Dung lượng logic của file Whisper, không phải dung lượng vật lý trên đĩa. Đủ file chưa có nghĩa đã thử suy luận.')
        self.whisper_model_status.setRowCount(len(items))
        for row, item in enumerate(items):
            status, hint = model_display(item)
            for col, value in enumerate((item['name'], status, f"{item['bytes']/1048576:.0f} MiB")):
                cell = QTableWidgetItem(value)
                cell.setToolTip(hint)
                self.whisper_model_status.setItem(row, col, cell)

    def _download_selected_whisper(self):
        name = self.model_install_choice.currentData()
        reply = QMessageBox.question(self, 'Tải mô hình Whisper',
            f'Tải {name} từ Internet vào thư mục models/whisper/{name}?\n\n'
            'Có thể cần vài GB và mất nhiều thời gian. Giao diện vẫn hoạt động trong lúc tải.',
            QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        from .model_manager import download_whisper
        from PySide6.QtCore import QTimer
        if self._queue_active or self.queue:
            QMessageBox.information(self, "Whisper", "Vui lòng đợi hàng đợi hoàn tất trước khi tải model.")
            return
        self._model_download_name = name
        self._model_download_last_bytes = 0
        self._model_download_last_poll = __import__('time').monotonic()
        if not hasattr(self, '_model_download_timer'):
            self._model_download_timer = QTimer(self)
            self._model_download_timer.setInterval(750)
            self._model_download_timer.timeout.connect(self._poll_model_download)
        self._model_download_timer.start()
        self._run_async(download_whisper, name, allow_network=True,
                        success=lambda *_: self._refresh_whisper_models())

    def _poll_model_download(self):
        from .model_manager import download_status
        import time
        try:
            info = download_status(self._model_download_name)
            mib = info['bytes'] / 1048576
            now = time.monotonic()
            elapsed = max(0.001, now - self._model_download_last_poll)
            speed = max(0, info['bytes'] - self._model_download_last_bytes) / elapsed / 1048576
            self._model_download_last_bytes = info['bytes']
            self._model_download_last_poll = now
            if info['ready'] and not info['downloading']:
                self._model_download_timer.stop()
                self._refresh_whisper_models()
                self.statusBar().showMessage(f'Model {info["name"]} sẵn sàng · {mib:.1f} MiB')
            elif info['downloading']:
                self.statusBar().showMessage(
                    f'Đang tải {info["name"]} · đã lưu {mib:.1f} MiB · '
                    f'{speed:.1f} MiB/s trên ổ đĩa · tổng dung lượng chưa xác định')
            elif self.thread is None or not self.thread.isRunning():
                self._model_download_timer.stop()
                self._refresh_whisper_models()
        except (AttributeError, RuntimeError, OSError):
            self._model_download_timer.stop()

    def _selected_theme_palette(self):
        return studio_palette(self.theme_combo.currentData(), self._custom_theme_draft)

    def _edit_custom_theme(self):
        from .studio_palette import HEX
        dialog=QDialog(self); dialog.setWindowTitle('Tùy chỉnh bảng màu'); layout=QFormLayout(dialog)
        labels=('Nền chính','Nền khối','Ô nhập liệu','Đường viền','Nút phụ','Chữ chính','Chữ phụ','Màu chủ đạo')
        initial=palette_values(self._selected_theme_palette()); fields={}; swatches={}
        for key,label in zip(CUSTOM_FIELDS,labels):
            edit=QLineEdit(initial[key]); fields[key]=edit
            row=QHBoxLayout(); row.addWidget(edit,1); pick=QPushButton(); pick.setFixedSize(56,32); swatches[key]=pick
            pick.setAccessibleName('Chọn '+label)
            def choose(_=False, edit=edit):
                c=QColorDialog.getColor(QColor(edit.text()),dialog,'Chọn màu')
                if c.isValid(): edit.setText(c.name())
            pick.clicked.connect(choose); row.addWidget(pick); layout.addRow(label,row)
        preview=QFrame(); preview_layout=QVBoxLayout(preview)
        title=QLabel('VNVoice Studio · Xem trước'); preview_layout.addWidget(title)
        sample=QLineEdit('Large-v3 Turbo'); sample.setReadOnly(True); preview_layout.addWidget(sample)
        actions=QHBoxLayout(); primary=QLabel('Nhận dạng'); secondary=QLabel('Kiểm tra model')
        for x in (primary,secondary): x.setAlignment(Qt.AlignCenter); actions.addWidget(x)
        preview_layout.addLayout(actions); layout.addRow(preview)
        status=QLabel(); status.setWordWrap(True); layout.addRow(status)
        reset=QPushButton('Khôi phục màu ban đầu'); layout.addRow(reset)
        reset.clicked.connect(lambda: [fields[k].setText(v) for k,v in initial.items()])
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); layout.addRow(buttons)
        def validate(*_):
            values={k:e.text().strip() for k,e in fields.items()}
            for k,v in values.items():
                ok=bool(HEX.fullmatch(v)); color=v if ok else '#888888'
                swatches[k].setStyleSheet(f'QPushButton {{background: {color}; border: 2px solid #888888; border-radius: 5px;}}')
                swatches[k].setToolTip(v if ok else 'Mã màu không hợp lệ')
                fields[k].setStyleSheet('' if ok else 'border: 1px solid #dc2626;')
            try:
                p=make_palette(values); status.setText('Độ tương phản chữ đạt tối thiểu 4,5:1.'); buttons.button(QDialogButtonBox.Ok).setEnabled(True)
                preview.setStyleSheet(f'QFrame {{background:{p.background};border:1px solid {p.outline};border-radius:6px;}}')
                title.setStyleSheet(f'color:{p.text};background:{p.surface};padding:6px;')
                sample.setStyleSheet(f'color:{p.text};background:{p.field};border:1px solid {p.outline};padding:5px;')
                primary.setStyleSheet(f'color:{accent_text(p.accent)};background:{p.accent};padding:8px;border-radius:5px;')
                secondary.setStyleSheet(f'color:{p.text};background:{p.secondary};padding:8px;border-radius:5px;')
            except ValueError as exc:
                status.setText(str(exc)); buttons.button(QDialogButtonBox.Ok).setEnabled(False)
        for edit in fields.values(): edit.textChanged.connect(validate)
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); validate()
        if dialog.exec()==QDialog.Accepted:
            self._custom_theme_draft=palette_values(make_palette({k:e.text().strip() for k,e in fields.items()}))
            self.theme_combo.setCurrentIndex(self.theme_combo.findData('custom')); self._preview_appearance()

    def _import_theme(self):
        path,_=QFileDialog.getOpenFileName(self,'Nhập bảng màu','','JSON (*.json)')
        if not path:return
        try:
            self._custom_theme_draft=import_theme(path)
            self.theme_combo.setCurrentIndex(self.theme_combo.findData('custom')); self._preview_appearance()
        except (OSError,ValueError) as exc: QMessageBox.warning(self,'Bảng màu',str(exc))

    def _export_theme(self):
        path,_=QFileDialog.getSaveFileName(self,'Xuất bảng màu','vnvoice-theme.json','JSON (*.json)')
        if path:
            try: export_theme(path,self._selected_theme_palette())
            except OSError as exc: QMessageBox.warning(self,'Bảng màu',str(exc))

    def _preview_theme_choice(self, _index):
        if self.theme_combo.currentData()=='custom' and not self._custom_theme_draft:
            self._custom_theme_draft=palette_values(studio_palette('dark'))
        self._preview_appearance()

    def _queue_appearance_preview(self, *_):
        self._appearance_timer.start()

    def _flush_appearance_preview(self):
        self._appearance_timer.stop()
        self._preview_appearance()

    def _preview_appearance(self, *_):
        if not hasattr(self, 'opacity_sliders') or len(self.opacity_sliders) != 2:
            return
        previous = self.preferences.copy()
        try:
            self.preferences.update(button_finish=self.button_finish_combo.currentData(), button_strength=self.button_strength_spin.value(), button_radius=self.button_radius_spin.value())
            self.preferences.update(theme=self.theme_combo.currentData(), custom_theme=dict(self._custom_theme_draft), wallpaper=self.wallpaper_edit.text().strip())
            self.preferences.update({key: slider.value() for key, slider in self.opacity_sliders.items()})
            self._apply_preferences()
        finally:
            self.preferences.update(previous)

    def _pick_font_color(self):
        color = QColorDialog.getColor(QColor(self.font_color.text() or '#e7edf7'), self, 'Màu chữ')
        if color.isValid(): self.font_color.setText(color.name())

    def _pick_wallpaper(self):
        path, _ = QFileDialog.getOpenFileName(self,'Chọn wallpaper','', 'Images (*.png *.jpg *.jpeg *.bmp)')
        if path: self.wallpaper_edit.setText(path)

    def _save_settings(self):
        if (self._voice_scan_worker.pending is not None or getattr(self, '_settings_saving', False)
                or self._queue_active or self.queue):
            QMessageBox.information(self, 'Cài đặt', 'Đang có tác vụ hoặc quét thư viện. Hãy lưu lại sau khi hoàn tất.')
            return
        color = self.font_color.text().strip()
        if color and not QColor(color).isValid():
            QMessageBox.warning(self, 'Cài đặt', 'Mã màu không hợp lệ. Ví dụ: #E7EDF7'); return
        wallpaper = self.wallpaper_edit.text().strip()
        if wallpaper and (not Path(wallpaper).is_file() or Path(wallpaper).suffix.lower() not in ('.png','.jpg','.jpeg','.bmp')):
            QMessageBox.warning(self, 'Wallpaper', 'Chọn ảnh PNG/JPG/BMP có tồn tại.'); return
        draft = dict(self.preferences)
        for key, edit in self.folder_edits.items():
            if not edit.text().strip():
                QMessageBox.warning(self,'Thư mục', 'Không được để trống: ' + key); return
            draft[key] = str(Path(edit.text().strip()).expanduser())
        draft.update(button_finish=self.button_finish_combo.currentData(), button_strength=self.button_strength_spin.value(), button_radius=self.button_radius_spin.value())
        draft.update(theme=self.theme_combo.currentData(), custom_theme=dict(self._custom_theme_draft), font_color=color, wallpaper=wallpaper, chunk_size=self.doc_chunk.value())
        draft.update({key: slider.value() for key, slider in self.opacity_sliders.items()})
        old_voice_dir=Path(self._saved_voice_dir).expanduser().resolve() if hasattr(self,'_saved_voice_dir') else Path(load_preferences()['voice_dir']).expanduser().resolve()
        new_voice_dir=Path(draft['voice_dir']).expanduser().resolve()
        migrate = False
        if old_voice_dir != new_voice_dir:
            answer=QMessageBox.question(self,'Chuyển thư viện giọng',
                'Thư mục giọng đã thay đổi. Sao chép các giọng đã đăng ký sang thư mục mới và cập nhật đường dẫn trong thư viện?\n\nFile gốc được giữ nguyên.',
                QMessageBox.Yes|QMessageBox.No|QMessageBox.Cancel)
            if answer==QMessageBox.Cancel:return
            migrate = answer == QMessageBox.Yes
        self._settings_saving = True
        from .preferences import save_settings_background
        def failed(_):
            self._settings_saving = False
            self.refresh_voices()
        def applied(values):
            self._settings_saving = False
            self.preferences = values
            self._voice_scan_signature = None
            self._saved_voice_dir=str(new_voice_dir)
            self._apply_preferences()
            self.refresh_voices()
            self.doc_output.setText(str(Path(values['audiobook_dir']).expanduser()))
            QMessageBox.information(self, 'Cài đặt', 'Đã lưu cài đặt. Đang cập nhật danh sách giọng.')
        self.enqueue(save_settings_background, draft, migrate=migrate, cancel=self.cancel_event,
                     progress=lambda d,t,m:self.progress_signal.emit(d,t,m), success=applied, on_error=failed)

    def _apply_preferences(self):
        app = QApplication.instance()
        from .studio_palette import is_dark_palette
        dark = is_dark_palette(studio_palette(self.preferences['theme'], self.preferences.get('custom_theme')))
        creative = self.preferences['theme']=='creative'
        foreground = '#e7edf7' if dark else '#17243a'
        background = '#111a2d' if dark else '#f4f7fb'
        field = '#0b1324' if dark else '#ffffff'
        border = '#30415f' if dark else '#b7c7db'
        custom = self.preferences.get('font_color','')
        if custom and QColor(custom).isValid():
            from .ui_contrast import readable_foreground
            foreground=readable_foreground(custom,field, '#e7edf7' if dark else '#17243a')
        # Full light/dark widget palette including native QMessageBox and text editors.
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(background))
        palette.setColor(QPalette.WindowText, QColor(foreground))
        palette.setColor(QPalette.Base, QColor(field))
        palette.setColor(QPalette.Text, QColor(foreground))
        palette.setColor(QPalette.Button, QColor('#2e65ad'))
        palette.setColor(QPalette.ButtonText, QColor('#ffffff'))
        palette.setColor(QPalette.Highlight, QColor('#3769a8'))
        palette.setColor(QPalette.HighlightedText, QColor('#ffffff'))
        palette.setColor(QPalette.PlaceholderText, QColor('#8998b0' if dark else '#68788f'))
        # Build a complete theme instead of overriding foreground only; Qt QSS
        # does not reliably inherit palette text colors for text widgets.
        theme = STUDIO_STYLE if dark else STUDIO_STYLE.replace('#111a2d','#f4f7fb').replace('#0b1324','#ffffff').replace('#edf3ff','#17243a').replace('#e7edf7','#17243a').replace('#c7d3e6','#33465f').replace('#141f34','#ffffff').replace('#f2f6ff','#17243a').replace('#172746','#e1eafa').replace('#18213b','#d9e5f7').replace('#141e32','#e5edf8').replace('#aab8cf','#344966').replace('#263b5d','#d4e4f7').replace('#30415f','#b7c7db').replace('#26344d','#b7c7db').replace('#080d18','#e7eef9').replace('#d1dcf0','#17243a').replace('#1a2b45','#dae7f8').replace('#0b1020','#f4f7fb').replace('#a9bad5','#536c8e')
        if creative:
            theme = creative_stylesheet(theme)
            background, field, border = '#171427', '#211b34', '#544477'
            foreground = '#f0e9ff'
        # Avoid near-black custom foreground on near-black editor backgrounds.
        # A custom color is used only if it contrasts sufficiently with the field.
        # Foreground override limited to labels/editors, not buttons or progress bars.
        theme += '\nQListWidget#studioNav::item { min-height: 28px; padding: 2px 8px; border-radius: 9px; } QListWidget#studioNav::item:selected { font-weight: 700; }'
        theme += f'\nQLabel, QLineEdit, QTextEdit, QPlainTextEdit, QListWidget, QComboBox {{ color: {foreground}; }}'
        theme += f'\nQLineEdit, QTextEdit, QPlainTextEdit, QListWidget, QComboBox {{ background-color: {field}; border-color: {border}; }}'
        theme += f'\nQTextEdit QAbstractScrollArea::viewport, QPlainTextEdit QAbstractScrollArea::viewport {{ background: {field}; }}'
        # QTextEdit uses document-level char formats; plain-text paste is enforced for TTS.
        theme += f'\nQDialog, QMessageBox {{ background-color: {background}; }} QMessageBox QLabel, QDialog QLabel {{ color: {foreground}; }}'
        wallpaper = self.preferences.get('wallpaper','')
        if wallpaper and Path(wallpaper).is_file():
            # QSS accepts forward-slash absolute file paths; only style central shell.
            path = Path(wallpaper).resolve().as_posix().replace('"','')
            theme += f'\nQWidget#studioShell {{ border-image: url("{path}") 0 0 0 0 stretch stretch; }}'
        style = (theme + ('\n' + NEON_PRO_STYLE if dark and not creative else '') + '\n' + (ACCESSIBILITY_STYLE if dark else LIGHT_ACCESSIBILITY_STYLE) + '\n' + CLEAN_PANEL_STYLE + ('\n' + _checkbox_visibility_style() if dark else ''))
        p = studio_palette(self.preferences['theme'], self.preferences.get('custom_theme'))
        ink = accent_text(p.accent)
        foreground = p.text
        if custom and QColor(custom).isValid():
            from .ui_contrast import readable_foreground
            foreground = readable_foreground(QColor(custom).name(), p.field, p.text)
            from .ui_contrast import contrast_ratio
            if any(contrast_ratio(foreground, bg)<4.5 for bg in (p.background,p.surface,p.secondary,p.hover)): foreground=p.text
        background, field = p.background, p.field
        for role, value in ((QPalette.Window,p.background),(QPalette.WindowText,foreground),(QPalette.Base,p.field),(QPalette.AlternateBase,p.surface),(QPalette.Text,foreground),(QPalette.Button,p.accent),(QPalette.ButtonText,ink),(QPalette.Highlight,p.accent),(QPalette.HighlightedText,ink),(QPalette.Mid,p.muted),(QPalette.Dark,p.outline),(QPalette.Light,p.secondary),(QPalette.PlaceholderText,p.muted),(QPalette.ToolTipBase,p.surface),(QPalette.ToolTipText,foreground)):
            palette.setColor(role, QColor(value))
        palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor(p.muted))
        palette.setColor(QPalette.Disabled, QPalette.Text, QColor(p.muted))
        if app.palette() != palette:
            app.setPalette(palette)
        style += shell_colors(self.preferences['theme'], foreground, self.preferences.get('custom_theme'))
        if hasattr(self, 'video_external_controls'):
            self.video_external_controls.setStyleSheet(preview_transport_style(self.preferences['theme'], self.preferences.get('custom_theme'), fullscreen=bool(getattr(self.video_widget, '_fullscreen_mode', False))))
        if hasattr(self, 'nav'):
            for row, index in self._nav_section_index.items():
                name = {0:'video',1:'library',2:'book',3:'dialogue',4:'audio',5:'video',6:'captions',7:'settings',8:'tasks'}.get(index,'tasks')
                self.nav.item(row).setIcon(studio_nav_icon(name, p.text, ink))
        from .appearance import panel_overlay
        if wallpaper and Path(wallpaper).is_file():
            style += panel_overlay(background, field, self.preferences.get('panel_opacity', 100))
        finish_args = (self.preferences.get('button_finish','gloss'), self.preferences.get('button_strength',65), self.preferences.get('button_radius',7))
        style += button_finish_style(p, *finish_args)
        style += studio_surface_style(p, *finish_args[:2])
        style += workspace_finish_style(p, *finish_args[:2], foreground=foreground)
        if app.styleSheet() != style:
            app.setStyleSheet(style)
        self._fit_activity_header()
        composer=getattr(self,"_long_video_workspace",None)
        if composer is not None: composer.apply_theme()
        if hasattr(self, 'pro_timeline'):
            self.pro_timeline.canvas.update()
        if hasattr(self, 'recognition_workspace'):
            self.recognition_workspace.setStyleSheet(_recognition_style(self.preferences.get('theme', 'dark'), foreground, self.preferences.get('custom_theme')) + button_finish_style(p, *finish_args, scope='recognition'))
        self.setWindowOpacity(max(55, min(100, self.preferences.get('window_opacity', 100))) / 100.0)


def creative_stylesheet(base):
    """Purple cinematic palette. Replace longest/specific colors first."""
    replacements = {
        '#111a2d': '#171427', '#0b1324': '#211b34', '#141f34': '#241c38',
        '#0b1020': '#100e1c', '#172746': '#30234e', '#18213b': '#251c3e',
        '#17243a': '#29213f', '#26344d': '#46365f', '#30415f': '#544477',
        '#2e65ad': '#7356b6', '#3d7bc9': '#9270db', '#3769a8': '#7555b8',
        '#293957': '#4d3a70', '#263b5d': '#45345f', '#1a2b45': '#31234b',
        '#e7edf7': '#f0e9ff', '#edf3ff': '#f7f1ff', '#c7d3e6': '#d9c9ee',
        '#a9bad5': '#c0addd', '#aab8cf': '#c7b8dd'
    }
    for old, new in replacements.items():
        base = base.replace(old, new)
    return base + '''
    QListWidget#studioNav { background: #171427; border: 1px solid #44365f; }
    QListWidget#studioNav::item:selected { background: #49366e; color: #ffffff; border-left: 3px solid #c4a1ff; }
    QPushButton:focus, QToolButton:focus { border-color: #c4a1ff; }
    QProgressBar::chunk { background: #ad8be7; }
    '''

NEON_PRO_STYLE = r"""
/* VNVoice 6.4: neon accents, restrained borders, clearer hierarchy. */
QMainWindow, QWidget#studioShell { background: #0a1428; }
QFrame#hero {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #11274c,stop:0.58 #111b36,stop:1 #211638);
    border: 1px solid #355a92; border-radius: 14px; min-height: 68px;
}
QLabel#brandTitle { color: #f2f7ff; font-size: 19pt; font-weight: 800; }
QLabel#brandSubtitle { color: #b4c6ed; font-size: 9pt; }
QFrame#workflowRibbon { background: #0e1d37; border: 1px solid #263d65; border-radius: 12px; }
QPushButton#workflowStep { background: #172a4c; border: 1px solid #355078;
    border-radius: 10px; color: #dceaff; padding: 10px 8px; font-weight: 650; }
QPushButton#workflowStep:hover { background: #224679; border: 1px solid #54baff; }
QPushButton#workflowStep[activeStep="true"] { background: #174e9a; border: 1px solid #44bbff; color: #ffffff; }
QListWidget#studioNav { background: #0c1830; border: 1px solid #28416d; border-radius: 13px; padding: 10px 7px; }
QListWidget#studioNav::item { color: #d5e4ff; padding: 8px 12px; border-radius: 10px; }
QListWidget#studioNav::item:selected { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1463ba,stop:1 #50309d);
    border: 1px solid #538cff; color: #ffffff; }
QListWidget#studioNav::item:hover:!selected { background: #1b3154; }
QGroupBox { background: transparent; border: 1px solid #2d4b79; border-radius: 11px;
    margin-top: 15px; padding: 12px 9px 8px; }
QGroupBox::title { color: #eaf3ff; subcontrol-origin: margin; left: 13px; padding: 0px 6px; }
QTabWidget::pane { background: #101c35; border: 1px solid #2c4c7d; border-radius: 11px; }
QTabBar::tab { background: #142541; color: #bdcce7; padding: 11px 15px; border: 1px solid #273f68;
    border-top-left-radius: 9px; border-top-right-radius: 9px; }
QTabBar::tab:selected { background: #174e9a; border-color: #4ca8ff; color: white; }
QLineEdit, QComboBox, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox { background: #0b1730;
    color: #f0f5ff; border: 1px solid #33517d; border-radius: 9px; padding: 7px; }
QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QSpinBox:focus { border: 1px solid #55baff; }
QPushButton { background: #285eab; border: 1px solid #3976c6; border-radius: 9px; padding: 9px 13px; }
QPushButton:hover { background: #397fce; border-color: #71c5ff; }
QProgressBar { background: #17294a; border: 1px solid #3a5888; border-radius: 8px; min-height: 18px; }
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #009bff,stop:1 #ad50ed); border-radius: 7px; }
"""

LIGHT_ACCESSIBILITY_STYLE = r"""
QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled,
QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
    color: #45556d; background: #e3e9f2; border: 1px solid #8495aa;
}
QComboBox QAbstractItemView { color: #17243a; background: #ffffff;
    selection-color: #ffffff; selection-background-color: #285d9d; }
QSpinBox, QDoubleSpinBox { color: #17243a; background: #ffffff; border: 1px solid #8495aa; }
QToolTip { color: #17243a; background: #ffffff; border: 1px solid #476a9a; }
QPushButton:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border: 2px solid #2269b0; }
QListWidget#studioNav::item:disabled { color: #465b78; }
QTableWidget QHeaderView::section { color: #17243a; background: #dce8f6; }
"""

ACCESSIBILITY_STYLE = r"""
/* 6.6: Consistent contrast and focus visibility for all major control types. */
QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled,
QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
    color: #aebdd3; background-color: #25334a; border: 1px solid #53647f;
}
QLineEdit[readOnly="true"], QTextEdit[readOnly="true"], QPlainTextEdit[readOnly="true"] {
    color: #dceaff;
}
QLineEdit::placeholder, QTextEdit::placeholder { color: #b2c3dd; }
QCheckBox, QRadioButton { spacing: 7px; }
QCheckBox:disabled, QRadioButton:disabled { color: #aebdd3; }
QCheckBox::indicator, QRadioButton::indicator { width: 17px; height: 17px; }
QComboBox QAbstractItemView { color: #f0f5ff; background-color: #14243e;
    selection-color: #ffffff; selection-background-color: #275b9d; }
QSpinBox, QDoubleSpinBox { color: #f0f5ff; background-color: #0b1730; border: 1px solid #47648b; }
QToolTip { color: #ffffff; background-color: #213654; border: 1px solid #72baff; }
QPushButton:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QCheckBox:focus, QRadioButton:focus { border: 2px solid #8acbff; }
QListWidget#studioNav::item:disabled { color: #b7c8e2; background: transparent; }
QListWidget#studioNav::item:selected { color: #ffffff; }
QTableWidget QHeaderView::section { color: #f4f8ff; background-color: #294569; }
QTableWidget::item:selected { color: #ffffff; background-color: #245c9d; }
QProgressBar { color: #ffffff; text-align: center; }
"""

STUDIO_STYLE = r"""
QWidget { font-family: "Segoe UI"; font-size: 10pt; color: #e7edf7; }
QMainWindow, QWidget#studioShell, QStackedWidget#studioPages { background-color: #111a2d; }
QDialog, QMessageBox, QInputDialog, QFileDialog { background-color: #141f34; color: #f2f6ff; }
QMessageBox QLabel, QInputDialog QLabel, QDialog QLabel { color: #f2f6ff; background: transparent; }
QMessageBox QPushButton, QDialog QPushButton { color: #ffffff; background-color: #2e65ad; min-width: 76px; }
QMessageBox QPushButton:hover, QDialog QPushButton:hover { background-color: #3d7bc9; }
QMainWindow { background: #0b1020; }
QFrame#hero { background: #17243e; border: 1px solid #293957; border-bottom: 2px solid #3d71c6; border-radius: 10px; min-height: 60px; }
QLabel#brandTitle { background: transparent; color: #ffffff; font-size: 16pt; font-weight: 700; }
QLabel#brandSubtitle { background: transparent; color: #a9bad5; font-size: 9pt; }
QLabel#statePill { color: #8df0c1; background: #173a39; border: 1px solid #28665d; border-radius: 12px; padding: 8px 14px; font-weight: 700; }
QListWidget#studioNav { background: #111a2d; border: 1px solid #26344d; border-radius: 9px; padding: 6px 5px; outline: none; }
QListWidget#studioNav::item { color: #c7d3e6; padding: 7px 9px; margin: 1px 0px; border-radius: 6px; min-height: 22px; }
QListWidget#studioNav::item:disabled { color: #8194b1; background: transparent; font-size: 8pt; font-weight: bold; padding-top: 9px; padding-bottom: 3px; }
QListWidget#studioNav::item:selected { background: #263b5d; color: #ffffff; font-weight: bold; border-left: 3px solid #7b73ed; }
QListWidget#studioNav::item:hover:!selected { background: #1d2d49; }
QStackedWidget#studioPages { background: #111a2d; }
QScrollArea#pageScroller { border: 0; background: transparent; }
QScrollArea#pageScroller > QWidget > QWidget { background: transparent; }
QPushButton#playerToggle { background: #1c2c46; color: #dceaff; padding: 5px 12px; }
QTableWidget { padding: 2px; }
QTableWidget QComboBox { background: #162743; color: #ffffff; border: 1px solid #4b6a99; border-radius: 5px; padding: 2px 7px; min-height: 25px; }
QTableWidget QComboBox::drop-down { width: 24px; border: none; }
QTableWidget QComboBox QAbstractItemView { background: #162743; color: #ffffff; selection-background-color: #315b91; }
QTabWidget::pane { border: 1px solid #26344d; border-radius: 0px; background: #111a2d; top: 0px; }
QTabBar::tab { background: #141e32; color: #aab8cf; padding: 12px 15px; margin-right: 4px; border-top-left-radius: 9px; border-top-right-radius: 9px; }
QTabBar::tab:selected { background: #263b5d; color: #ffffff; font-weight: 700; }
QTabBar::tab:hover { background: #1d2d49; color: #ffffff; }
QTextEdit, QPlainTextEdit, QLineEdit, QComboBox, QListWidget, QTableWidget { background-color: #0b1324; color: #edf3ff; border: 1px solid #30415f; border-radius: 8px; padding: 9px; selection-background-color: #3769a8; selection-color: #ffffff; }
QTextEdit QAbstractScrollArea::viewport, QPlainTextEdit QAbstractScrollArea::viewport { background: #0b1324; }
QTextEdit:disabled, QPlainTextEdit:disabled, QLineEdit:disabled { color: #a3b3cc; }
QTextEdit:read-only, QPlainTextEdit:read-only { color: #edf3ff; }
QTableWidget QHeaderView::section { background: #263b5d; color: #edf3ff; border: 0; padding: 9px; }
QTableWidget::item { padding: 3px 7px; }
QTableWidget::item:selected { background: #315b91; color: #ffffff; }
QTableWidget::item:alternate { background: #16223a; color: #edf3ff; }
QTableWidget::item:selected:active { background: #315b91; color: #ffffff; }
QTabWidget::tab-bar { alignment: left; }
QTabBar::tab:left { min-width: 145px; text-align: left; border-radius: 8px; margin: 3px 5px; padding: 11px 12px; }
QComboBox QAbstractItemView { background: #0b1324; color: #edf3ff; selection-background-color: #3769a8; selection-color: white; }
QTextEdit:focus, QLineEdit:focus, QComboBox:focus { border: 1px solid #5c9cff; }
QPushButton { background: #2e65ad; color: white; border: 0; border-radius: 8px; padding: 10px 16px; font-weight: 650; }
QPushButton:hover { background: #4386d4; border: 1px solid #79b6ff; }
QPushButton:focus { border: 1px solid #9dcbff; }
QPushButton:disabled { background: #26354c; color: #7b8ba6; }
QSlider::groove:horizontal { height: 5px; background: #31435f; border-radius: 2px; }
QSlider::handle:horizontal { background: #61bbff; width: 13px; margin: -5px 0; border-radius: 6px; }
QPushButton:pressed { background: #234f88; }
QLabel { color: #c7d3e6; }
QStatusBar { background: #080d18; color: #d1dcf0; border-top: 1px solid #1d2a40; }
QProgressBar { color: #f5f8ff; background-color: #1a2b45; border: 1px solid #395174; border-radius: 6px; text-align: center; min-height: 22px; font-weight: bold; }
QProgressBar::chunk { background-color: #2d8dd2; border-radius: 5px; }
QGroupBox { color: #e7edf7; border: 1px solid #30415f; border-radius: 8px; margin-top: 10px; padding-top: 8px; }
QGroupBox::title { color: #e7edf7; subcontrol-origin: margin; left: 10px; }
QScrollBar:vertical { background: #0b1324; width: 12px; margin: 0; }
QScrollBar::handle:vertical { background: #344b6e; border-radius: 5px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""


# Apply LAST: Qt's generic QWidget background used to paint every child label,
# checkbox and layout host as a separate dark rectangle. Keep meaningful
# controls (editors, tables, buttons, video canvas) styled by their own rules.
CLEAN_PANEL_STYLE = r"""
QLabel, QCheckBox, QRadioButton { background-color: transparent; border: none; }
QFrame#studioPlayerDock QPushButton { padding: 5px 10px; min-height: 20px; }
QWidget#audioPreviewPanel QPushButton { padding: 4px 9px; min-height: 20px; }
QWidget#audioPreviewPanel QSlider { min-height: 20px; }

QGroupBox { background-color: transparent; }
QGroupBox::title { background-color: transparent; }
QFrame#hero QLabel, QWidget#studioShell QLabel, QScrollArea#pageScroller QLabel { background-color: transparent; }
QScrollArea#pageScroller, QScrollArea#pageScroller > QWidget,
QScrollArea#pageScroller > QWidget > QWidget { background-color: transparent; }
QLabel#statePill { background-color: #173a39; border: 1px solid #28665d; }
QSpinBox, QDoubleSpinBox { min-height: 26px; padding: 2px 18px 2px 6px; }
QSpinBox QLineEdit, QDoubleSpinBox QLineEdit { padding: 0px; margin: 0px; border: none; background: transparent; min-height: 0px; }
QSpinBox::up-button, QDoubleSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::down-button { width: 16px; }
"""


def _checkbox_visibility_style():
    """Native QSS checkbox with a fixed-size indicator and visible focus state.

    Avoid file:/// SVG paths: Qt stylesheet image URLs and focus borders on the
    entire QCheckBox previously produced a full-width rectangle.
    """
    return """
    QCheckBox { spacing: 9px; color: #e7edf7; border: 0px; background: transparent;
                padding: 2px 0px; }
    QCheckBox::indicator { width: 19px; height: 19px; border: 2px solid #91a9c8;
                           border-radius: 5px; background-color: #14263d; }
    QCheckBox::indicator:hover { border-color: #79e2d7; }
    QCheckBox::indicator:checked { background-color: #24a79c; border-color: #67e7d7; }
    QCheckBox::indicator:disabled { background-color: #253346; border-color: #53647f; }
    QCheckBox:focus { border: none; }
    """



def main(smoke_check=None):
    logging.info("Startup: initializing database")
    init_db()
    from .library_transaction import recover_voice_transactions
    library_recovery = recover_voice_transactions()
    logging.info("Startup: creating QApplication")
    app = QApplication(sys.argv)
    from PySide6.QtCore import qInstallMessageHandler
    from .qt_logging import qt_message_handler
    qInstallMessageHandler(qt_message_handler)
    from .branding import brand_icon
    app.setWindowIcon(brand_icon())
    app.setStyle("Fusion")
    # Set palette as well as QSS: native Qt dialogs and QTextEdit document
    # rendering otherwise inherit a light foreground/background combination.
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor("#111a2d"))
    palette.setColor(QPalette.WindowText, QColor("#e7edf7"))
    palette.setColor(QPalette.Base, QColor("#0b1324"))
    palette.setColor(QPalette.AlternateBase, QColor("#17243a"))
    palette.setColor(QPalette.Text, QColor("#edf3ff"))
    palette.setColor(QPalette.Button, QColor("#2e65ad"))
    palette.setColor(QPalette.ButtonText, QColor("#ffffff"))
    palette.setColor(QPalette.Highlight, QColor("#3769a8"))
    palette.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.PlaceholderText, QColor("#9fb2ce"))
    palette.setColor(QPalette.ToolTipBase, QColor("#17243a"))
    palette.setColor(QPalette.ToolTipText, QColor("#ffffff"))
    app.setPalette(palette)
    app.setStyleSheet(STUDIO_STYLE + "\n" + CLEAN_PANEL_STYLE + "\n" + _checkbox_visibility_style() + shell_colors("dark"))
    logging.info("Startup: building MainWindow")
    win = MainWindow()
    app.lastWindowClosed.connect(lambda: logging.info("Lifecycle: lastWindowClosed"))
    app.aboutToQuit.connect(lambda: logging.info("Lifecycle: aboutToQuit main_visible=%s", win.isVisible()))
    win.destroyed.connect(lambda: logging.info("Lifecycle: MainWindow destroyed"))
    win._ensure_window_on_screen()
    win.show()
    if library_recovery is None:
        win.statusBar().showMessage("Thư viện: chưa thể phục hồi giao dịch. Đóng tác vụ đang chạy hoặc kiểm tra RECOVER_LIBRARY.bat.", 15000)
    logging.info("Startup: window shown visible=%s geometry=%s", win.isVisible(), win.geometry())
    QTimer.singleShot(0, lambda: logging.info("Startup: event loop active"))
    if smoke_check is not None:
        QTimer.singleShot(1000, lambda: smoke_check(app, win))
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
