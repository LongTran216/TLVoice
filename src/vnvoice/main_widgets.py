"""Reusable Qt widgets and view primitives extracted from the main window module.

This module intentionally owns presentation primitives only; application orchestration
remains in :mod:`vnvoice.main`.
"""

import math
from pathlib import Path
from PySide6.QtCore import QPointF, Qt, Signal, QTimer, QObject, QEvent, QRunnable
from PySide6.QtGui import QPainter, QPen, QColor
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QBoxLayout, QLabel, QPushButton, QLineEdit, QComboBox, QLayout, QFrame, QDoubleSpinBox, QSpinBox, QSlider, QSizePolicy, QGraphicsDropShadowEffect, QStyledItemDelegate, QFontComboBox, QGraphicsView, QGraphicsScene, QGraphicsTextItem, QGraphicsItem, QGraphicsRectItem, QGridLayout
from .studio_palette import studio_palette, accent_text
from .workspace_core import preview_height
from .caption_workspace import static_caption_key
from PySide6.QtCore import QUrl, QSizeF, QRectF, QSize
from PySide6.QtGui import QPainter, QColor, QPen, QTextCursor, QTextCharFormat, QCursor
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from .subtitle_ai import split_karaoke_words

class _CloneWorkspace(QWidget):
    """Reflow the same controls, preserving focus and entered data."""
    def __init__(self):
        super().__init__()
        self.columns = QHBoxLayout(self)
        self.columns.setContentsMargins(8, 8, 8, 8)
        self.columns.setSpacing(12)
        self.columns.setDirection(QBoxLayout.TopToBottom)
        self.columns.setAlignment(Qt.AlignTop)

    def minimumSizeHint(self):
        # Report the width needed by the stacked mode, not the sum of both columns.
        size = super().minimumSizeHint()
        widths = [self.columns.itemAt(i).widget().minimumSizeHint().width()
                  for i in range(self.columns.count()) if self.columns.itemAt(i).widget()]
        return QSize(max(widths, default=0)+16, size.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        widths = [self.columns.itemAt(i).widget().minimumSizeHint().width()
                  for i in range(self.columns.count()) if self.columns.itemAt(i).widget()]
        direction = QBoxLayout.LeftToRight if self.width() >= max(900,sum(widths)+28) else QBoxLayout.TopToBottom
        if self.columns.direction() != direction:
            self.columns.setDirection(direction)


def _recognition_style(theme, foreground=None, custom=None):
    """Compact, local visual system with accessible light/dark variants."""
    p = studio_palette(theme, custom)
    ink = accent_text(p.accent)
    surface, outline, secondary, hover, text, muted, field, focus, disabled = (p.surface, p.outline, p.secondary, p.hover, p.text, p.muted, p.field, p.focus, p.disabled)
    text = foreground or text
    return f"""
        QFrame[recognitionCard="true"] {{ background: {surface}; border: 1px solid {outline}; border-radius: 10px; }}
        QGroupBox[recognitionGroup="true"] {{ background: {surface}; color: {text}; border: 1px solid {outline}; border-radius: 8px; margin-top: 9px; }}
        QGroupBox[recognitionGroup="true"]::title {{ subcontrol-origin: margin; subcontrol-position: top left; left: 10px; padding: 0px 4px; }}
        QLabel[recognitionMuted="true"] {{ color: {muted}; background: transparent; }}
        QFrame[speakerMetric="true"] {{ background: {secondary}; border: 1px solid {outline}; border-radius: 7px; }}
        QLabel[speakerMetricValue="true"] {{ color: {text}; font-size: 16pt; font-weight: 650; background: transparent; }}
        QProgressBar[speakerProgress="true"] {{ background: {field}; color: {text}; border: 1px solid {outline}; border-radius: 5px; min-height: 18px; text-align: center; }}
        QProgressBar[speakerProgress="true"]::chunk {{ background: {p.accent}; border-radius: 4px; }}
        QLabel[recognitionField="true"] {{ color: {muted}; background: transparent; font-size: 9pt; }}
        QToolButton[recognitionDisclosure="true"] {{ background: {secondary}; color: {text}; border: 1px solid {outline}; border-radius: 6px; padding: 4px 8px; text-align: left; font-weight: 500; }}
        QToolButton[recognitionSection="true"] {{ background: {surface}; color: {text}; border: 1px solid {outline}; border-radius: 8px; padding: 6px 10px; text-align: left; font-weight: 600; }}
        QToolButton[recognitionSection="true"]:hover, QToolButton[recognitionDisclosure="true"]:hover {{ background: {hover}; }}
        QLabel#recognitionTitle {{ font-size: 15pt; font-weight: 650; color: {text}; }}
        QToolButton[recognitionSection="true"]:checked {{ background: {secondary}; border-color: {outline}; }}
        QToolButton[recognitionSection="true"]:focus, QToolButton[recognitionDisclosure="true"]:focus {{ border-color: {focus}; }}
        QPushButton[recognitionRole="primary"] {{ background: {p.accent}; color: {ink}; border: 1px solid {p.accent}; border-radius: 5px; padding: 3px 9px; min-height: 18px; font-weight: 600; }}
        QPushButton[recognitionRole="primary"]:hover {{ background: {p.accent_hover}; border-color: {p.focus}; }}
        QPushButton[recognitionRole="primary"]:pressed {{ background: {p.accent_pressed}; }}
        QPushButton[recognitionRole="secondary"] {{ background: {secondary}; color: {text}; border: 1px solid {outline}; border-radius: 5px; padding: 3px 9px; min-height: 18px; font-weight: 500; }}
        QPushButton[recognitionRole="secondary"]:hover {{ background: {hover}; border-color: {focus}; }}
        QPushButton[recognitionRole="secondary"]:pressed {{ background: {surface}; }}
        QPushButton[recognitionRole]:focus {{ border-color: {focus}; }}
        QPushButton[recognitionRole]:disabled {{ background: {disabled}; color: {muted}; border-color: {outline}; }}
        QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {{ background: {field}; color: {text}; border: 1px solid {outline}; border-radius: 6px; padding: 4px 8px; min-height: 23px; }}
        QSpinBox, QDoubleSpinBox {{ padding-right: 20px; }}
        QComboBox {{ padding-right: 24px; }}
        QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {focus}; }}
        QComboBox:disabled, QLineEdit:disabled, QSpinBox:disabled {{ background: {disabled}; color: {muted}; }}
        QComboBox QAbstractItemView {{ background: {field}; color: {text}; selection-background-color: {p.accent}; selection-color: {ink}; }}
        QComboBox QLineEdit {{ border: none; padding: 0px; min-height: 0px; background: transparent; }}
        QSpinBox QLineEdit, QDoubleSpinBox QLineEdit {{ border: none; padding: 0px; min-height: 0px; background: transparent; }}
        QPlainTextEdit {{ background: {field}; color: {text}; border: 1px solid {outline}; border-radius: 6px; padding: 5px; }}
    """


class _BoundedFontCombo(QFontComboBox):
    """Keep Qt's native font selection and signals, constrain its popup."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(12)
        self.setMaximumWidth(360)
        self.setMaxVisibleItems(10)
        self.view().setTextElideMode(Qt.ElideRight)
        self.view().setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

    def showPopup(self):
        view = self.view()
        screen = self.screen().availableGeometry()
        width = min(420, screen.width(), max(260, self.width()))
        view.setMinimumWidth(0)
        view.setMaximumWidth(width)
        super().showPopup()
        popup = view.window()
        if popup is self.window() or not popup.isWindow():
            return
        # Native styles may ignore maxVisibleItems and expand to font metrics.
        height = min(340, screen.height(), popup.height())
        popup.setMinimumSize(0, 0)
        popup.setMaximumSize(width, height)
        popup.resize(width, height)
        popup.move(max(screen.left(), min(popup.x(), screen.right()-width+1)),
                   max(screen.top(), min(popup.y(), screen.bottom()-height+1)))


class _RecognitionPair(QWidget):
    """Two fields with labels above; stack at narrow widths without reparenting."""
    def __init__(self, *fields):
        super().__init__()
        self.columns = QBoxLayout(QBoxLayout.TopToBottom, self)
        self.columns.setContentsMargins(0, 0, 0, 0)
        self.columns.setSpacing(10)
        self._hidden_fields = set()
        for label, control in fields:
            cell = QWidget(self)
            box = QVBoxLayout(cell)
            box.setContentsMargins(0, 0, 0, 0); box.setSpacing(4)
            label.setProperty('recognitionField', True)
            label.setWordWrap(True)
            if isinstance(control, QComboBox):
                control.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                control.setMinimumContentsLength(12)
            control.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            box.addWidget(label); box.addWidget(control)
            self.columns.addWidget(cell, 1)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    def minimumSizeHint(self):
        sizes = [self.columns.itemAt(i).widget().minimumSizeHint() for i in range(self.columns.count())
                 if i not in self._hidden_fields]
        return QSize(max((v.width() for v in sizes), default=0), super().minimumSizeHint().height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()

    def set_field_visible(self, index, visible):
        if visible: self._hidden_fields.discard(index)
        else: self._hidden_fields.add(index)
        self.columns.itemAt(index).widget().setVisible(visible)
        self.reflow()
        self.updateGeometry()

    def reflow(self):
        widths = [max(200, self.columns.itemAt(i).widget().minimumSizeHint().width()) for i in range(self.columns.count())
                  if i not in self._hidden_fields]
        needed = sum(widths) + max(0, len(widths)-1)*self.columns.spacing()
        direction = QBoxLayout.LeftToRight if self.width() >= needed else QBoxLayout.TopToBottom
        if self.columns.direction() != direction:
            self.columns.setDirection(direction)


class _WorkspaceColumns(QWidget):
    """Native Qt box layout; no virtual QLayout implementation or reparent on resize."""
    def __init__(self, *groups, compact=False, column_minimum=0):
        super().__init__()
        self.groups = groups
        self.compact = compact
        self.column_minimum = column_minimum
        self.columns = QBoxLayout(QBoxLayout.TopToBottom, self)
        self.columns.setContentsMargins(0, 0, 0, 0)
        self.columns.setSpacing(8)
        for group in groups:
            group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum if compact else QSizePolicy.Preferred)
            self.columns.addWidget(group, 1, Qt.AlignTop if compact else Qt.AlignmentFlag(0))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum if compact else QSizePolicy.Preferred)

    def minimumSizeHint(self):
        hints = [g.minimumSizeHint() for g in self.groups]
        horizontal = self.columns.direction() == QBoxLayout.LeftToRight
        height = max(h.height() for h in hints) if horizontal else sum(h.height() for h in hints) + self.columns.spacing() * (len(hints)-1)
        return QSize(max(h.width() for h in hints), height)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        direction = QBoxLayout.LeftToRight if self.width() >= self.minimum_width_for_columns() else QBoxLayout.TopToBottom
        if self.columns.direction() != direction:
            self.columns.setDirection(direction)
            self.updateGeometry()

    def minimum_width_for_columns(self):
        return (sum(max(self.column_minimum, group.minimumSizeHint().width()) for group in self.groups)
                + self.columns.spacing() * (len(self.groups)-1))


class _CompactFields(_RecognitionPair):
    """Compact numeric cells beside flexible fields; reflow on narrow panes."""
    def __init__(self, *fields):
        super().__init__(*fields)
        self.columns.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        for i, (_, control) in enumerate(fields):
            if isinstance(control, (QSpinBox, QDoubleSpinBox, QLineEdit)):
                cell = self.columns.itemAt(i).widget()
                cell.setMaximumWidth(max(control.maximumWidth(), 120) if control.maximumWidth() < 500 else 160)
                self.columns.setStretch(i, 0)

    def reflow(self):
        widths = [self.columns.itemAt(i).widget().minimumSizeHint().width()
                  for i in range(self.columns.count())]
        needed = sum(max(100, w) for w in widths) + max(0, len(widths)-1)*self.columns.spacing()
        direction = QBoxLayout.LeftToRight if self.width() >= needed else QBoxLayout.TopToBottom
        if self.columns.direction() != direction:
            self.columns.setDirection(direction)


class _RecognitionActions(QWidget):
    """Compact action strip; stack on narrow panes without moving widgets."""
    def __init__(self, *buttons):
        super().__init__()
        self.actions = QBoxLayout(QBoxLayout.TopToBottom, self)
        self.actions.setContentsMargins(0, 0, 0, 0)
        self.actions.setSpacing(6)
        self.actions.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        for button in buttons:
            button.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
            self.actions.addWidget(button)

    def minimumSizeHint(self):
        sizes = [self.actions.itemAt(i).widget().minimumSizeHint() for i in range(self.actions.count())]
        return QSize(max((v.width() for v in sizes), default=0), super().minimumSizeHint().height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()

    def reflow(self):
        widths = [self.actions.itemAt(i).widget().sizeHint().width() for i in range(self.actions.count())
                  if not self.actions.itemAt(i).widget().isHidden()]
        needed = sum(widths) + max(0, len(widths)-1)*self.actions.spacing()
        direction = QBoxLayout.LeftToRight if self.width() >= needed else QBoxLayout.TopToBottom
        if self.actions.direction() != direction:
            self.actions.setDirection(direction)


class _CompactCommandBar(QWidget):
    """Equal natural-size command buttons; reflow without reconnecting signals."""
    def __init__(self, *buttons):
        super().__init__()
        self.buttons = buttons
        self.grid = QGridLayout(self)
        self.grid.setSizeConstraint(QLayout.SetNoConstraint)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(5)
        self.grid.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self._columns = 0
        self._placed = None
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.timeout.connect(self._reflow)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        policy = self.sizePolicy()
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        for button in buttons:
            button.installEventFilter(self)
            button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            # Preserve theme colors and disabled states; override dimensions only.
            button.setStyleSheet(button.styleSheet() + """
                QPushButton, QToolButton { padding: 3px 9px; min-height: 0px;
                    min-width: 0px; margin: 0px; border-radius: 5px; }
            """)
        self._reflow()

    def _visible_commands(self):
        # Unparented controls start hidden; only explicit visibility changes
        # after layout ownership should affect the command count.
        if self._placed is None:
            return self.buttons
        return tuple(b for b in self.buttons if not (b.isHidden() and b.testAttribute(Qt.WA_WState_ExplicitShowHide)))

    def _dimensions(self):
        hints = [button.sizeHint() for button in self._visible_commands()]
        return (max((h.width() for h in hints), default=1),
                max((h.height() for h in hints), default=1))

    def _count(self, width):
        from .compact_commands import command_columns
        return command_columns(width, self._dimensions()[0], len(self._visible_commands()), self.grid.spacing())

    def heightForWidth(self, width):
        from .compact_commands import command_height
        return command_height(len(self._visible_commands()), self._count(width), self._dimensions()[1], self.grid.spacing())

    def minimumSizeHint(self):
        width, height = self._dimensions()
        return QSize(width, self.heightForWidth(max(width, self.width()))) if self._visible_commands() else QSize(0, 0)

    def sizeHint(self):
        width, height = self._dimensions()
        count = len(self._visible_commands())
        return QSize(width * count + self.grid.spacing() * max(0, count-1), height if count else 0)

    def _reflow(self):
        width, height = self._dimensions()
        columns = self._count(self.width())
        visible = self._visible_commands()
        if columns == self._columns and visible == self._placed and all(b.width() == width and b.height() == height for b in visible):
            return
        self._columns = columns
        self._placed = visible
        for button in self.buttons:
            self.grid.removeWidget(button)
        from .compact_commands import command_positions
        for button, (row, col) in zip(visible, command_positions(len(visible), columns)):
            button.setFixedSize(width, height)
            self.grid.addWidget(button, row, col)
        self.updateGeometry()

    def eventFilter(self, watched, event):
        if event.type() in (QEvent.Show, QEvent.Hide, QEvent.FontChange,
                            QEvent.StyleChange, QEvent.LayoutRequest):
            self._layout_timer.start(0)
        return super().eventFilter(watched, event)

    def event(self, event):
        result = super().event(event)
        if event.type() == QEvent.LayoutRequest and hasattr(self, '_layout_timer'):
            self._layout_timer.start(0)
        return result

    def reflow(self):
        self._reflow()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._reflow()

    def showEvent(self, event):
        super().showEvent(event)
        self._reflow()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.FontChange, QEvent.StyleChange) and hasattr(self, 'buttons'):
            self._reflow()


class _RemovalPreviewPanel(QWidget):
    """Aspect-aware preview with transport controls directly below the frame."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.preview_widget = None
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    def adjust_preview(self):
        preview = self.preview_widget
        if preview is None or not self.isVisible():
            return
        # Reserve the natural height of transport and region controls first.
        # Fit the canvas to BOTH available axes, not the full splitter height.
        layout = self.layout()
        if layout is None:
            return
        visible = [layout.itemAt(i) for i in range(layout.count())
                   if not layout.itemAt(i).spacerItem() and
                   (layout.itemAt(i).widget() is None or not layout.itemAt(i).widget().isHidden())]
        reserved = sum(item.sizeHint().height() for item in visible if item.widget() is not preview)
        reserved += layout.spacing() * len(visible)
        margins = layout.contentsMargins()
        available = max(1, self.height() - margins.top() - margins.bottom() - reserved)
        width = max(1, self.width() - margins.left() - margins.right())
        target = preview.heightForWidth(width)
        height = max(1, min(available, target))
        if preview.minimumHeight() != height or preview.maximumHeight() != height:
            preview.setMinimumHeight(height)
            preview.setMaximumHeight(height)
        preview.update()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.adjust_preview)

    def minimumSizeHint(self):
        # The canvas is fitted after allocation; its previous height must not
        # force the next layout pass to grow the outer workspace.
        return QSize(250, 130)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.adjust_preview()

class _RemovalStatusLabel(QLabel):
    """Keep long FFmpeg diagnostics from expanding the inspector."""
    def __init__(self, text):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setText(text)

    def setText(self, text):
        self._full_text = str(text)
        self.setToolTip(self._full_text)
        self._refresh_elision()

    def _refresh_elision(self):
        super().setText(self.fontMetrics().elidedText(self._full_text, Qt.ElideRight, max(1, self.contentsRect().width())))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refresh_elision()

class _PreviewStatusLabel(QLabel):
    """A separate, collapsible status line; never competes with transport."""
    def __init__(self, text):
        super().__init__()
        self.setWordWrap(True)
        self.setTextFormat(Qt.PlainText)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setText(text)

    def setText(self, text):
        text = str(text)
        super().setText(text)
        self.setToolTip(text)
        self.setVisible(bool(text.strip()))

class _FrameSignals(QObject):
    ready = Signal(int, str, float, bytes, str)


class _FrameRequest(QRunnable):
    """Decode in a background pool; return bytes, never QPixmap across threads."""
    def __init__(self, signals, request_id, source, second):
        super().__init__()
        self.signals, self.request_id, self.source, self.second = signals, request_id, source, second

    def run(self):
        import tempfile
        from .subtitle_removal import preview_frame
        try:
            with tempfile.TemporaryDirectory(prefix='vnvoice_seek_') as folder:
                path = preview_frame(self.source, Path(folder) / 'frame.jpg', second=self.second)
                payload = Path(path).read_bytes()
            self.signals.ready.emit(self.request_id, self.source, self.second, payload, '')
        except Exception as exc:
            self.signals.ready.emit(self.request_id, self.source, self.second, b'', str(exc))


def _configure_ffmpeg_path():
    """Find bundled or configured FFmpeg without modifying the system PATH."""
    from .runtime_diagnostics import configure_ffmpeg
    return configure_ffmpeg()


def _vnvoice_environment_report():
    """Report libraries separately from offline models; never download or run models."""
    import importlib.util
    import os
    import shutil

    _configure_ffmpeg_path()
    def installed(module):
        try:
            return importlib.util.find_spec(module) is not None
        except (ImportError, ValueError, ModuleNotFoundError):
            return False

    ffmpeg = shutil.which('ffmpeg')
    ffprobe = shutil.which('ffprobe')
    lines = ['KIỂM TRA MÔI TRƯỜNG VNVOICE', '']
    lines.append('FFmpeg: ' + (ffmpeg or 'CHƯA TÌM THẤY'))
    lines.append('FFprobe: ' + (ffprobe or 'CHƯA TÌM THẤY'))
    lines.append('Faster-Whisper: ' + ('Đã cài thư viện' if installed('faster_whisper') else 'Chưa cài thư viện'))
    lines.append('Sherpa ONNX: ' + ('Đã cài thư viện' if installed('sherpa_onnx') else 'Chưa cài thư viện'))
    lines.append('Sherpa ONNX model: xem docs/SHERPA.md')
    lines.append('scikit-learn: ' + ('Đã cài thư viện' if installed('sklearn') else 'Chưa cài thư viện'))
    lines.append('VieNeu TTS: ' + ('Đã cài thư viện' if installed('vieneu') else 'Chưa cài thư viện'))
    for label, module in [('ONNX Runtime','onnxruntime'), ('Qt','PySide6'), ('NumPy','numpy'), ('psutil','psutil')]:
        lines.append(label + ': ' + ('Đã cài' if installed(module) else 'Chưa cài'))
    lines.append('Tesseract: ' + (shutil.which('tesseract') or 'Không thấy trên PATH'))
    lines.extend(['', 'Lưu ý: Đã cài thư viện KHÔNG đồng nghĩa mô hình đã tải hoặc chạy offline.',
                  'Bộ kiểm tra này không tải mô hình và không khởi động engine AI.'])
    return '\n'.join(lines)
class VideoSubtitleOverlay(QGraphicsTextItem):
    """Transparent, draggable subtitle over actual video frames."""
    def __init__(self, moved):
        super().__init__()
        self.moved = moved
        self.setZValue(20)
        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)
        self.setCursor(Qt.OpenHandCursor)
        self.setDefaultTextColor(QColor('#ffffff'))
        self.setTextWidth(1500)
        self.setVisible(False)
        self._internal = False
        self._karaoke_parts = []
        self.dragging = False
        self.on_drag_start = None
        self.on_resize_start = None
        self.on_resize_finish = None
        self._resize_state = None
        self.setAcceptHoverEvents(True)
        self.snap_enabled = False
        self.snap_margin = 6
        self.snap_region = None

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange and not self._internal and self.scene():
            from .overlay_geometry import bounded_origin, snap_caption_origin, snap_region_origin
            scene = self.scene().sceneRect()
            rect = self.mapRectToParent(self.boundingRect()).translated(-self.pos())
            if getattr(self, 'dragging', False) and self.snap_enabled:
                views = self.scene().views()
                scale = abs(views[0].transform().m11()) if views else 1.0
                tolerance = 8 / max(scale, .001)
                region = self.snap_region() if self.snap_region else None
                if region is not None:
                    gx,gy,gw,gh=region
                    return QPointF(snap_region_origin(value.x(), scene.left(), scene.width(), rect.left(), rect.width(), gx,gx+gw,tolerance),
                                   snap_region_origin(value.y(), scene.top(), scene.height(), rect.top(), rect.height(), gy,gy+gh,tolerance))
                return QPointF(snap_caption_origin(value.x(), scene.left(), scene.width(), rect.left(), rect.width(), self.snap_margin, tolerance),
                               snap_caption_origin(value.y(), scene.top(), scene.height(), rect.top(), rect.height(), self.snap_margin, tolerance))
            return QPointF(bounded_origin(value.x(), scene.left(), scene.width(), rect.left(), rect.width()),
                           bounded_origin(value.y(), scene.top(), scene.height(), rect.top(), rect.height()))
        return super().itemChange(change, value)

    def hoverEnterEvent(self, event):
        self.update(); super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        self.update(); super().hoverLeaveEvent(event)

    def _resize_handle(self):
        rect = self.boundingRect()
        views = self.scene().views() if self.scene() else []
        zoom = abs(views[0].transform().m11()) if views else 1.
        side = min(rect.width(), rect.height(), 12 / max(.001, zoom * abs(self.scale())))
        return QRectF(rect.right()-side, rect.bottom()-side, side, side)

    def paint(self, painter, option, widget=None):
        super().paint(painter, option, widget)
        if self.on_resize_start and (self.isUnderMouse() or self.dragging):
            painter.save()
            pen = QPen(QColor('#c4b5fd')); pen.setCosmetic(True)
            painter.setPen(pen); painter.setBrush(Qt.NoBrush)
            painter.drawRect(self.boundingRect())
            painter.fillRect(self._resize_handle(), QColor('#c4b5fd'))
            painter.restore()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.on_resize_start and self._resize_handle().contains(event.pos()):
                state = self.on_resize_start()
                if state is not None:
                    self._resize_state = (state, event.scenePos().y(), self.scene().sceneRect().height(), self.scale())
                    self.dragging = True
                    self.setCursor(Qt.SizeVerCursor)
                event.accept(); return
            if callable(self.on_drag_start) and not self.on_drag_start():
                event.accept(); return
            self.dragging = True
            self._static_caption_key = None
            self._drag_origin = self.pos()
            self.setCursor(Qt.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._resize_state is not None:
            from .frame_preview_geometry import resized_caption_font
            state, y, height, scale = self._resize_state
            size = resized_caption_font(state[0], event.scenePos().y()-y, height)
            self.setScale(scale * size / state[0]); event.accept(); return
        if self.dragging:
            super().mouseMoveEvent(event)
        else:
            event.accept()

    def mouseReleaseEvent(self, event):
        if self._resize_state is not None and event.button() == Qt.LeftButton:
            from .frame_preview_geometry import resized_caption_font
            state, y, height, scale = self._resize_state
            size = resized_caption_font(state[0], event.scenePos().y()-y, height)
            self._resize_state = None; self.dragging = False
            self.setScale(scale); self.setCursor(Qt.OpenHandCursor)
            self._static_caption_key = None
            if self.on_resize_finish: self.on_resize_finish(state, size)
            event.accept(); return
        super().mouseReleaseEvent(event)
        if self.dragging and event.button() == Qt.LeftButton:
            self.dragging = False
            self.setCursor(Qt.OpenHandCursor)
            if self.pos() != self._drag_origin:
                center = self.sceneBoundingRect().center()
                self.moved(center.x(), center.y())

    def set_caption(self, text, x, y, font, color, outline, shadow, karaoke_progress=None, highlight="#FFD700", karaoke_effect="step", outline_color="#000000", motion_scale=1.0, motion_opacity=1.0, surface="none", surface_color="#55CCFF", columns=(), column_pitch=0, column_align="middle", row_step=0):
        scene_rect = self.scene().sceneRect()
        key = static_caption_key(text, x, y, font.toString(),
            (color, highlight, outline_color, surface_color), outline, shadow, surface,
            (scene_rect.x(), scene_rect.y(), scene_rect.width(), scene_rect.height()),
            karaoke_progress, motion_scale, motion_opacity)
        if key is not None and columns:
            key = (key, columns, column_pitch, column_align, row_step)
        if key is not None and key == getattr(self, '_static_caption_key', None):
            self.setVisible(bool(text.strip()))
            return
        self._static_caption_key = None
        from .caption_surface import surface_spec
        outline, shadow, blur, colored = surface_spec(surface, outline, shadow)
        accent = QColor(surface_color)
        if not accent.isValid(): accent = QColor("#55CCFF")
        if surface == "neon": outline_color = accent.name()
        self._internal = True
        self.setFont(font)
        if columns:
            from .production_caption import vertical_preview_html
            self.setHtml(vertical_preview_html(columns, column_pitch, column_align, row_step))
        else:
            self.setPlainText(text)
        self.setDefaultTextColor(QColor(color))
        # QTextDocument outline is drawn by Qt in the preview itself.
        doc = self.document()
        cursor = QTextCursor(doc)
        cursor.select(QTextCursor.Document)
        fmt = QTextCharFormat()
        if outline > 0:
            pen = QPen(QColor(outline_color) if QColor(outline_color).isValid() else QColor('#000000'))
            pen.setWidthF(float(outline))
            pen.setJoinStyle(Qt.RoundJoin)
            fmt.setTextOutline(pen)
        else:
            fmt.setTextOutline(QPen(Qt.NoPen))
        cursor.mergeCharFormat(fmt)
        if shadow > 0:
            effect = self.graphicsEffect()
            if not isinstance(effect, QGraphicsDropShadowEffect):
                effect = QGraphicsDropShadowEffect()
                self.setGraphicsEffect(effect)
            effect.setBlurRadius(max(1.0, float(shadow) * 1.7 + blur * 3))
            offset = 0 if surface in ("neon", "halo") else shadow if surface == "depth" else max(1.0, float(shadow) * .65)
            effect.setOffset(offset, offset)
            effect.setColor(accent if colored else QColor(0, 0, 0, 210))
            effect.setEnabled(True)
        elif self.graphicsEffect():
            self.graphicsEffect().setEnabled(False)
        # Transparent text item; no background panel behind the subtitles.
        # Use actual text width, not a nearly full-frame invisible drag rectangle.
        self.setTextWidth(-1)
        self.document().setDefaultTextOption(self._centered_option())
        self.setTextWidth(max(60, self.document().idealWidth() + 12))
        doc = self.document()
        doc.setDefaultTextOption(self._centered_option())
        rect = self.boundingRect()
        scene = self.scene().sceneRect()
        self.setTransformOriginPoint(rect.center())
        self.setScale(motion_scale)
        self.setOpacity(motion_opacity)
        # Match ASS center coordinates; only explicit drag or safe-position edits clamp.
        self.setPos(x-rect.center().x(), y-rect.center().y())
        if karaoke_progress is not None and text.strip():
            # Apply per-word highlighting to the live video text, no background panel.
            parts = split_karaoke_words(text)
            count = len(parts)
            phase = max(0.0, min(float(count), karaoke_progress))
            active = min(count, max(0, int(phase)))
            cursor = QTextCursor(doc)
            cursor.beginEditBlock()
            # Preserve the outline and shadow; reset only the foreground color.
            cursor.select(QTextCursor.Document)
            base_color = QTextCharFormat()
            base_color.setForeground(QColor(color))
            cursor.mergeCharFormat(base_color)
            for idx, (start, end) in enumerate(parts):
                if idx > active: break
                if idx == active and karaoke_effect == 'sweep':
                    # Approximate progressive fill by whole Unicode code points.
                    from .karaoke_clock import sweep_cursor_end
                    end = sweep_cursor_end(text, start, end, phase-active)
                    if end <= start:
                        break
                cursor.setPosition(start)
                cursor.setPosition(end, QTextCursor.KeepAnchor)
                fmt = QTextCharFormat()
                fmt.setForeground(QColor(highlight) if QColor(highlight).isValid() else QColor('#FFD700'))
                cursor.mergeCharFormat(fmt)
            cursor.endEditBlock()
        self.setVisible(bool(text.strip()))
        self._internal = False
        self._static_caption_key = key

    @staticmethod
    def _centered_option():
        from PySide6.QtGui import QTextOption
        option = QTextOption(); option.setAlignment(Qt.AlignHCenter)
        option.setWrapMode(QTextOption.NoWrap)
        return option

class VideoOverlayView(QGraphicsView):
    """A single video surface reused in embedded and fullscreen modes."""
    _preview_ready = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.canvas = QGraphicsScene(self)
        self.canvas.setSceneRect(0, 0, 1920, 1080)
        self.setScene(self.canvas)
        self.video_item = QGraphicsVideoItem()
        self.video_item.setSize(QSizeF(1920,1080))
        self._frame_clip = QGraphicsRectItem(0,0,1920,1080)
        self._frame_clip.setPen(QPen(Qt.NoPen)); self._frame_clip.setFlag(QGraphicsItem.ItemClipsChildrenToShape, True)
        self.canvas.addItem(self._frame_clip); self.video_item.setParentItem(self._frame_clip)
        self._source_size=(1920,1080); self._output_target=None; self._output_fit='contain'
        from .live_frame_blur import BlurBackdrop
        self._blur_backdrop = BlurBackdrop(self.video_item, self._frame_clip)
        self.setRenderHint(QPainter.Antialiasing, True)
        self.setRenderHint(QPainter.TextAntialiasing, True)
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet('background: black; border: none;')
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumSize(320, 180)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._fullscreen_mode = False
        self._safe_guides = False
        self._guide_margin = 6
        self._aspect = 16 / 9
        self._controls = None
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(2500)
        self._hide_timer.timeout.connect(self._hide_controls)
        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.setInterval(QApplication.doubleClickInterval())
        self._suppress_click_release = False
        self._click_timer.timeout.connect(self._click_play)
        self.on_play_pause = None
        self.on_fullscreen_toggle = None
        self._subtitle_press = False
        self._preview_viewport = self.viewport()
        self.setMouseTracking(True)
        self._preview_viewport.setMouseTracking(True)
        self._preview_viewport.installEventFilter(self)
        self._preview_ready = True

    def set_safe_guides(self, enabled, margin):
        self._safe_guides = bool(enabled)
        self._guide_margin = max(0, min(20, int(margin)))
        self.viewport().update()

    def drawForeground(self, painter, rect):
        super().drawForeground(painter, rect)
        if not self._preview_ready or not self._safe_guides:
            return
        scene = self.canvas.sceneRect()
        dx = scene.width() * self._guide_margin / 100
        dy = scene.height() * self._guide_margin / 100
        painter.save()
        try:
            painter.setClipRect(scene)
            pen = QPen(QColor('#69d6ba'))
            pen.setCosmetic(True)
            pen.setStyle(Qt.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            if getattr(self,'_output_target',None) and self._output_target[1]>self._output_target[0]:
                from .frame_preview_geometry import caption_guide
                gx,gy,gw,gh=caption_guide(getattr(self, "_portrait_safe_preset", "social"))
                painter.drawRect(QRectF(scene.x()+gx*scene.width(),scene.y()+gy*scene.height(),gw*scene.width(),gh*scene.height()))
            else:
                painter.drawRect(scene.adjusted(dx, dy, -dx, -dy))
            center = scene.center()
            if getattr(self, "_output_target", None) and self._output_target[1]>self._output_target[0]:
                center = QPointF(scene.x()+(gx+gw/2)*scene.width(), scene.y()+(gy+gh/2)*scene.height())
            painter.drawLine(QPointF(center.x(), scene.top()), QPointF(center.x(), scene.bottom()))
            painter.drawLine(QPointF(scene.left(), center.y()), QPointF(scene.right(), center.y()))
        finally:
            painter.restore()

    def _click_play(self):
        if callable(self.on_play_pause):
            self.on_play_pause()

    def eventFilter(self, obj, event):
        # Qt dispatches virtual events even during base construction and polishing.
        # Do not call viewport() here: that can synchronously dispatch another event.
        if not self._preview_ready:
            return super().eventFilter(obj, event)
        if obj is self._preview_viewport:
            if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                self._suppress_click_release = False
                self._subtitle_press = isinstance(self.itemAt(event.position().toPoint()), VideoSubtitleOverlay)
                if self._subtitle_press: self._click_timer.stop()
            if event.type() == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton:
                # Graphics subtitle drag interactions must not accidentally pause playback.
                if self._controls and self._fullscreen_mode:
                    self._show_controls()
                if not getattr(self, '_suppress_click_release', False) and not getattr(self, '_subtitle_press', False) and not (self.scene() and self.scene().mouseGrabberItem()):
                    self._click_timer.start()
                self._suppress_click_release = False
                return False
            if event.type() == QEvent.MouseButtonDblClick and event.button() == Qt.LeftButton:
                self._click_timer.stop()
                self._suppress_click_release = True
                if isinstance(self.itemAt(event.position().toPoint()), VideoSubtitleOverlay): return False
                if callable(self.on_fullscreen_toggle):
                    self.on_fullscreen_toggle()
                return True
        if self._controls and self._fullscreen_mode:
            if event.type() in (QEvent.MouseMove, QEvent.Enter, QEvent.MouseButtonPress, QEvent.MouseButtonRelease):
                self._show_controls()
        return super().eventFilter(obj, event)

    def set_controls(self, controls):
        # Reuse the same transport widget in the viewport, not a second player.
        self._controls = controls
        controls.setParent(self.viewport())
        for child in [controls, *controls.findChildren(QWidget)]:
            child.setMouseTracking(True)
            child.installEventFilter(self)
        self._position_controls()
        self._show_controls()

    def detach_controls(self):
        self._hide_timer.stop()
        controls, self._controls = self._controls, None
        if controls is not None:
            for child in [controls, *controls.findChildren(QWidget)]:
                child.removeEventFilter(self)
            controls.hide()
            controls.setParent(None)

    def _position_controls(self):
        if not self._controls: return
        width = max(1, self.viewport().width() - 24)
        self._controls.setFixedWidth(width)
        self._controls.adjustSize()
        self._controls.move(12, max(0, self.viewport().height() - self._controls.height() - 12))
        self._controls.raise_()

    def _show_controls(self):
        if self._preview_ready and self._controls and self._fullscreen_mode:
            self._controls.show()
            self._controls.raise_()
            self._hide_timer.start()

    def _hide_controls(self):
        if not self._controls or not self._fullscreen_mode:
            return
        # Never hide a control during seeking, hovering or a popup interaction.
        if (self._controls.rect().contains(self._controls.mapFromGlobal(QCursor.pos()))
                or any(slider.isSliderDown() for slider in self._controls.findChildren(QSlider))
                or QApplication.activePopupWidget() is not None):
            self._hide_timer.start()
            return
        self._controls.hide()

    def mouseMoveEvent(self, event):
        self._show_controls()
        super().mouseMoveEvent(event)

    def enterEvent(self, event):
        self._show_controls()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self._preview_ready and self._controls and self._fullscreen_mode:
            self._hide_timer.start()
        super().leaveEvent(event)

    def set_native_frame(self, width, height):
        if not (math.isfinite(width) and math.isfinite(height) and width>0 and height>0): return
        if self._source_size==(width,height): return
        self._source_size=(width,height)
        self.set_output_frame(self._output_target,self._output_fit)

    def set_output_frame(self, target, fit):
        from .live_frame import apply_surface
        self._output_target=target; self._output_fit=fit
        target=target or self._source_size
        width,height=apply_surface(self.video_item,self._frame_clip,self._source_size,target,fit if self._output_target else 'contain')
        self._aspect=width/height
        self.canvas.setSceneRect(0,0,width,height)
        self._blur_backdrop.configure(self._output_target, fit, width, height)
        self._fit_height(); self.fitInView(self.canvas.sceneRect(),Qt.KeepAspectRatio)
        self._position_controls(); self.viewport().update()

    def set_video_aspect(self, width, height):
        # Native-size notifications can repeat during playback or proxy changes.
        # Reject invalid metadata before changing the scene or layout.
        if not (math.isfinite(width) and math.isfinite(height) and width > 0 and height > 0):
            return
        aspect = width / height
        if not math.isfinite(aspect) or aspect <= 0:
            return
        scene_height = 1920 / aspect
        if not math.isfinite(scene_height) or scene_height <= 0:
            return
        if aspect == self._aspect:
            return
        self._aspect = aspect
        self.video_item.setSize(QSizeF(1920, scene_height))
        self.canvas.setSceneRect(0, 0, 1920, scene_height)
        self.updateGeometry()
        self._fit_height()
        self.fitInView(self.canvas.sceneRect(), Qt.KeepAspectRatio)
        self._position_controls()

    def _fit_height(self):
        if self._fullscreen_mode:
            self.setMaximumHeight(16777215)
            return
        width = max(320, self.viewport().width())
        target = preview_height(width, self._aspect, max(180, self.window().height() - 380))
        if self.maximumHeight() != target:
            self.setMaximumHeight(target)
        if self.minimumHeight() != target:
            self.setMinimumHeight(target)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._preview_ready:
            return
        self._fit_height()
        self.fitInView(self.canvas.sceneRect(), Qt.KeepAspectRatio)
        self._position_controls()

class SpeakerEditorDelegate(QStyledItemDelegate):
    """Tall, padding-safe editor for Windows high-DPI table cells."""
    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.setObjectName('speakerCellEditor')
        editor.setMinimumHeight(34)
        editor.setStyleSheet('QLineEdit#speakerCellEditor { padding: 4px 9px; margin: 0px; border-radius: 4px; }')
        return editor

    def updateEditorGeometry(self, editor, option, index):
        editor.setGeometry(option.rect.adjusted(2, 2, -2, -2))


class AudioPreview(QWidget):
    """In-app audio player with timeline and waveform preview for WAV files."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._player=None
        self.audio=None
        self.path=''
        self._samples=[]
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.setObjectName("audioPreviewPanel")
        outer=QVBoxLayout(self)
        outer.setContentsMargins(0, 2, 0, 2)
        outer.setSpacing(4)
        top=QHBoxLayout()
        self.caption=_RemovalStatusLabel('Chưa chọn tệp âm thanh')
        top.addWidget(self.caption,1)
        self.play_button=QPushButton('▶ Phát')
        self.play_button.clicked.connect(self.toggle)
        self.play_button.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Minimum)
        top.addWidget(self.play_button)
        self.stop_button=QPushButton('■ Dừng')
        self.stop_button.clicked.connect(self.stop)
        top.addWidget(self.stop_button)
        outer.addLayout(top)
        self.wave=Waveform()
        outer.addWidget(self.wave)
        line=QHBoxLayout()
        self.position=QSlider(Qt.Horizontal)
        self.position.setRange(0,1000)
        self.position.sliderMoved.connect(self.seek)
        line.addWidget(self.position,1)
        self.clock=QLabel('00:00 / 00:00')
        line.addWidget(self.clock)
        outer.addLayout(line)
    @property
    def player(self):
        # Construct on the GUI thread only when a caller requests playback.
        if self._player is None:
            player = QMediaPlayer(self)
            self.audio = QAudioOutput(self)
            player.setAudioOutput(self.audio)
            self._player = player
            player.positionChanged.connect(self.update_position)
            player.durationChanged.connect(self.update_position)
            player.playbackStateChanged.connect(lambda _:self.play_button.setText('Ⅱ Tạm dừng' if player.playbackState()==QMediaPlayer.PlayingState else '▶ Phát'))
        return self._player
    def stop(self):
        if self._player is not None: self._player.stop()
    def pause(self):
        if self._player is not None: self._player.pause()
    def load(self,path):
        p=Path(path).expanduser()
        if not p.is_file():raise FileNotFoundError(str(p))
        self.player.stop()
        self.path=str(p.resolve())
        self.caption.setText(p.name)
        self.player.setSource(QUrl.fromLocalFile(self.path))
        self.wave.load(p)
        self.update_position()
    def toggle(self):
        if not self.path:return
        if self.player.playbackState()==QMediaPlayer.PlayingState:self.player.pause()
        else:self.player.play()
    def seek(self,value):
        if self._player is None: return
        duration=self.player.duration()
        if duration>0:self.player.setPosition(int(duration*value/1000))
    def update_position(self,*_):
        duration=self.player.duration()
        pos=self.player.position()
        self.position.blockSignals(True)
        self.position.setValue(int(pos*1000/duration) if duration else 0)
        self.position.blockSignals(False)
        def fmt(ms):return f'{ms//60000:02d}:{(ms//1000)%60:02d}'
        self.clock.setText(f'{fmt(pos)} / {fmt(duration)}')

class Waveform(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.values=[]
        self.setMinimumHeight(32)
    def load(self,path):
        self.values=[]
        try:
            import soundfile as sf
            import numpy as np
            with sf.SoundFile(str(path)) as f:
                count=min(240,max(1,len(f)))
                step=max(1,len(f)//count)
                for _ in range(count):
                    data=f.read(step,dtype='float32',always_2d=True)
                    if not len(data):break
                    self.values.append(float(np.max(np.abs(data))))
        except Exception:
            pass
        self.update()
    def paintEvent(self,event):
        painter=QPainter(self)
        painter.fillRect(self.rect(),QColor('#0b1528'))
        if not self.values:return
        painter.setPen(QPen(QColor('#5db9f7'),2))
        width=self.width();height=self.height();n=len(self.values)
        for i,v in enumerate(self.values):
            x=int((i+.5)*width/n)
            half=max(1,int(v*(height/2-3)))
            painter.drawLine(x,height//2-half,x,height//2+half)
        painter.end()

class SubtitlePositionCanvas(QWidget):
    """Interactive 16:9 positioning guide; independent of the video renderer."""
    positionChanged = Signal(int, int)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(118)
        self.text = 'Phụ đề mẫu'
        self.x, self.y = 960, 970
        self.setToolTip('Nhấp vào vị trí muốn đặt phụ đề trên khung hình 16:9')
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(4,4,-4,-4)
        p.fillRect(rect, QColor('#192d47'))
        p.setPen(QPen(QColor('#426080'), 1))
        for i in range(1,3):
            xx = rect.left()+rect.width()*i//3
            yy = rect.top()+rect.height()*i//3
            p.drawLine(xx,rect.top(),xx,rect.bottom())
            p.drawLine(rect.left(),yy,rect.right(),yy)
        px = rect.left() + int(self.x*rect.width()/1920)
        py = rect.top() + int(self.y*rect.height()/1080)
        p.setPen(QColor('white'))
        from PySide6.QtCore import QRect
        label_rect = QRect(max(rect.left(),px-130),max(rect.top(),py-16),260,32)
        p.drawText(label_rect,Qt.AlignCenter,self.text[:58])
        p.setPen(QPen(QColor('#55b7ff'),2))
        p.drawEllipse(px-4,py-4,8,8)
    def mousePressEvent(self, event):
        rect = self.rect().adjusted(4,4,-4,-4)
        if rect.width() <= 0 or rect.height() <= 0: return
        self.x = max(0,min(1920,round((event.position().x()-rect.left())*1920/rect.width())))
        self.y = max(0,min(1080,round((event.position().y()-rect.top())*1080/rect.height())))
        self.update()
        self.positionChanged.emit(self.x,self.y)

