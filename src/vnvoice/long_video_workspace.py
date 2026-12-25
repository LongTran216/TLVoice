import logging
_logger = logging.getLogger(__name__)
"""Compact Qt workspace using the shared task queue and offline composer."""
from pathlib import Path
from dataclasses import asdict
import json
import hashlib
import os
import subprocess
import math
import tempfile
import threading
from PySide6.QtCore import Qt, QUrl, QTimer, QSettings, QSize, Signal, QEvent, QPointF
from PySide6.QtGui import QDesktopServices, QPixmap, QIcon, QPainter, QColor, QFont, QPen, QPolygonF, QLinearGradient
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QGroupBox,QLabel,QPushButton,QListWidget,QListWidgetItem,QAbstractItemView,QLineEdit,QComboBox,QCheckBox,QDoubleSpinBox,QSpinBox,QFileDialog,QMessageBox,QColorDialog,QInputDialog,QToolButton,QSplitter,QSlider,QScrollArea,QSizePolicy,QStyle,QMenu,QDialog,QTableWidget,QTableWidgetItem,QHeaderView,QDialogButtonBox,QAbstractSpinBox)
from .long_video_composer import ComposeOptions, compose_long_video, inspect_composition, _verify_snapshot
from .slideshow_engine import (
    IMAGE_SUFFIXES,
    build_auto_chapter_manifest,
    build_slideshow_manifest_payload,
    describe_slideshow_timeline,
    analyze_slideshow_visuals,
    is_image_source,
    is_slideshow_manifest,
    load_slideshow_manifest,
    rescale_slideshow_entries,
)
from .audio_waveform import (
    WAVEFORM_COLOR_HEX,
    normalize_hex_color,
    resolve_waveform_hex,
    WAVEFORM_COLOR_OPTIONS,
    WAVEFORM_ORIENTATION_OPTIONS,
    WAVEFORM_POSITION_OPTIONS,
    WAVEFORM_PRESETS,
    WAVEFORM_STYLE_OPTIONS,
    extract_waveform_envelope,
    waveform_geometry,
)
from .smart_runtime import detect_hardware_profile, run_preflight_audit
from .composer_cache_manager import maintain_cache
from .composer_overview import duration_text, overview_text, source_detail
from .ui_icons import studio_preview_icon
from .studio_palette import preview_transport_style
from .composer_design import composer_style
from .composer_layout_state import decode_splitter_sizes, encode_splitter_sizes


_THUMB_W, _THUMB_H = 56, 32


def _make_canvas_icon(pixmap: QPixmap | None, badge: str = '', accent: str = '#10b981') -> QIcon:
    canvas = QPixmap(_THUMB_W, _THUMB_H)
    canvas.fill(QColor('#181b22'))
    p = QPainter(canvas)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    if pixmap is not None and not pixmap.isNull():
        scaled = pixmap.scaled(_THUMB_W, _THUMB_H, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        x = (_THUMB_W - scaled.width()) // 2
        y = (_THUMB_H - scaled.height()) // 2
        p.drawPixmap(x, y, scaled)
    else:
        p.setPen(QColor('#334155'))
        p.drawRoundedRect(0, 0, _THUMB_W - 1, _THUMB_H - 1, 3, 3)
    if badge:
        bw = max(18, len(badge) * 7 + 6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(accent))
        p.drawRoundedRect(_THUMB_W - bw - 2, _THUMB_H - 13, bw, 11, 2, 2)
        p.setPen(QColor('#0b1117'))
        f = QFont()
        f.setPointSize(6)
        f.setBold(True)
        p.setFont(f)
        p.drawText(_THUMB_W - bw - 2, _THUMB_H - 13, bw, 11, Qt.AlignCenter, badge)
    p.end()
    return QIcon(canvas)


def _extract_video_thumb_file(video_path: str) -> str | None:
    try:
        src = Path(video_path).resolve()
        st = src.stat()
        cache_dir = Path(tempfile.gettempdir()) / 'vnvoice_thumbs'
        cache_dir.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha1(f'{src}|{st.st_mtime_ns}|{st.st_size}'.encode('utf-8')).hexdigest()[:20]
        out = cache_dir / f'{digest}.jpg'
        if out.is_file() and out.stat().st_size > 128:
            return str(out)
        from .runtime_diagnostics import require_executable
        ff = require_executable('ffmpeg')
        for ss in ('0.5', '0'):
            proc = subprocess.run(
                [ff, '-hide_banner', '-nostdin', '-nostats', '-v', 'error', '-y',
                 '-ss', ss, '-i', str(src), '-frames:v', '1',
                 '-vf', f'scale={_THUMB_W*2}:{_THUMB_H*2}:force_original_aspect_ratio=decrease',
                 '-q:v', '5', str(out)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
            if proc.returncode == 0 and out.is_file() and out.stat().st_size > 128:
                return str(out)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        return None
    return None


class ClipList(QListWidget):
    """Explorer file drops coexist with internal reorder, displaying real media thumbnails."""
    extensions={'.mp4','.mkv','.mov','.avi','.webm','.m4v','.ts','.mpeg','.mpg','.wmv','.json', *IMAGE_SUFFIXES}
    _thumb_ready = Signal(str, str)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._icon_cache = {}
        self._pending_thumbs = set()
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTextElideMode(Qt.ElideMiddle)
        self.setSpacing(1)
        if self.extensions == ClipList.extensions:
            self.setIconSize(QSize(_THUMB_W, _THUMB_H))
        else:
            self.setIconSize(QSize(24, 24))
        self._thumb_ready.connect(self._apply_video_thumb)

    def _build_visual_icon(self, path: str) -> QIcon:
        key = str(path)
        try:
            st = Path(key).stat()
            cache_key = (key, st.st_mtime_ns, st.st_size)
        except OSError:
            return _make_canvas_icon(None, '?', '#f59e0b')
        if cache_key in self._icon_cache:
            return self._icon_cache[cache_key]
        if is_image_source(key):
            icon = _make_canvas_icon(QPixmap(key))
            if len(self._icon_cache) > 128:
                self._icon_cache.clear()
            self._icon_cache[cache_key] = icon
            return icon
        if is_slideshow_manifest(key):
            first_img = None
            try:
                entries, _tr, _st = load_slideshow_manifest(key, require_match=False)
                if entries:
                    first_img = QPixmap(str(entries[0][0]))
            except (ValueError, OSError):
                first_img = None
            icon = _make_canvas_icon(first_img, 'SL', '#38bdf8')
            self._icon_cache[cache_key] = icon
            return icon
        # Video file: show clean placeholder immediately, extract frame on daemon thread.
        placeholder = _make_canvas_icon(None, 'VID', '#a78bfa')
        if key not in self._pending_thumbs:
            self._pending_thumbs.add(key)
            def _worker(vp=key):
                thumb = _extract_video_thumb_file(vp)
                if thumb:
                    self._thumb_ready.emit(vp, thumb)
            threading.Thread(target=_worker, daemon=True).start()
        return placeholder

    def _apply_video_thumb(self, video_path: str, thumb_path: str):
        self._pending_thumbs.discard(video_path)
        pix = QPixmap(thumb_path)
        if pix.isNull():
            return
        icon = _make_canvas_icon(pix, 'VID', '#a78bfa')
        try:
            st = Path(video_path).stat()
            self._icon_cache[(video_path, st.st_mtime_ns, st.st_size)] = icon
        except OSError:
            pass
        for i in range(self.count()):
            it = self.item(i)
            if it and it.data(Qt.UserRole) == video_path:
                it.setIcon(icon)

    def add_paths(self, paths):
        is_visual = (self.extensions == ClipList.extensions)
        for path in paths:
            s_path = str(path)
            item = QListWidgetItem(Path(s_path).name)
            item.setData(Qt.UserRole, s_path)
            item.setToolTip(s_path)
            if is_visual:
                item.setIcon(self._build_visual_icon(s_path))
                item.setSizeHint(QSize(0, _THUMB_H + 6))
            else:
                item.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
            self.addItem(item)

    def _local_videos(self,event):
        return [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile() and Path(u.toLocalFile()).is_file() and Path(u.toLocalFile()).suffix.lower() in self.extensions]
    def dragEnterEvent(self,event):
        if self._local_videos(event): event.acceptProposedAction()
        else: super().dragEnterEvent(event)
    def dragMoveEvent(self,event):
        if self._local_videos(event): event.acceptProposedAction()
        else: super().dragMoveEvent(event)
    def dropEvent(self,event):
        paths=self._local_videos(event)
        if paths:
            self.add_paths(paths); event.setDropAction(Qt.CopyAction); event.accept()
        elif event.source() is self: super().dropEvent(event)
        else: event.ignore()


class AudioList(ClipList):
    extensions={'.wav','.mp3','.m4a','.aac','.flac','.ogg','.opus','.wma','.aiff'}



_SPECTRUM_STOPS = {
    'emerald': ['#059669', '#10b981', '#6ee7b7'],
    'sky': ['#0284c7', '#38bdf8', '#bae6fd'],
    'amber': ['#d97706', '#f59e0b', '#fde68a'],
    'rose': ['#e11d48', '#fb7185', '#fecdd3'],
    'white': ['#cbd5e1', '#f1f5f9', '#ffffff'],
}


class _WaveformOverlay(QWidget):
    """Borderless flexible waveform visualizer (horizontal/vertical, size, length, opacity)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.wf_style = 'off'
        self.wf_color = 'white'
        self.wf_orientation = 'horizontal'
        self.wf_position = 'bottom'
        self.wf_size = 100
        self.wf_length = 84
        self.wf_opacity = 95
        self.wf_custom_hex = ''
        self.wf_pos_x = -1
        self.wf_pos_y = -1
        self.drag_active = False
        self.progress_bar_on = False
        self.envelope = []
        self.duration_s = 0.0
        self.pos_ms = 0
        self.playing = False
        self.phase = 0.0
        self.is_demo = True
        self._peaks = [0.0] * 48
        self.hide()

    def configure(self, style, color, position, progress_bar_on, orientation='horizontal', size=100, length=84, opacity=95, custom_hex='', pos_x=-1, pos_y=-1):
        self.wf_style = style or 'off'
        self.wf_color = color if color in WAVEFORM_COLOR_HEX else 'white'
        self.wf_orientation = orientation if orientation in ('horizontal', 'vertical') else 'horizontal'
        self.wf_position = position if position in ('bottom', 'center', 'top', 'left', 'right') else 'bottom'
        self.wf_size = max(40, min(200, int(size or 100)))
        self.wf_length = max(25, min(100, int(length or 84)))
        self.wf_opacity = max(30, min(100, int(opacity or 95)))
        self.wf_custom_hex = normalize_hex_color(custom_hex)
        self.wf_pos_x = int(pos_x) if pos_x is not None else -1
        self.wf_pos_y = int(pos_y) if pos_y is not None else -1
        self.progress_bar_on = bool(progress_bar_on)
        self.setVisible(self.wf_style != 'off')
        self.update()

    def set_envelope(self, envelope, duration_s):
        self.envelope = list(envelope or [])
        self.duration_s = float(duration_s or 0.0)
        self.is_demo = not bool(self.envelope and self.duration_s > 0.05)
        self.update()

    def set_playback(self, pos_ms, playing):
        self.pos_ms = max(0, int(pos_ms or 0))
        self.playing = bool(playing)
        self.update()

    def advance_phase(self, step=0.16):
        self.phase += step
        if self.phase > 628.318:
            self.phase = 0.0
        if self.isVisible():
            self.update()

    def _sample(self, rel, seed=0.0):
        if self.envelope and self.duration_s > 0.05 and self.playing:
            n = len(self.envelope)
            center = int((self.pos_ms / 1000.0) / self.duration_s * n)
            span = max(20, min(96, n // 14))
            idx = max(0, min(n - 1, int(center + (rel - 0.5) * span)))
            v0 = self.envelope[max(0, idx - 1)]
            v1 = self.envelope[idx]
            v2 = self.envelope[min(n - 1, idx + 1)]
            return max(0.04, min(1.0, v0 * 0.22 + v1 * 0.56 + v2 * 0.22))
        t = self.phase
        taper = 0.35 + 0.65 * math.sin(rel * math.pi)
        w1 = abs(math.sin(rel * 11.5 + t + seed))
        w2 = abs(math.cos(rel * 6.2 - t * 0.8 + seed * 1.3))
        return max(0.04, min(0.95, (0.16 + 0.56 * w1 + 0.26 * w2) * taper))

    def paintEvent(self, _event):
        if self.wf_style == 'off' or self.width() < 60 or self.height() < 60:
            return
        w, h = self.width(), self.height()
        gen_w, gen_h, box_w, box_h, x, y = waveform_geometry(
            w, h,
            orientation=self.wf_orientation,
            position=self.wf_position,
            size=self.wf_size,
            length=self.wf_length,
            progress_bar=self.progress_bar_on,
            pos_x=self.wf_pos_x,
            pos_y=self.wf_pos_y,
        )

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setOpacity(self.wf_opacity / 100.0)

        # Draw cleanly in logical horizontal space (0..gen_w, 0..gen_h), rotating automatically for vertical!
        painter.save()
        if self.wf_orientation == 'vertical':
            if self.wf_position == 'right':
                # Rotate 90° CCW so bars sit anchored along right edge pulsing leftward.
                painter.translate(x, y + box_h)
                painter.rotate(-90.0)
            else:
                # Rotate 90° CW so bars sit anchored along left edge pulsing rightward.
                painter.translate(x + box_w, y)
                painter.rotate(90.0)
            lx, ly, lw, lh = 0.0, 0.0, float(gen_w), float(gen_h)
        else:
            lx, ly, lw, lh = float(x), float(y), float(box_w), float(box_h)

        accent = QColor(resolve_waveform_hex(self.wf_color, self.wf_custom_hex))
        shadow = QColor(0, 0, 0, 120)
        mid_y = ly + lh / 2.0

        if self.wf_style == 'line':
            steps = 96
            pts, s_pts = [], []
            for i in range(steps + 1):
                rel = i / steps
                amp = self._sample(rel)
                taper = math.sin(rel * math.pi)
                osc = math.sin(rel * 34.0 + self.phase * 1.9) * 0.72 + math.sin(rel * 17.0 - self.phase * 1.1) * 0.28
                py = mid_y + osc * amp * taper * (lh * 0.46)
                px = lx + rel * lw
                pts.append(QPointF(px, py))
                s_pts.append(QPointF(px, py + 1.4))
            painter.setPen(QPen(shadow, 2.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawPolyline(QPolygonF(s_pts))
            glow = QColor(accent); glow.setAlpha(68)
            painter.setPen(QPen(glow, 5.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawPolyline(QPolygonF(pts))
            painter.setPen(QPen(accent, 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawPolyline(QPolygonF(pts))

        elif self.wf_style == 'mirror':
            bars = max(16, min(64, int(lw / 8)))
            gap = max(1.8, lw / (bars * 3.2))
            bw = max(1.6, (lw - gap * (bars - 1)) / bars)
            painter.setPen(Qt.NoPen)
            for i in range(bars):
                rel = i / max(1, bars - 1)
                taper = 0.22 + 0.78 * (math.sin(rel * math.pi) ** 0.75)
                amp = self._sample(rel, seed=0.6) * taper
                bh = max(2.5, amp * lh * 0.94)
                bx = lx + i * (bw + gap)
                by = mid_y - bh / 2.0
                rad = min(bw / 2.0, bh / 2.0)
                painter.setBrush(shadow)
                painter.drawRoundedRect(bx, by + 1.2, bw, bh, rad, rad)
                col = QColor(accent); col.setAlpha(235)
                painter.setBrush(col)
                painter.drawRoundedRect(bx, by, bw, bh, rad, rad)

        elif self.wf_style == 'pulse':
            steps = 80
            upper, lower = [], []
            for i in range(steps + 1):
                rel = i / steps
                taper = math.sin(rel * math.pi) ** 0.65
                amp = self._sample(rel, seed=1.4) * taper
                half = max(1.2, amp * lh * 0.48)
                px = lx + rel * lw
                upper.append(QPointF(px, mid_y - half))
                lower.append(QPointF(px, mid_y + half))
            fill_grad = QLinearGradient(0, ly, 0, ly + lh)
            c_edge = QColor(accent); c_edge.setAlpha(155)
            c_mid = QColor(accent); c_mid.setAlpha(45)
            fill_grad.setColorAt(0.0, c_edge)
            fill_grad.setColorAt(0.5, c_mid)
            fill_grad.setColorAt(1.0, c_edge)
            painter.setPen(Qt.NoPen)
            painter.setBrush(fill_grad)
            painter.drawPolygon(QPolygonF(upper + list(reversed(lower))))
            painter.setPen(QPen(accent, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawPolyline(QPolygonF(upper))
            painter.drawPolyline(QPolygonF(lower))

        elif self.wf_style == 'bars':
            bars = max(12, min(48, int(lw / 10)))
            gap = max(2.0, lw / (bars * 2.8))
            bw = max(1.8, (lw - gap * (bars - 1)) / bars)
            grad = QLinearGradient(0, ly + lh, 0, ly)
            c_low = QColor(accent); c_low.setAlpha(165)
            c_hi = QColor(accent).lighter(128); c_hi.setAlpha(245)
            grad.setColorAt(0.0, c_low)
            grad.setColorAt(1.0, c_hi)
            painter.setPen(Qt.NoPen)
            for i in range(bars):
                rel = i / max(1, bars - 1)
                contour = 0.55 + 0.45 * math.sin(rel * math.pi)
                amp = max(0.06, min(1.0, self._sample(rel, seed=2.0) * contour))
                prev = self._peaks[i]
                self._peaks[i] = max(amp, prev - 0.035)
                bh = max(2.5, amp * (lh - 5))
                bx = lx + i * (bw + gap)
                by = ly + lh - bh
                rad = bw / 2.0
                painter.setBrush(shadow)
                painter.drawRoundedRect(bx, by + 1.2, bw, bh, rad, rad)
                painter.setBrush(grad)
                painter.drawRoundedRect(bx, by, bw, bh, rad, rad)
                peak_y = max(ly, ly + lh - self._peaks[i] * (lh - 5) - 4.0)
                cap = QColor(accent).lighter(145); cap.setAlpha(220)
                painter.setBrush(cap)
                painter.drawRoundedRect(bx, peak_y, bw, 2.0, 1.0, 1.0)

        else:  # spectrum
            bars = max(16, min(48, int(lw / 9)))
            gap = max(1.6, lw / (bars * 3.8))
            bw = max(1.6, (lw - gap * (bars - 1)) / bars)
            stops = _SPECTRUM_STOPS.get(self.wf_color, _SPECTRUM_STOPS['white'])
            grad = QLinearGradient(lx, 0, lx + lw, 0)
            grad.setColorAt(0.0, QColor(stops[0]))
            grad.setColorAt(0.5, QColor(stops[1]))
            grad.setColorAt(1.0, QColor(stops[2]))
            painter.setPen(Qt.NoPen)
            for i in range(bars):
                rel = i / max(1, bars - 1)
                bass_mid = 1.0 - 0.30 * abs(rel - 0.32)
                amp = max(0.05, min(1.0, self._sample(rel, seed=0.5) * bass_mid))
                bh = max(2.5, amp * (lh - 2))
                bx = lx + i * (bw + gap)
                by = ly + lh - bh
                rad = bw / 2.0
                painter.setOpacity((self.wf_opacity / 100.0) * (0.65 + 0.33 * amp))
                painter.setBrush(grad)
                painter.drawRoundedRect(bx, by, bw, bh, rad, rad)

        painter.restore()

        if self.drag_active:
            painter.setOpacity(0.85)
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QColor('#38bdf8'), 1.2, Qt.DashLine))
            painter.drawRect(x, y, box_w, box_h)

        if self.progress_bar_on:
            painter.setOpacity(1.0)
            frac = max(0.0, min(1.0, (self.pos_ms / 1000.0) / self.duration_s)) if self.duration_s > 0.05 else 0.0
            bar_h = max(3, round(h * 0.010))
            painter.setBrush(QColor(255, 255, 255, 65))
            painter.drawRect(0, h - bar_h, w, bar_h)
            painter.setBrush(accent)
            painter.drawRect(0, h - bar_h, int(w * frac), bar_h)

        painter.end()


class LongVideoWorkspace(QWidget):
    _waveform_ready = Signal(int, object, float)

    def __init__(self, owner):
        super().__init__(); self.owner=owner; self.last_output=''; self.last_preview=''; self._sample_revision=None; self._sample_identity=None; self._preview_player=None; self._preview_audio=None; self._preview_path=''; self._slide_active=False; self._slide_playing=False; self._slide_has_audio=False; self._slide_entries=[]; self._slide_audio_paths=[]; self._slide_audio_offsets_ms=[]; self._slide_audio_idx=0; self._slide_audio_player=None; self._slide_audio_out=None; self._slide_total_ms=0; self._slide_pos_ms=0; self._slide_last_idx=-1; self._slide_pixmap_cache={}; self._slide_timer=QTimer(self); self._slide_timer.setInterval(80); self._slide_timer.timeout.connect(self._slide_tick); self._wf_token=0; self._wf_source_key=None; self._wf_timer=QTimer(self); self._wf_timer.setInterval(65); self._wf_timer.timeout.connect(self._wf_tick); self._waveform_ready.connect(self._on_waveform_ready); owner._long_video_workspace=self
        self.setObjectName("composerWorkspace"); self.apply_theme(); root=QVBoxLayout(self); root.setSpacing(6); root.setContentsMargins(6,6,6,6); self._revision=0; self._overview_base=""; self._refresh_pending=False
        self._layout_settings=QSettings('VNVoice','Studio80')
        def button(label, callback, row):
            b=QPushButton(label); b.setMinimumHeight(24);  b.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Fixed); b.clicked.connect(callback); row.addWidget(b); return b
        def tool(label, callback, row, checkable=False):
            b=QToolButton(); b.setText(label); b.setCheckable(checkable); b.setMinimumHeight(24); b.setAutoRaise(False); b.setToolButtonStyle(Qt.ToolButtonTextOnly); b.clicked.connect(callback); row.addWidget(b); return b
        def icon_tool(label, callback, row, standard):
            b=tool('',callback,row); b.setIcon(self.style().standardIcon(standard)); b.setIconSize(QSize(16,16)); b.setToolButtonStyle(Qt.ToolButtonIconOnly); b.setFixedSize(26,26); b.setMinimumSize(26,26); b.setToolTip(label); b.setAccessibleName(label); return b
        split=QSplitter(Qt.Horizontal); self.workspace_split=split; split.setHandleWidth(5); root.addWidget(split,1)
        source=QGroupBox('Nguồn'); body=QVBoxLayout(source); body.setSpacing(5); body.setContentsMargins(8,10,8,8); source_scroll=QScrollArea(); source_scroll.setWidgetResizable(True); source_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); source_scroll.setWidget(source); source_scroll.setMinimumWidth(290); split.addWidget(source_scroll)
        self.video_count=QLabel('Hình · 0 nguồn'); video_header=QHBoxLayout(); video_header.setSpacing(3); video_header.addWidget(self.video_count,1)
        add_video=tool('+',self.add_clips,video_header); add_video.setFixedSize(26,26); add_video.setMinimumSize(26,26); add_video.setToolTip('Thêm video, ảnh tĩnh hoặc manifest slideshow JSON'); add_video.setAccessibleName('Thêm nguồn hình'); body.addLayout(video_header)
        ss_row=QHBoxLayout(); ss_row.setSpacing(4)
        btn_autosync=tool('Auto-Sync',self.auto_sync_chapters,ss_row); btn_autosync.setToolTip('Tự gắn ảnh khớp thời lượng từng chương audio'); btn_autosync.setStyleSheet('padding: 1px 6px;')
        btn_timeline=tool('Timeline',self.preview_slideshow_timeline,ss_row); btn_timeline.setToolTip('Xem timeline & kiểm tra lệch tỷ lệ ảnh'); btn_timeline.setStyleSheet('padding: 1px 6px;')
        btn_preflight=tool('Kiểm tra',self.run_preflight,ss_row); btn_preflight.setToolTip('Kiểm tra nhanh nguồn, dung lượng & tỷ lệ trước khi xuất'); btn_preflight.setStyleSheet('padding: 1px 6px;')
        slideshow_btn=tool('⋯',lambda:None,ss_row); slideshow_btn.setFixedSize(28,24); slideshow_btn.setMinimumSize(28,24); slideshow_btn.setStyleSheet('QToolButton::menu-indicator { image: none; width: 0; }'); slideshow_btn.setToolTip('Thêm công cụ slideshow & tự cấu hình máy'); slideshow_btn.setAccessibleName('Tác vụ slideshow')
        ss_menu=QMenu(slideshow_btn); ss_menu.addAction('Auto-Chapter Sync (gắn ảnh theo chương)…',self.auto_sync_chapters); ss_menu.addAction('Tạo slideshow JSON từ nhiều ảnh…',self.create_slideshow_manifest); ss_menu.addAction('Xem Mini Storyboard & timeline',self.preview_slideshow_timeline); ss_menu.addSeparator(); ss_menu.addAction('Kiểm tra nhanh trước khi xuất (Preflight)',self.run_preflight); ss_menu.addAction('Tự chọn cấu hình theo máy',self.apply_auto_hardware_profile); slideshow_btn.setMenu(ss_menu); slideshow_btn.setPopupMode(QToolButton.InstantPopup)
        ss_row.addStretch(1); body.addLayout(ss_row)
        self.clips=ClipList(); self.clips.setSelectionMode(QAbstractItemView.ExtendedSelection); self.clips.setDragDropMode(QAbstractItemView.DragDrop); self.clips.setDefaultDropAction(Qt.MoveAction); self.clips.setAcceptDrops(True); self.clips.setToolTip('Kéo video, ảnh tĩnh hoặc slideshow JSON từ Explorer vào đây; kéo dòng để đổi thứ tự.'); self.clips.setMinimumHeight(48); self.clips.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Ignored); self.clips.setUniformItemSizes(True);  body.addWidget(self.clips,1)
        self.bind_source_actions(self.clips, video_header, icon_tool, self.remove_clips, lambda:self.move(-1), lambda:self.move(1)); self.clips.itemDoubleClicked.connect(lambda _:self.open_clip())
        self.audio_count=QLabel('Audio · 0 chương'); audio_header=QHBoxLayout(); audio_header.setSpacing(2); audio_header.addWidget(self.audio_count,1); add_audio=tool('+',self.pick_audio,audio_header); add_audio.setFixedSize(26,26); add_audio.setToolTip('Thêm audio'); add_audio.setAccessibleName('Thêm audio'); body.addLayout(audio_header)
        self.audio=AudioList(); self.audio.setSelectionMode(QAbstractItemView.ExtendedSelection); self.audio.setDragDropMode(QAbstractItemView.DragDrop); self.audio.setDefaultDropAction(Qt.MoveAction); self.audio.setAcceptDrops(True); self.audio.setMinimumHeight(48); self.audio.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Ignored); self.audio.setUniformItemSizes(True);  self.audio.setToolTip('Kéo audio từ Explorer; kéo dòng để đổi thứ tự chương.'); body.addWidget(self.audio,1)
        self.bind_source_actions(self.audio, audio_header, icon_tool, lambda:self.remove_items(self.audio), lambda:self.move(-1,self.audio), lambda:self.move(1,self.audio)); self.audio.itemDoubleClicked.connect(lambda _:self.listen_audio())
        right=QWidget(); right_body=QVBoxLayout(right); right_body.setContentsMargins(0,0,0,0); split.addWidget(right); split.setStretchFactor(0,1); split.setStretchFactor(1,1)
        preview=QGroupBox('Xem trước'); pv=QVBoxLayout(preview); pv.setContentsMargins(6,8,6,6); pv.setSpacing(4); right_body.addWidget(preview,1)
        self.preview_mode=QComboBox(preview); self.preview_mode.addItems(['Video nguồn','Audio chương','Mẫu xuất']); self.preview_mode.hide()
        self.preview_mode.currentIndexChanged.connect(self.reset_preview_source)
        self.preview_mode.currentIndexChanged.connect(self.update_preview_actions)
        self.preview_host=QWidget(); self.preview_layout=QVBoxLayout(self.preview_host); self.preview_layout.setContentsMargins(0,0,0,0); self.preview_host.setMinimumHeight(96); self.preview_host.setObjectName('composerPreviewSurface'); self.preview_host.setStyleSheet('QWidget#composerPreviewSurface {background: #101114; border-radius: 5px;}'); pv.addWidget(self.preview_host,1)
        self._slide_preview_label=QLabel(); self._slide_preview_label.setAlignment(Qt.AlignCenter); self._slide_preview_label.setMinimumSize(1,1); self._slide_preview_label.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored); self._slide_preview_label.hide(); self.preview_layout.addWidget(self._slide_preview_label,1); self.preview_hint=QLabel('Nhấp đúp vào video, ảnh, slideshow JSON hoặc audio để xem trước.'); self.preview_hint.setAlignment(Qt.AlignCenter); self.preview_hint.setWordWrap(True); self.preview_layout.addWidget(self.preview_hint)
        self._waveform_overlay=_WaveformOverlay(self.preview_host); self.preview_host.installEventFilter(self)
        self.preview_controls=QWidget(); self.preview_controls.setObjectName('videoFloatingControls'); controls=QVBoxLayout(self.preview_controls); controls.setContentsMargins(10,5,10,5); controls.setSpacing(3)
        self.preview_seek=QSlider(Qt.Horizontal); self.preview_seek.setRange(0,0); self.preview_seek.actionTriggered.connect(lambda _:self.seek_preview(self.preview_seek.sliderPosition())); self.preview_seek.setAccessibleName('Vị trí phát'); controls.addWidget(self.preview_seek)
        row=QHBoxLayout(); row.setSpacing(5)
        def media_icon(name,label,callback,checkable=False):
            b=QToolButton(); b.setIcon(studio_preview_icon(name)); b.setIconSize(QSize(17,17)); b.setFixedSize(30,30); b.setCheckable(checkable); b.setToolTip(label); b.setAccessibleName(label); b.clicked.connect(callback); row.addWidget(b); return b
        self.preview_play=media_icon('play','Phát / Tạm dừng',self.toggle_preview)
        self.preview_mute=media_icon('volume','Bật / tắt tiếng nghe thử',self.toggle_monitor_mute,True)
        self.preview_volume=QSlider(Qt.Horizontal); self.preview_volume.setRange(0,100); self.preview_volume.setValue(80); self.preview_volume.setMaximumWidth(76); self.preview_volume.setAccessibleName('Âm lượng nghe thử'); self.preview_volume.valueChanged.connect(self.apply_monitor_audio); row.addWidget(self.preview_volume)
        self.preview_time=QLabel('00:00 / 00:00'); row.addWidget(self.preview_time); row.addStretch(1)
        self.preview_full=media_icon('fullscreen','Toàn màn hình',self.fullscreen_preview)
        controls.addLayout(row); pv.addWidget(self.preview_controls); self.apply_theme()
        config=QGroupBox('Cấu hình xuất'); config_body=QVBoxLayout(config); config_body.setSpacing(6); basic=QFormLayout(); basic.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow); basic.setRowWrapPolicy(QFormLayout.WrapLongRows); basic.setVerticalSpacing(6); config_body.addLayout(basic)
        def combo(items):
            c=QComboBox(); c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); c.setMinimumContentsLength(10); c.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
            for label,data in items: c.addItem(label,data)
            return c
        self.profile=combo([('Cân bằng','balanced'),('Dung lượng thấp','small'),('Chất lượng cao','quality'),('Tùy chỉnh','custom')]); profile_row=QHBoxLayout(); profile_row.setSpacing(4); profile_row.addWidget(self.profile,1); basic.addRow('Preset',profile_row)
        self.loop=QCheckBox('Lặp hình đến hết lời đọc'); self.loop.setChecked(True); basic.addRow(self.loop)
        self.auto_fit_audio=QCheckBox('Tự căn thời gian hình theo âm thanh'); self.auto_fit_audio.setChecked(True); self.auto_fit_audio.setToolTip('Tự khớp ảnh tĩnh theo từng chương audio (hoặc chia đều) và tự co giãn slideshow JSON theo tổng thời lượng audio.'); basic.addRow(self.auto_fit_audio)
        self.smart_compression=QCheckBox('Nén thông minh (SSIM)'); self.smart_compression.setToolTip('Thử CRF cao hơn trên tối đa 6 giây mỗi clip. Có thể tăng thời gian chuẩn bị; không đổi codec hoặc độ phân giải.')
        self.adaptive_fps=QCheckBox('Tự tối ưu FPS'); self.adaptive_fps.setToolTip('Thử FPS thấp hơn, chỉ dùng khi mọi mẫu đạt SSIM và tiết kiệm dung lượng. Có thể tăng thời gian chuẩn bị.')
        self.target_mb=QSpinBox(); self.target_mb.setRange(0,1000000); self.target_mb.setSpecialValueText('Tắt'); self.target_mb.setSuffix(' MB'); self.target_mb.setToolTip('Mục tiêu mềm cho toàn bộ audio. Đối chứng bitrate thay cho nén CRF thông minh; ưu tiên chất lượng, không bảo đảm dung lượng.')
        self.advanced_toggle=QToolButton(); self.advanced_toggle.setText('Tùy chỉnh nâng cao'); self.advanced_toggle.setCheckable(True); self.advanced_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); self.advanced_toggle.setArrowType(Qt.RightArrow); config_body.addWidget(self.advanced_toggle)
        self.advanced=QWidget(); form=QFormLayout(self.advanced); form.setContentsMargins(0,0,0,0); form.setRowWrapPolicy(QFormLayout.WrapLongRows); form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow); config_body.addWidget(self.advanced); self.advanced.hide()
        self.advanced_toggle.toggled.connect(self.toggle_advanced)
        self.hw_accel=QCheckBox('Tăng tốc GPU (QSV / NVENC tự dự phòng)')
        self.hw_accel.setToolTip('Thử mã hóa phần cứng Intel QSV / NVIDIA NVENC / AMD AMF; tự động quay về CPU libx264/libx265 nếu máy không hỗ trợ.')
        self.hw_accel.toggled.connect(self.invalidate_overview)
        form.addRow(self.hw_accel); form.addRow(self.smart_compression); form.addRow(self.adaptive_fps); form.addRow('Dung lượng mục tiêu',self.target_mb)
        self.size=combo([('720p · 1280 × 720',(1280,720)),('480p · 854 × 480',(854,480)),('1080p · 1920 × 1080',(1920,1080)),('Dọc · 720 × 1280',(720,1280)),('Dọc · 1080 × 1920',(1080,1920)),('360p · 640 × 360',(640,360))]); basic.addRow('Khung hình',self.size)
        self.fps=combo([(str(n),n) for n in (24,15,30,10,25)]); form.addRow('FPS',self.fps)
        self.codec=combo([('H.264 · tương thích rộng','h264'),('H.265 · nén mạnh','hevc'),('Tự chọn codec','auto')]); basic.addRow('Codec',self.codec)
        self.crf=QSpinBox(); self.crf.setRange(18,32); self.crf.setValue(25); self.crf.setToolTip('CRF thấp hơn: chất lượng cao hơn, dung lượng lớn hơn.'); form.addRow('CRF',self.crf)
        self.preset=combo([('Cân bằng','medium'),('Nén kỹ · chậm','slow'),('Nhanh','fast')]); form.addRow('Tốc độ mã hóa',self.preset)
        from .output_frame import FRAME_FIT_CHOICES
        self.fit=combo(FRAME_FIT_CHOICES); basic.addRow('Cách đặt hình',self.fit)
        self.fit.setToolTip('Vị trí cắt: 0% là trái/trên, 100% là phải/dưới. Xem mẫu trước khi xuất.')
        self.waveform_style=combo(WAVEFORM_STYLE_OPTIONS); self.waveform_style.setToolTip('Phủ hiệu ứng sóng âm không nền trực tiếp lên video và xem trước ngay trong khung Preview.'); basic.addRow('Sóng âm',self.waveform_style)
        self.waveform_preset=combo([('Tùy chỉnh','custom'), *[(v['label'], k) for k, v in WAVEFORM_PRESETS.items()]])
        self.waveform_preset.setToolTip('Chọn nhanh bố cục sóng âm phổ biến (đáy mảnh, podcast giữa, dọc trái/phải, neon toàn khung…).')
        basic.addRow('Bố cục nhanh',self.waveform_preset)
        wf_row=QHBoxLayout(); wf_row.setSpacing(4)
        self.waveform_orientation=combo(WAVEFORM_ORIENTATION_OPTIONS); self.waveform_orientation.setMinimumContentsLength(5); self.waveform_orientation.setToolTip('Xoay sóng âm nằm ngang hoặc dọc cạnh khung.')
        self.waveform_position=combo(WAVEFORM_POSITION_OPTIONS); self.waveform_position.setMinimumContentsLength(5); self.waveform_position.setToolTip('Vị trí đặt sóng âm: Đáy, Giữa, Trên, Trái, Phải.')
        wf_row.addWidget(self.waveform_orientation,1); wf_row.addWidget(self.waveform_position,1)
        basic.addRow('Hướng / Vị trí',wf_row)
        self._wf_custom_hex = ''
        self._wf_pos_x = -1
        self._wf_pos_y = -1
        self._wf_dragging = False
        wf_color_row=QHBoxLayout(); wf_color_row.setSpacing(4)
        self.waveform_color=combo(WAVEFORM_COLOR_OPTIONS); self.waveform_color.setMinimumContentsLength(6); self.waveform_color.setToolTip('Màu chủ đạo của sóng âm.')
        self.wf_hex_btn = QPushButton('Màu hex…'); self.wf_hex_btn.setToolTip('Chọn mã màu tùy ý (hoặc bấm chuột phải để xóa về màu mặc định).'); self.wf_hex_btn.clicked.connect(self._pick_waveform_hex)
        wf_color_row.addWidget(self.waveform_color,1); wf_color_row.addWidget(self.wf_hex_btn,0)
        basic.addRow('Màu sóng',wf_color_row)
        wf_tune=QHBoxLayout(); wf_tune.setSpacing(4)
        self.waveform_size=QSpinBox(); self.waveform_size.setRange(40,200); self.waveform_size.setSingleStep(5); self.waveform_size.setValue(100); self.waveform_size.setPrefix('Cỡ '); self.waveform_size.setSuffix('%'); self.waveform_size.setToolTip('Độ lớn / độ dày sóng âm (40–200%).')
        self.waveform_length=QSpinBox(); self.waveform_length.setRange(25,100); self.waveform_length.setSingleStep(5); self.waveform_length.setValue(84); self.waveform_length.setPrefix('Dài '); self.waveform_length.setSuffix('%'); self.waveform_length.setToolTip('Chiều dài (ngang) hoặc chiều cao (dọc) so với khung hình (25–100%).')
        wf_tune.addWidget(self.waveform_size,1); wf_tune.addWidget(self.waveform_length,1)
        basic.addRow('Cỡ / Dài sóng',wf_tune)
        wf_alpha_row=QHBoxLayout(); wf_alpha_row.setSpacing(4)
        self.waveform_opacity=QSpinBox(); self.waveform_opacity.setRange(30,100); self.waveform_opacity.setSingleStep(5); self.waveform_opacity.setValue(95); self.waveform_opacity.setPrefix('Mờ '); self.waveform_opacity.setSuffix('%'); self.waveform_opacity.setToolTip('Độ đậm của sóng âm trên video (30–100%).')
        self.wf_drag_btn = QPushButton('Kéo vị trí'); self.wf_drag_btn.setCheckable(True); self.wf_drag_btn.setToolTip('Bật rồi kéo chuột trên khung Preview để đặt sóng âm tại bất kỳ tọa độ nào.')
        self.wf_drag_btn.toggled.connect(self._toggle_waveform_drag)
        wf_alpha_row.addWidget(self.waveform_opacity,1); wf_alpha_row.addWidget(self.wf_drag_btn,1)
        basic.addRow('Độ mờ / Kéo',wf_alpha_row)
        self._applying_wf_preset=False
        self.waveform_preset.currentIndexChanged.connect(self._apply_waveform_preset)
        self.waveform_orientation.currentIndexChanged.connect(self._on_waveform_orientation_changed)
        for _w in (self.waveform_style,self.waveform_orientation,self.waveform_position,self.waveform_color):
            _w.currentIndexChanged.connect(self._mark_waveform_preset_custom)
            _w.currentIndexChanged.connect(self._on_waveform_option_changed)
            _w.currentIndexChanged.connect(self.invalidate_overview)
        for _sp in (self.waveform_size,self.waveform_length,self.waveform_opacity):
            _sp.valueChanged.connect(self._mark_waveform_preset_custom)
            _sp.valueChanged.connect(self._on_waveform_option_changed)
            _sp.valueChanged.connect(self.invalidate_overview)
        self._custom_wf_presets = self._load_custom_wf_presets()
        self._reload_wf_preset_combo()
        wf_extra = QHBoxLayout(); wf_extra.setSpacing(4)
        self.wf_save_preset_btn = QPushButton('Lưu mẫu'); self.wf_save_preset_btn.setToolTip('Lưu bố cục sóng âm hiện tại thành preset cá nhân.')
        self.wf_save_preset_btn.clicked.connect(self._save_custom_wf_preset)
        self.wf_del_preset_btn = QPushButton('Xóa mẫu'); self.wf_del_preset_btn.setToolTip('Xóa preset sóng âm cá nhân đang chọn.')
        self.wf_del_preset_btn.clicked.connect(self._delete_custom_wf_preset)
        wf_extra.addWidget(self.wf_save_preset_btn, 1); wf_extra.addWidget(self.wf_del_preset_btn, 1)
        basic.addRow('Mẫu cá nhân', wf_extra)
        self.waveform_position.currentIndexChanged.connect(self._reset_wf_free_coords)
        layout_row=QHBoxLayout(); self.live_frame=QCheckBox('Xem khung xuất'); self.live_frame.setChecked(False); layout_row.addWidget(self.live_frame); layout_row.addStretch(1); button('Bố cục',self.show_frame_layout,layout_row); basic.addRow(layout_row)
        self.live_frame.toggled.connect(self.sync_preview_frame)
        self.size.currentIndexChanged.connect(self.sync_preview_frame); self.fit.currentIndexChanged.connect(self.sync_preview_frame)
        self.bitrate=combo([(f'{n} kbps',n) for n in (96,64,80,128,160,192)]); form.addRow('AAC',self.bitrate)
        self.mono=QCheckBox('Mono · tối ưu lời đọc'); self.mono.setChecked(True); form.addRow(self.mono)
        self.volume=QDoubleSpinBox(); self.volume.setRange(0,2); self.volume.setSingleStep(.1); self.volume.setValue(1); form.addRow('Âm lượng ×',self.volume)
        self.music=QLineEdit(); self.music.setPlaceholderText('Không dùng nhạc nền'); music_row=QHBoxLayout(); music_row.addWidget(self.music,1); button('…',self.pick_music,music_row); form.addRow('Nhạc nền',music_row)
        self.music_volume=QDoubleSpinBox(); self.music_volume.setRange(0,1); self.music_volume.setSingleStep(.05); self.music_volume.setValue(.15); form.addRow('Âm lượng nhạc ×',self.music_volume)
        self.music_duck=QCheckBox('Tự giảm nhạc khi có lời'); self.music_duck.setChecked(True); form.addRow(self.music_duck)
        self.duck_ratio=combo([(label,n) for label,n in [('Nhẹ',2),('Vừa',4),('Mạnh',8),('Rất mạnh',12),('Không giảm',1)]]); self.duck_ratio.setCurrentIndex(2); form.addRow('Cường độ giảm nhạc',self.duck_ratio)
        self.normalize_chapters=QCheckBox('Cân bằng LUFS lời đọc'); form.addRow(self.normalize_chapters)
        self.loudness_target=combo([(f'{n} LUFS',n) for n in range(-24,-15)]); self.loudness_target.setCurrentIndex(5); form.addRow('Mức lời đọc',self.loudness_target)
        self.normalize_chapters.toggled.connect(self.invalidate_overview); self.loudness_target.currentIndexChanged.connect(self.invalidate_overview); self.duck_ratio.currentIndexChanged.connect(self.invalidate_overview)
        self.loudness_target.setEnabled(False); self.normalize_chapters.toggled.connect(self.loudness_target.setEnabled)
        self.duck_ratio.setEnabled(self.music_duck.isChecked()); self.music_duck.toggled.connect(self.duck_ratio.setEnabled)
        self.music_fade=QDoubleSpinBox(); self.music_fade.setRange(0,10); self.music_fade.setValue(1); self.music_fade.setSuffix(' s'); form.addRow('Fade nhạc',self.music_fade)
        self.music.textChanged.connect(self.invalidate_overview)
        self.music_crossfade=QDoubleSpinBox(); self.music_crossfade.setRange(0,5); self.music_crossfade.setSingleStep(.25); self.music_crossfade.setSuffix(' s'); form.addRow('Crossfade vòng nhạc',self.music_crossfade)
        self.music_crossfade.valueChanged.connect(self.invalidate_overview)
        self.slideshow_transition=combo([('Tự động (xfade → fade đen)','auto'),('Dissolve (xfade)','xfade'),('Fade qua đen','fade_black')])
        self.slideshow_transition.setToolTip('Kiểu chuyển cảnh khi nguồn hình là manifest slideshow JSON.')
        form.addRow('Chuyển cảnh slideshow',self.slideshow_transition)
        self.slideshow_transition.currentIndexChanged.connect(self.invalidate_overview)
        self.ken_burns=combo([('Tắt','off'),('Nhẹ · 1.06×','subtle'),('Trung bình · 1.14×','medium')])
        self.ken_burns.setToolTip('Tạo chuyển động zoom chậm nhẹ cho ảnh tĩnh và slideshow.')
        form.addRow('Ken Burns (zoom chậm)',self.ken_burns)
        self.progress_bar=QCheckBox('Thanh tiến trình đáy video')
        self.progress_bar.setToolTip('Phủ thanh tiến trình mảnh ở cạnh dưới video (hợp cho truyện dài/podcast).')
        form.addRow(self.progress_bar)
        self.smart_fit_aspect=QCheckBox('Nền mờ thông minh khi lệch tỷ lệ')
        self.smart_fit_aspect.setToolTip('Tự chuyển sang nền mờ (blur) khi tỷ lệ ảnh lệch đáng kể so với khung xuất.')
        form.addRow(self.smart_fit_aspect)
        self.export_youtube_pack=QCheckBox('Xuất kèm gói YouTube (chapters + ảnh bìa)')
        self.export_youtube_pack.setToolTip('Tự tạo file _chapters.txt và _thumb.jpg cạnh MP4 đầu ra.')
        form.addRow(self.export_youtube_pack)
        hw_btn=QPushButton('Tự chọn cấu hình theo máy'); hw_btn.clicked.connect(self.apply_auto_hardware_profile); form.addRow(hw_btn)
        self.ken_burns.currentIndexChanged.connect(self.invalidate_overview)
        self.progress_bar.toggled.connect(self.invalidate_overview)
        self.progress_bar.toggled.connect(self._on_waveform_option_changed)
        self.smart_fit_aspect.toggled.connect(self.invalidate_overview)
        self.export_youtube_pack.toggled.connect(self.invalidate_overview)
        self.music_volume.valueChanged.connect(self.invalidate_overview); self.music_duck.toggled.connect(self.invalidate_overview); self.music_fade.valueChanged.connect(self.invalidate_overview)
        self._applying_profile=False
        self._on_waveform_option_changed()
        self.profile.currentIndexChanged.connect(self.apply_profile)
        for control in (self.size,self.fps,self.codec,self.preset,self.fit,self.bitrate): control.currentIndexChanged.connect(self.mark_custom)
        self.crf.valueChanged.connect(self.mark_custom)
        self.mono.toggled.connect(self.mark_custom)
        config_more=QToolButton(); config_more.setText('⋯'); config_more.setFixedSize(26,26); profile_row.addWidget(config_more); config_more.setToolTip('Quản lý cấu hình và cache'); config_more.setAccessibleName('Quản lý cấu hình và cache'); config_menu=QMenu(config_more); self.check_button=config_menu.addAction('Kiểm tra nguồn',self.inspect); config_menu.addSeparator(); config_menu.addAction('Lưu cấu hình',self.save_profile); config_menu.addAction('Nạp cấu hình',self.load_profile); config_menu.addAction('Hàng đợi xuất hàng loạt',self.open_batch_queue); config_menu.addAction('Tạo phụ đề SRT thông minh',self.export_smart_srt); config_menu.addAction('Quản lý cache',self.manage_cache); config_more.setMenu(config_menu); config_more.setPopupMode(QToolButton.InstantPopup)
        config_body.addStretch(1)
        settings_scroll=QScrollArea(); settings_scroll.setWidgetResizable(True); settings_scroll.setWidget(config); config.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Minimum); settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); settings_scroll.setMinimumWidth(295); split.addWidget(settings_scroll); split.setChildrenCollapsible(False); split.setStretchFactor(0,0); split.setStretchFactor(1,1); split.setStretchFactor(2,0); saved_sizes=decode_splitter_sizes('' if os.getenv('VNVOICE_SAFE_START') == '1' else self._layout_settings.value('composer/layout/simple_splitter_v3','')); split.setSizes(saved_sizes if saved_sizes and min(saved_sizes)>=250 else [295, 455, 315])
        export=QGroupBox('Xuất file'); body=QVBoxLayout(export); body.setSpacing(6); body.setContentsMargins(8,8,8,6)
        row=QHBoxLayout(); self.output=QLineEdit(); self.output.setPlaceholderText('Tự đặt tên theo audio nếu để trống'); row.addWidget(self.output,1); button('Nơi lưu',self.pick_output,row); body.addLayout(row)
        self.status=QLabel('Chọn nguồn và kiểm tra thời lượng trước khi xuất.'); self.status.setTextFormat(Qt.PlainText); self.status.setWordWrap(True); self.status.setMaximumHeight(max(48,self.status.fontMetrics().height()*3+8))
        row=QHBoxLayout(); row.setSpacing(4)
        self.sample_button=button('Xem thử 20 giây',self.play_or_create_sample,row)
        row.addStretch(1)
        self.result_button=button('Mở MP4',self.open_result,row); self.result_button.setEnabled(False); self.result_button.hide()
        self.export_button=button('Xuất MP4',lambda:self.export(False),row); self.export_button.setProperty('composerPrimary',True)
        body.addLayout(row); root.addWidget(export)
        root.addWidget(self.status)
        self.advanced_toggle.setChecked(False if os.getenv('VNVOICE_SAFE_START') == '1' else self._layout_settings.value('composer/layout/advanced_v2',False,type=bool))
        self.live_frame.setChecked(False if os.getenv('VNVOICE_SAFE_START') == '1' else self._layout_settings.value('composer/layout/source_output_preview',False,type=bool))
        self.advanced_toggle.toggled.connect(lambda opened:self._layout_settings.setValue('composer/layout/advanced_v2',opened))
        self.live_frame.toggled.connect(lambda opened:self._layout_settings.setValue('composer/layout/source_output_preview',opened))
        split.splitterMoved.connect(self.persist_workspace_splitter)
        for widget in (self.clips,self.audio):
            model=widget.model()
            for signal in (model.rowsInserted,model.rowsRemoved,model.rowsMoved,model.modelReset): signal.connect(self.invalidate_overview)
        for widget in (self.size,self.fps,self.codec,self.preset,self.fit,self.bitrate): widget.currentIndexChanged.connect(self.invalidate_overview)
        for widget in (self.crf,self.volume,self.target_mb): widget.valueChanged.connect(self.invalidate_overview)
        for widget in (self.mono,self.loop,self.auto_fit_audio,self.smart_compression,self.adaptive_fps): widget.toggled.connect(self.invalidate_overview)
        self.target_mb.valueChanged.connect(self.sync_target_controls)
        self.sync_target_controls()
        self.update_preview_actions()
        self.refresh_overview()

    def apply_theme(self):
        prefs=getattr(self.owner,'preferences',{})
        self.setStyleSheet(composer_style(prefs.get('theme','dark'),prefs.get('custom_theme')))
        if hasattr(self,'preview_controls'): self.preview_controls.setStyleSheet(preview_transport_style(prefs.get('theme','dark'),prefs.get('custom_theme')))

    def bind_source_actions(self,widget,row,icon_tool,remove,up,down):
        from shiboken6 import isValid
        delete=icon_tool('Xóa mục đã chọn',remove,row,QStyle.SP_TrashIcon)
        previous=icon_tool('Đưa mục lên',up,row,QStyle.SP_ArrowUp)
        following=icon_tool('Đưa mục xuống',down,row,QStyle.SP_ArrowDown)
        def refresh(*_):
            if all(isValid(control) for control in (widget,delete,previous,following)):
                self.sync_source_actions(widget,delete,previous,following)
        widget.itemSelectionChanged.connect(refresh); widget.currentRowChanged.connect(refresh)
        model=widget.model()
        for signal in (model.rowsInserted,model.rowsRemoved,model.rowsMoved,model.modelReset): signal.connect(refresh)
        refresh()

    @staticmethod
    def sync_source_actions(widget,delete,previous,following):
        selected=widget.selectedItems(); index=widget.currentRow()
        movable=len(selected)==1 and index>=0 and widget.currentItem() == selected[0]
        delete.setEnabled(bool(selected))
        previous.setEnabled(movable and index>0)
        following.setEnabled(movable and index+1<widget.count())

    def persist_workspace_splitter(self,*_):
        encoded=encode_splitter_sizes(self.workspace_split.sizes())
        if encoded is not None: self._layout_settings.setValue('composer/layout/simple_splitter_v3',encoded)

    def sync_target_controls(self,*_):
        self.smart_compression.setEnabled(self.target_mb.value()==0)

    def update_preview_actions(self,*_):
        mode=self.preview_mode.currentIndex()
        sample=self.sample_is_current()
        if hasattr(self,'sample_button'):
            self.sample_button.setText('Xem mẫu' if sample else 'Xem thử 20 giây')
            self.sample_button.setEnabled(sample or bool(self.clips.count() and self.audio.count()))
        if hasattr(self,'preview_hint') and not self._preview_path and not getattr(self,'_slide_active',False):
            nv,na=self.clips.count(),self.audio.count()
            if mode==2 and sample: hint='Chọn Xem mẫu để phát mẫu xuất.'
            elif na and (mode==1 or not nv): hint='Nhấp đúp vào audio để nghe thử.'
            elif nv: hint='Nhấp đúp vào video để xem trước.'
            else: hint='Thêm video hoặc audio để xem trước.'
            self.preview_hint.setText(hint)
        self.sync_transport()
        self.apply_monitor_audio()

    def sync_transport(self,*_):
        player=self._preview_player
        slide_on=bool(getattr(self,'_slide_active',False))
        active=slide_on or bool(player is not None and self._preview_path and not player.source().isEmpty())
        playing=(bool(self._slide_playing) if slide_on else bool(active and player.playbackState()==player.PlaybackState.PlayingState))
        self.preview_play.setIcon(studio_preview_icon('pause' if playing else 'play'))
        self.preview_play.setToolTip('Tạm dừng' if playing else 'Phát')
        mode=self.preview_mode.currentIndex()
        ready=(self.clips.count()>0 if mode==0 else self.audio.count()>0 if mode==1 else bool(self.last_preview and self.sample_is_current()))
        self.preview_play.setEnabled(active or ready or bool(self.clips.count() or self.audio.count()))
        self.preview_seek.setEnabled(active)
        wf_on = hasattr(self, 'waveform_style') and self.waveform_style.currentData() != 'off'
        can_full = active and (slide_on or bool(self._preview_path) or wf_on)
        self.preview_full.setEnabled(can_full)
        self.preview_full.setVisible(True)
        self.preview_mute.setEnabled(active and mode!=0)
        self.preview_volume.setEnabled(active and mode!=0)
        self.preview_mute.setVisible(mode!=0)
        self.preview_volume.setVisible(mode!=0)
        ov = getattr(self, '_waveform_overlay', None)
        if ov is not None:
            cur_ms = self._slide_pos_ms if slide_on else (int(player.position()) if active and player is not None else 0)
            ov.set_playback(cur_ms, playing)

    def fullscreen_preview(self):
        # Reuse the same video sink/slide label/waveform overlay in fullscreen without extra decoders.
        if getattr(self, '_fullscreen_dialog', None) is not None:
            self._fullscreen_dialog.accept()
            return
        slide_on = bool(getattr(self, '_slide_active', False))
        wf_on = hasattr(self, 'waveform_style') and self.waveform_style.currentData() != 'off'
        has_video = bool(self._preview_path and hasattr(self, '_preview_screen') and self.preview_mode.currentIndex() != 1)
        has_audio_wf = bool(self._preview_path and self.preview_mode.currentIndex() == 1 and wf_on)
        if not self.preview_available() or not (slide_on or has_video or has_audio_wf):
            return
        from PySide6.QtWidgets import QDialog
        from PySide6.QtGui import QShortcut, QKeySequence
        dialog = QDialog(self)
        dialog.setWindowTitle('Preview toàn màn hình')
        dialog.setStyleSheet('QDialog { background: #000000; }')
        self._fullscreen_dialog = dialog
        self._fs_stage = QWidget(dialog)
        self._fs_stage.setStyleSheet('background: #000000;')
        stage_layout = QVBoxLayout(self._fs_stage)
        stage_layout.setContentsMargins(0, 0, 0, 0)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        target_widget = None
        if slide_on:
            target_widget = self._slide_preview_label
        elif has_video:
            target_widget = self._preview_screen

        ov = getattr(self, '_waveform_overlay', None)
        controls = self.preview_controls
        parent_layout = controls.parentWidget().layout()
        parent_layout.removeWidget(controls)
        prefs = getattr(self.owner, 'preferences', {})
        controls.setStyleSheet(preview_transport_style(prefs.get('theme', 'dark'), prefs.get('custom_theme'), fullscreen=True))
        self.preview_full.setIcon(studio_preview_icon('exit_fullscreen'))

        esc = QShortcut(QKeySequence(Qt.Key_Escape), dialog)
        esc.activated.connect(dialog.accept)
        f11 = QShortcut(QKeySequence(Qt.Key_F11), dialog)
        f11.activated.connect(dialog.accept)

        try:
            if target_widget is not None:
                self.preview_layout.removeWidget(target_widget)
                stage_layout.addWidget(target_widget, 1)
                target_widget.show()
            if ov is not None:
                ov.setParent(self._fs_stage)
                self._fs_stage.installEventFilter(self)
                if wf_on:
                    ov.show()
                    ov.raise_()
            layout.addWidget(self._fs_stage, 1)
            layout.addWidget(controls)
            dialog.showFullScreen()
            if slide_on:
                QTimer.singleShot(0, lambda: self._slide_render_frame(force=True))
            if ov is not None and wf_on:
                QTimer.singleShot(0, lambda: (ov.setGeometry(self._fs_stage.rect()), ov.raise_()))
            dialog.exec()
        finally:
            if ov is not None:
                self._fs_stage.removeEventFilter(self)
                ov.setParent(self.preview_host)
                ov.setGeometry(self.preview_host.rect())
                if wf_on:
                    ov.show()
                    ov.raise_()
                else:
                    ov.hide()
            if target_widget is not None:
                stage_layout.removeWidget(target_widget)
                self.preview_layout.addWidget(target_widget, 1)
                if slide_on:
                    target_widget.setVisible(bool(self._slide_active))
                    self._slide_render_frame(force=True)
                else:
                    target_widget.setVisible(bool(self._preview_path))
            layout.removeWidget(controls)
            parent_layout.addWidget(controls)
            self.preview_full.setIcon(studio_preview_icon('fullscreen'))
            self.apply_theme()
            self._fs_stage = None
            self._fullscreen_dialog = None
            dialog.deleteLater()

    def toggle_monitor_mute(self,*_):
        self.apply_monitor_audio()

    def apply_monitor_audio(self,*_):
        # Source video remains silent, except when previewing slides synced with narration audio.
        slide_audio=bool(getattr(self,'_slide_active',False) and getattr(self,'_slide_has_audio',False))
        source_video=(self.preview_mode.currentIndex()==0) and not slide_audio
        muted=source_video or self.preview_mute.isChecked()
        self.preview_mute.setIcon(studio_preview_icon('muted' if muted else 'volume'))
        self.preview_mute.setToolTip('Âm gốc không dùng khi ghép' if source_video else 'Bật / tắt tiếng nghe thử')
        vol=self.preview_volume.value()/100.0
        if self._preview_audio is not None:
            self._preview_audio.setVolume(vol)
            self._preview_audio.setMuted(muted)
        if getattr(self,'_slide_audio_out',None) is not None:
            self._slide_audio_out.setVolume(vol)
            self._slide_audio_out.setMuted(self.preview_mute.isChecked())

    def invalidate_overview(self,*_):
        self._revision+=1
        # A generated sample belongs to exactly one composition revision.
        if getattr(self,'_preview_path','') and self.preview_mode.currentIndex()==2:
            self.reset_preview_source()
        if not self._refresh_pending:
            self._refresh_pending=True
            QTimer.singleShot(0,self.refresh_overview)
    def refresh_overview(self):
        self._refresh_pending=False
        nv,na=self.clips.count(),self.audio.count()
        self.video_count.setText(f'Hình · {nv} nguồn'); self.audio_count.setText(f'Audio · {na} chương')
        for widget in (self.clips,self.audio):
            for i in range(widget.count()):
                item=widget.item(i); path=item.data(Qt.UserRole)
                if path: item.setText(Path(path).name); item.setToolTip(path)
        ready=bool(nv and na)
        for button in (self.check_button,self.export_button): button.setEnabled(ready)
        self._overview_base=f'{nv} clip · {na} chương · {self.size.currentText()}'
        self.status.setToolTip(self._overview_base); self.status.setText(self._overview_base if ready else 'Thêm video và audio để bắt đầu.')
        if getattr(self,'_slide_active',False) and nv==0:
            self.stop_preview()
        elif self._preview_path and self.preview_mode.currentIndex() in (0,1):
            widget=self.clips if self.preview_mode.currentIndex()==0 else self.audio
            if not any(widget.item(i).data(Qt.UserRole)==self._preview_path for i in range(widget.count())): self.stop_preview()
        self.update_preview_actions()
    def play_selected_source(self):
        mode=self.preview_mode.currentIndex()
        if mode==0 and self.clips.count(): self.open_clip()
        elif mode==1 and self.audio.count(): self.listen_audio()
        elif mode==2 and self.sample_is_current(): self.play_sample()
        elif self.clips.count(): self.open_clip()
        elif self.audio.count(): self.listen_audio()
    def show_preview_time(self,*_):
        player = self._preview_player
        if player is None or not self._preview_path:
            return
        label = duration_text(player.position()/1000)+' / '+duration_text(player.duration()/1000)
        if self.preview_time.text() != label:
            self.preview_time.setText(label)
    def toggle_advanced(self,show):
        self.advanced.setVisible(show); self.advanced_toggle.setArrowType(Qt.DownArrow if show else Qt.RightArrow)
    def preview_available(self):
        return not (getattr(self.owner,'_queue_active',False) or getattr(self.owner,'queue',[]))
    def sample_is_current(self):
        if not (self.last_preview and self._sample_revision==self._revision and self._sample_identity): return False
        try:
            _verify_snapshot(self._sample_identity)
        except RuntimeError:
            return False
        return True

    def play_or_create_sample(self):
        if self.sample_is_current(): self.play_sample()
        else: self.export(True)

    def start_preview(self,path,muted=False):
        if not self.preview_available():
            self.status.setText('Preview tạm khóa khi có tác vụ đang chạy hoặc chờ.'); return
        if not Path(path).is_file():
            self.reset_preview_source()
            self.status.setText('Không tìm thấy tệp Preview.'); return
        self.stop_preview()
        self._preview_path=path
        try:
            if self._preview_player is None:
                from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
                from .live_frame_widget import LiveFrameView
                player=QMediaPlayer(self); audio=QAudioOutput(self); screen=LiveFrameView(self.preview_host); screen.on_play_pause=self.toggle_preview; screen.on_fullscreen_toggle=self.fullscreen_preview
                player.setAudioOutput(audio); player.setVideoOutput(screen.video_item)
                player.sourceChanged.connect(lambda *_: screen._blur_backdrop.clear())
                self.preview_layout.addWidget(screen); self.preview_hint.hide()
                player.durationChanged.connect(self._preview_duration_changed)
                player.positionChanged.connect(self._preview_position_changed)
                player.positionChanged.connect(self.show_preview_time); player.durationChanged.connect(self.show_preview_time)
                player.playbackStateChanged.connect(self.sync_transport)
                player.errorOccurred.connect(lambda *_:self.status.setText('Không phát được nguồn bằng Qt. Kiểm tra định dạng và đường dẫn.'))
                self._preview_player=player; self._preview_audio=audio; self._preview_screen=screen
            is_audio=self.preview_mode.currentIndex()==1
            self.preview_hint.setText('Đang nghe · '+Path(path).name if is_audio else '')
            if hasattr(self,'_slide_preview_label'): self._slide_preview_label.hide()
            self.preview_hint.setVisible(is_audio); self._preview_screen.setVisible(not is_audio)
            self.sync_preview_frame(); self._preview_player.setSource(QUrl.fromLocalFile(path)); self.apply_monitor_audio(); self._preview_player.play(); self.update_preview_actions(); self._request_waveform_envelope([path] if is_audio else None); self._sync_waveform_overlay()
        except (ImportError,RuntimeError) as exc:
            self.stop_preview(); self.status.setText(f'Preview không khả dụng: {exc}')
    def _preview_duration_changed(self, duration):
        if not self._preview_path:
            return
        maximum = max(0, min(int(duration), 2147483647))
        if self.preview_seek.maximum() != maximum:
            self.preview_seek.setRange(0, maximum)

    def _preview_position_changed(self, position):
        if not self._preview_path or self.preview_seek.isSliderDown():
            return
        value = max(0, min(int(position), self.preview_seek.maximum()))
        if self.preview_seek.value() != value:
            blocked = self.preview_seek.blockSignals(True)
            try:
                self.preview_seek.setValue(value)
            finally:
                self.preview_seek.blockSignals(blocked)
        if hasattr(self,'_waveform_overlay'):
            from PySide6.QtMultimedia import QMediaPlayer
            pl = getattr(self,'_preview_player',None)
            self._waveform_overlay.set_playback(position, bool(pl and pl.playbackState()==QMediaPlayer.PlayingState))

    def sync_preview_frame(self,*_):
        if not hasattr(self,'_preview_screen'): return
        target=tuple(self.size.currentData()) if self.live_frame.isChecked() and self.preview_mode.currentIndex()==0 else None
        fit=self.fit.currentData()
        self._preview_screen.set_output_frame(target,fit)
    def show_frame_layout(self):
        if not self.preview_available() or self.preview_mode.currentIndex()!=0:
            self.status.setText('Chọn Preview video nguồn khi không có tác vụ đang chạy.'); return
        from .frame_preview_dialog import show_frame_preview
        show_frame_preview(self,self._preview_player,tuple(self.size.currentData()),self.fit,size_combo=self.size,on_applied=self._apply_frame_layout)
    def _apply_frame_layout(self):
        self.live_frame.setChecked(True)
        self.sync_preview_frame()
    def seek_preview(self,pos):
        if getattr(self,'_slide_active',False):
            self._slide_pos_ms=max(0,min(int(pos),max(0,self._slide_total_ms)))
            if getattr(self,'_slide_has_audio',False):
                self._slide_sync_audio_to_pos(self._slide_pos_ms, resume=self._slide_playing)
            self._slide_render_frame()
            return
        player=self._preview_player
        if player is not None and self.preview_available() and not player.source().isEmpty() and player.isSeekable():
            player.setPosition(max(0,min(int(pos),max(0,player.duration()))))
    def toggle_preview(self):
        if not self.preview_available(): return
        if getattr(self,'_slide_active',False):
            if self._slide_total_ms<=0: return
            if self._slide_playing:
                self._slide_playing=False; self._slide_timer.stop()
                if getattr(self,'_slide_audio_player',None) is not None:
                    self._slide_audio_player.pause()
            else:
                if self._slide_pos_ms>=self._slide_total_ms:
                    self._slide_pos_ms=0
                    if getattr(self,'_slide_has_audio',False):
                        self._slide_sync_audio_to_pos(0, resume=False)
                self._slide_playing=True; self._slide_timer.start()
                if getattr(self,'_slide_has_audio',False) and getattr(self,'_slide_audio_player',None) is not None:
                    self.apply_monitor_audio()
                    self._slide_audio_player.play()
            self.sync_transport(); return
        if self._preview_player is None or self._preview_player.source().isEmpty():
            self.play_selected_source(); return
        if self.preview_mode.currentIndex()==2 and not self.sample_is_current():
            self.stop_preview(); self.status.setText('Mẫu hoặc nguồn đã thay đổi; hãy tạo mẫu mới.'); return
        from PySide6.QtMultimedia import QMediaPlayer
        if self._preview_player.playbackState()==QMediaPlayer.PlayingState:
            self._preview_player.pause()
        else:
            if self._preview_player.mediaStatus()==QMediaPlayer.EndOfMedia:
                self._preview_player.setPosition(0)
            self._preview_player.play()
    def reset_preview_source(self,*_):
        self.stop_preview(); self._preview_path=''
    def stop_preview(self):
        if hasattr(self,'_slide_timer'): self._slide_timer.stop()
        if getattr(self,'_slide_audio_player',None) is not None:
            self._slide_audio_player.stop(); self._slide_audio_player.setSource(QUrl())
        self._slide_active=False; self._slide_playing=False; self._slide_has_audio=False; self._slide_last_idx=-1
        if hasattr(self,'_slide_preview_label'):
            self._slide_preview_label.clear(); self._slide_preview_label.hide()
        self._preview_path=''
        dialog=getattr(self,'_fullscreen_dialog',None)
        if dialog is not None: dialog.accept()
        if self._preview_player is not None:
            self._preview_player.stop(); self._preview_player.setSource(QUrl())
        if hasattr(self,'preview_seek'): self.preview_seek.setRange(0,0)
        if hasattr(self,'preview_time'): self.preview_time.setText('00:00 / 00:00')
        if hasattr(self,'_preview_screen'): self._preview_screen.cancel_click(); self._preview_screen.hide()
        if hasattr(self,'preview_hint'): self.preview_hint.show()
        if hasattr(self,'_waveform_overlay'):
            self._waveform_overlay.set_playback(0, False)
            self._sync_waveform_overlay()
        if hasattr(self,'update_preview_actions'): self.update_preview_actions()
    def hideEvent(self,event):
        if hasattr(self,'_wf_timer'): self._wf_timer.stop()
        self.stop_preview(); super().hideEvent(event)
    def play_sample(self):
        if self.sample_is_current(): self.preview_mode.setCurrentIndex(2); self.start_preview(self.last_preview)
        else: self.status.setText('Chưa có mẫu MP4. Nhấn Thử 20 giây để kiểm tra chất lượng nén.')
    def listen_audio(self):
        item=self.audio.currentItem()
        if item is None and self.audio.count(): self.audio.setCurrentRow(0); item=self.audio.currentItem()
        if item: self.preview_mode.setCurrentIndex(1); self.start_preview(item.data(Qt.UserRole))
    def add_clips(self):
        paths,_=QFileDialog.getOpenFileNames(
            self,'Chọn video, ảnh tĩnh hoặc slideshow JSON','',
            'Nguồn hình (*.mp4 *.mkv *.mov *.avi *.webm *.m4v *.ts *.png *.jpg *.jpeg *.webp *.bmp *.json);;Video (*.mp4 *.mkv *.mov *.avi *.webm *.m4v *.ts);;Ảnh tĩnh (*.png *.jpg *.jpeg *.webp *.bmp);;Slideshow JSON (*.json);;Tất cả (*)'
        )
        self.clips.add_paths(paths)
    def create_slideshow_manifest(self):
        images,_=QFileDialog.getOpenFileNames(self,'Chọn 2–40 ảnh cho slideshow','','Ảnh (*.png *.jpg *.jpeg *.webp *.bmp)')
        if not images: return
        audio_paths=[self.audio.item(i).data(Qt.UserRole) for i in range(self.audio.count())]
        total_duration=None
        if audio_paths:
            try:
                from .long_video_composer import _probe, _duration
                total_duration=sum(_duration(_probe(p),'audio') for p in audio_paths)
            except (ValueError,OSError,RuntimeError):
                total_duration=None
        if not total_duration:
            total_duration=max(float(len(images))*4.0, 2.0)
        target,_=QFileDialog.getSaveFileName(self,'Lưu manifest slideshow JSON',str(Path(images[0]).with_name('slideshow_manifest.json')),'JSON (*.json)')
        if not target: return
        target_path=Path(target).with_suffix('.json')
        try:
            payload=build_slideshow_manifest_payload(
                images, total_duration, relative_to=target_path.parent,
                transition_seconds=0.35, transition_style=self.slideshow_transition.currentData(),
            )
            target_path.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
        except (ValueError,OSError) as exc:
            QMessageBox.warning(self,'Tạo slideshow JSON',str(exc)); return
        self.clips.add_paths([str(target_path)])
        self.status.setText(f'Đã tạo manifest slideshow ({len(images)} ảnh · {total_duration:.1f}s) và thêm vào danh sách nguồn.')
    def preview_slideshow_timeline(self):
        item=self.clips.currentItem()
        if item is None:
            for i in range(self.clips.count()):
                cand=self.clips.item(i)
                if is_slideshow_manifest(cand.data(Qt.UserRole)):
                    item=cand; break
        if item is None or not is_slideshow_manifest(item.data(Qt.UserRole)):
            QMessageBox.information(self,'Timeline slideshow','Hãy chọn một file manifest slideshow (.json) trong danh sách nguồn.'); return
        manifest=Path(item.data(Qt.UserRole)).resolve()
        audio_duration=None
        audio_paths=[self.audio.item(i).data(Qt.UserRole) for i in range(self.audio.count())]
        if audio_paths:
            try:
                from .long_video_composer import _probe, _duration
                audio_duration=sum(_duration(_probe(p),'audio') for p in audio_paths)
            except (ValueError,OSError,RuntimeError):
                audio_duration=None
        try:
            w,h=self.size.currentData()
            summary=describe_slideshow_timeline(manifest, audio_duration, target_width=w, target_height=h, probe_dimensions=True)
            visual_report=analyze_slideshow_visuals(manifest, target_width=w, target_height=h)
            _entries, transition, style=load_slideshow_manifest(manifest, require_match=False)
            source=json.loads(manifest.read_text(encoding='utf-8-sig'))
            raw_items=source.get('images') if isinstance(source,dict) else source
            path_refs={}
            for raw in raw_items:
                raw_path=Path(raw['image'])
                resolved=str((raw_path if raw_path.is_absolute() else manifest.parent/raw_path).resolve())
                path_refs[resolved]=raw['image']
        except (ValueError,OSError,json.JSONDecodeError) as exc:
            QMessageBox.warning(self,'Timeline slideshow',str(exc)); return

        dialog=QDialog(self); dialog.setWindowTitle('Biên tập timeline slideshow'); dialog.resize(820,520)
        layout=QVBoxLayout(dialog)
        summary_label=QLabel(); summary_label.setWordWrap(True); layout.addWidget(summary_label)
        table=QTableWidget(len(summary['items']),4,dialog)
        table.setHorizontalHeaderLabels(['Ảnh / cảnh','Bắt đầu (s)','Kết thúc (s)','Thời lượng (s)'])
        table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        for col in (1,2,3): table.horizontalHeader().setSectionResizeMode(col,QHeaderView.ResizeToContents)
        table.setSelectionBehavior(QAbstractItemView.SelectRows); table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for row,entry in enumerate(summary['items']):
            name=entry['name'] + ('  ⚠ tỷ lệ hình' if entry.get('aspect_mismatch') else '')
            name_item=QTableWidgetItem(name); name_item.setData(Qt.UserRole,path_refs.get(entry['path'],entry['path'])); table.setItem(row,0,name_item)
            for col,key in ((1,'start'),(2,'end')):
                cell=QTableWidgetItem(f"{entry[key]:.3f}"); cell.setData(Qt.UserRole,entry[key]); table.setItem(row,col,cell)
            spin=QDoubleSpinBox(); spin.setRange(1.0,3600.0); spin.setDecimals(3); spin.setSingleStep(0.5); spin.setValue(entry['duration']); spin.setToolTip('Thay đổi thời lượng cảnh; các cảnh sau tự dịch timecode.')
            table.setCellWidget(row,3,spin)
        layout.addWidget(table,1)
        controls=QHBoxLayout(); up=QPushButton('Lên'); down=QPushButton('Xuống'); controls.addWidget(up); controls.addWidget(down); controls.addStretch(1); layout.addLayout(controls)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); layout.addWidget(buttons)
        durations=[float(x['duration']) for x in summary['items']]
        def refresh():
            cursor=0.0
            for r,duration in enumerate(durations):
                table.item(r,1).setText(f'{cursor:.3f}'); table.item(r,1).setData(Qt.UserRole,cursor)
                cursor+=duration
                table.item(r,2).setText(f'{cursor:.3f}'); table.item(r,2).setData(Qt.UserRole,cursor)
            verdict='Chưa có audio để đối chiếu' if audio_duration is None else (f'Khớp audio ({audio_duration:.2f}s)' if abs(cursor-audio_duration)<=0.75 else f'Lệch audio {cursor-audio_duration:+.2f}s')
            duplicate_count=len(visual_report['duplicate_groups'])
            summary_label.setText(f'{len(durations)} cảnh · Tổng {cursor:.3f}s · {verdict} · Lệch tỷ lệ: {summary["aspect_warnings"]} · Nhóm ảnh trùng: {duplicate_count}')
        def sync_durations():
            for r in range(table.rowCount()):
                durations[r]=table.cellWidget(r,3).value()
            refresh()
        def move(delta):
            row=table.currentRow(); target=row+delta
            if row<0 or not 0<=target<len(durations): return
            durations[row],durations[target]=durations[target],durations[row]
            for col in range(4):
                a=table.takeItem(row,col) if col!=3 else None
                b=table.takeItem(target,col) if col!=3 else None
                if col!=3:
                    table.setItem(row,col,b); table.setItem(target,col,a)
            wa=table.cellWidget(row,3); wb=table.cellWidget(target,3)
            va,vb=wa.value(),wb.value(); wa.blockSignals(True); wb.blockSignals(True); wa.setValue(vb); wb.setValue(va); wa.blockSignals(False); wb.blockSignals(False)
            table.selectRow(target); refresh()
        for r in range(table.rowCount()): table.cellWidget(r,3).valueChanged.connect(sync_durations)
        up.clicked.connect(lambda: move(-1)); down.clicked.connect(lambda: move(1))
        buttons.rejected.connect(dialog.reject)
        def save_manifest():
            sync_durations()
            if len(durations)<2 or any(d<1 for d in durations):
                QMessageBox.warning(dialog,'Timeline không hợp lệ','Cần ít nhất 2 cảnh, mỗi cảnh tối thiểu 1 giây.'); return
            total=sum(durations)
            if audio_duration is not None and abs(total-audio_duration)>0.75:
                answer=QMessageBox.question(dialog,'Chưa khớp audio',f'Timeline lệch audio {total-audio_duration:+.3f}s. Vẫn lưu để tiếp tục chỉnh sửa?')
                if answer!=QMessageBox.Yes: return
            ordered_paths=[]
            for r in range(table.rowCount()):
                # The displayed row name is matched against the original path; preserve the exact path string.
                ordered_paths.append(table.item(r,0).data(Qt.UserRole))
            cursor=0.0; updated=[]
            for path_value,duration in zip(ordered_paths,durations):
                end=cursor+duration
                updated.append({'image':path_value,'start':round(cursor,3),'end':round(end,3)})
                cursor=end
            payload=dict(source) if isinstance(source,dict) else {}
            payload['images']=updated
            payload.setdefault('transition_seconds',transition); payload.setdefault('transition_style',style)
            tmp=manifest.with_name(manifest.name+'.tmp')
            try:
                tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
                load_slideshow_manifest(tmp,require_match=False)
                os.replace(tmp,manifest)
            except (OSError,ValueError) as exc:
                try: tmp.unlink(missing_ok=True)
                except OSError: pass
                QMessageBox.warning(dialog,'Không thể lưu timeline',str(exc)); return
            self.status.setText(f'Đã lưu timeline {len(updated)} cảnh · {cursor:.2f}s.'); dialog.accept()
        buttons.accepted.connect(save_manifest)
        refresh()
        dialog.exec()
    def auto_sync_chapters(self):
        audio_paths=[self.audio.item(i).data(Qt.UserRole) for i in range(self.audio.count())]
        if not audio_paths:
            QMessageBox.information(self,'Auto-Chapter Sync','Hãy thêm các file audio chương trước.'); return
        images,_=QFileDialog.getOpenFileNames(self,'Chọn ảnh để tự gắn theo chương audio','','Ảnh (*.png *.jpg *.jpeg *.webp *.bmp)')
        if not images: return
        try:
            from .long_video_composer import _probe, _duration
            durations=[_duration(_probe(p),'audio') for p in audio_paths]
            titles=[Path(p).stem.replace('_',' ') for p in audio_paths]
        except (ValueError,OSError,RuntimeError) as exc:
            QMessageBox.warning(self,'Auto-Chapter Sync',f'Không đọc được thời lượng audio: {exc}'); return
        target,_=QFileDialog.getSaveFileName(self,'Lưu manifest Auto-Chapter JSON',str(Path(images[0]).with_name('chapters_slideshow.json')),'JSON (*.json)')
        if not target: return
        target_path=Path(target).with_suffix('.json')
        try:
            payload=build_auto_chapter_manifest(
                images, durations, chapter_titles=titles, relative_to=target_path.parent,
                transition_seconds=0.35, transition_style=self.slideshow_transition.currentData(),
                ken_burns=self.ken_burns.currentData(),
            )
            target_path.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
        except (ValueError,OSError) as exc:
            QMessageBox.warning(self,'Auto-Chapter Sync',str(exc)); return
        self.clips.add_paths([str(target_path)])
        self.status.setText(f'Auto-Chapter Sync: đã gắn {len(payload["images"])} cảnh khớp {len(audio_paths)} chương audio.')
    def run_preflight(self):
        visuals=[self.clips.item(i).data(Qt.UserRole) for i in range(self.clips.count())]
        audios=[self.audio.item(i).data(Qt.UserRole) for i in range(self.audio.count())]
        total_audio=None
        if audios:
            try:
                from .long_video_composer import _probe, _duration
                total_audio=sum(_duration(_probe(p),'audio') for p in audios)
            except (ValueError,OSError,RuntimeError):
                total_audio=None
        w,h=self.size.currentData()
        out_dir=str(Path(self.output.text().strip()).parent) if self.output.text().strip() else None
        report=run_preflight_audit(
            visuals, audios, target_width=w, target_height=h,
            audio_kbps=self.bitrate.currentData(), fit=self.fit.currentData(),
            total_audio_seconds=total_audio, output_dir=out_dir, auto_fit_audio=self.auto_fit_audio.isChecked(),
        )
        QMessageBox.information(self,'Kiểm tra nhanh trước khi xuất (Preflight)',report.summary_text())
    def apply_auto_hardware_profile(self):
        info=detect_hardware_profile()
        rec=info['recommended']
        self._applying_profile=True
        for combo,val in (
            (self.size,(rec['width'],rec['height'])),(self.fps,rec['fps']),
            (self.codec,rec['codec']),(self.preset,rec['preset']),
            (self.bitrate,rec['audio_kbps']),
            (self.slideshow_transition,rec['slideshow_transition']),
            (self.ken_burns,rec['ken_burns']),
        ):
            for i in range(combo.count()):
                cand=combo.itemData(i)
                if cand==val or (isinstance(val,tuple) and tuple(cand)==val):
                    combo.setCurrentIndex(i); break
        self.crf.setValue(rec['crf']); self.mono.setChecked(rec['mono'])
        self._applying_profile=False
        self.status.setText(f"Đã chọn preset: {info['label']} ({info['cpu_count']} luồng CPU · {info['total_ram_gb']:.1f} GB RAM).")
        QMessageBox.information(
            self,'Cấu hình tự động theo máy',
            f"Hồ sơ đề xuất: {info['label']}\n"
            f"CPU: {info['cpu_count']} luồng · RAM: {info['total_ram_gb']:.1f} GB (trống {info['available_ram_gb']:.1f} GB)\n"
            f"FFmpeg xfade: {'Có' if info['xfade_supported'] else 'Không'} · zoompan: {'Có' if info['zoompan_supported'] else 'Không'}\n"
            f"GPU encoder: {info['hardware_encoder'] or 'CPU (libx264)'}\n"
            f"→ {rec['width']}×{rec['height']} · {rec['fps']} FPS · CRF {rec['crf']} · Ken Burns: {rec['ken_burns']}",
        )
    def remove_clips(self):
        self.remove_items(self.clips)
    def remove_items(self,widget):
        for item in widget.selectedItems(): widget.takeItem(widget.row(item))
    def move(self,delta,widget=None):
        widget=self.clips if widget is None else widget
        n=widget.currentRow(); dest=n+delta
        if n>=0 and 0<=dest<widget.count(): widget.insertItem(dest,widget.takeItem(n)); widget.setCurrentRow(dest)
    def _audio_chapter_durations(self):
        audio_paths=[self.audio.item(i).data(Qt.UserRole) for i in range(self.audio.count())]
        if not audio_paths: return []
        try:
            from .long_video_composer import _probe, _duration
            return [_duration(_probe(p),'audio') for p in audio_paths]
        except (ValueError,OSError,RuntimeError):
            return []
    def _ensure_slide_audio_player(self):
        if self._slide_audio_player is not None:
            return self._slide_audio_player
        from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
        player=QMediaPlayer(self)
        audio_out=QAudioOutput(self)
        player.setAudioOutput(audio_out)
        player.mediaStatusChanged.connect(self._on_slide_audio_status)
        self._slide_audio_player=player
        self._slide_audio_out=audio_out
        self.apply_monitor_audio()
        return player
    def _on_slide_audio_status(self, status):
        if not getattr(self,'_slide_active',False) or not getattr(self,'_slide_has_audio',False):
            return
        from PySide6.QtMultimedia import QMediaPlayer
        if status==QMediaPlayer.EndOfMedia and self._slide_playing:
            next_idx=self._slide_audio_idx+1
            if next_idx<len(self._slide_audio_paths):
                self._slide_audio_idx=next_idx
                p=self._slide_audio_player
                p.setSource(QUrl.fromLocalFile(self._slide_audio_paths[next_idx]))
                p.play()
            else:
                self._slide_pos_ms=self._slide_total_ms
                self._slide_playing=False; self._slide_timer.stop()
                self._slide_render_frame()
                self.sync_transport()
    def _slide_sync_audio_to_pos(self, pos_ms, resume=False):
        if not self._slide_has_audio or not self._slide_audio_paths:
            return
        idx=0
        for i,off in enumerate(self._slide_audio_offsets_ms):
            if pos_ms>=off:
                idx=i
        local_ms=max(0, int(pos_ms - self._slide_audio_offsets_ms[idx]))
        player=self._ensure_slide_audio_player()
        target_path=self._slide_audio_paths[idx]
        if self._slide_audio_idx!=idx or player.source().toLocalFile()!=target_path:
            self._slide_audio_idx=idx
            player.setSource(QUrl.fromLocalFile(target_path))
        player.setPosition(local_ms)
        if resume:
            player.play()
    def _slide_start_preview(self, entries, label_text, autoplay=True):
        self.stop_preview()
        if not entries: return
        self._slide_entries=[(Path(p),float(d)) for p,d in entries]
        self._slide_total_ms=max(0,int(round(sum(d for _,d in self._slide_entries)*1000)))
        self._slide_pos_ms=0; self._slide_last_idx=-1
        self._slide_pixmap_cache={}
        # Attach narration audio chapters so slide + audio play in lockstep!
        audio_paths=[self.audio.item(i).data(Qt.UserRole) for i in range(self.audio.count())]
        offsets=[]; acc_ms=0
        durs=self._audio_chapter_durations() if audio_paths else []
        if audio_paths and len(durs)==len(audio_paths):
            self._slide_audio_paths=audio_paths
            for d in durs:
                offsets.append(acc_ms); acc_ms+=int(round(d*1000))
            self._slide_audio_offsets_ms=offsets
            self._slide_has_audio=True
            if acc_ms>self._slide_total_ms:
                self._slide_total_ms=acc_ms
        else:
            self._slide_audio_paths=[]; self._slide_audio_offsets_ms=[]; self._slide_has_audio=False
        self._slide_audio_idx=0
        self._slide_active=True
        self._slide_playing=bool(autoplay and (len(self._slide_entries)>1 or self._slide_has_audio))
        self.preview_hint.hide()
        if hasattr(self,'_preview_screen'): self._preview_screen.hide()
        self._slide_preview_label.show()
        self.preview_seek.setRange(0,self._slide_total_ms)
        self._slide_render_frame(force=True)
        if self._slide_has_audio:
            try:
                player=self._ensure_slide_audio_player()
                player.setSource(QUrl.fromLocalFile(self._slide_audio_paths[0]))
                self.apply_monitor_audio()
                if self._slide_playing: player.play()
                label_text=label_text.rstrip('.')+' · đang phát kèm audio.'
            except (ImportError,RuntimeError):
                self._slide_has_audio=False
        self._request_waveform_envelope(self._slide_audio_paths if self._slide_has_audio else None); self._sync_waveform_overlay()
        if self._slide_playing: self._slide_timer.start()
        self.status.setText(label_text)
        self.sync_transport()
    def _slide_tick(self):
        if not self._slide_active or not self._slide_playing: return
        if self._slide_has_audio and self._slide_audio_player is not None:
            from PySide6.QtMultimedia import QMediaPlayer
            st=self._slide_audio_player.mediaStatus()
            if self._slide_audio_player.playbackState()==QMediaPlayer.PlayingState:
                off=self._slide_audio_offsets_ms[self._slide_audio_idx] if self._slide_audio_idx<len(self._slide_audio_offsets_ms) else 0
                self._slide_pos_ms=min(self._slide_total_ms, off + int(self._slide_audio_player.position()))
                self._slide_render_frame()
            elif st in (QMediaPlayer.LoadingMedia, QMediaPlayer.BufferingMedia):
                pass
            return
        self._slide_pos_ms+=self._slide_timer.interval()
        if self._slide_pos_ms>=self._slide_total_ms:
            self._slide_pos_ms=self._slide_total_ms
            self._slide_playing=False; self._slide_timer.stop()
            self.sync_transport()
        self._slide_render_frame()
    def _slide_render_frame(self, force=False):
        if not self._slide_entries: return
        pos_s=self._slide_pos_ms/1000.0
        acc=0.0; idx=len(self._slide_entries)-1
        for i,(_p,d) in enumerate(self._slide_entries):
            if pos_s < acc + d:
                idx=i; break
            acc+=d
        if force or idx!=self._slide_last_idx:
            self._slide_last_idx=idx
            img_path=str(self._slide_entries[idx][0])
            pix=self._slide_pixmap_cache.get(img_path)
            if pix is None:
                pix=QPixmap(img_path)
                if len(self._slide_pixmap_cache)>16: self._slide_pixmap_cache.clear()
                self._slide_pixmap_cache[img_path]=pix
            if not pix.isNull():
                target=self._slide_preview_label.size()
                if target.width()>4 and target.height()>4:
                    self._slide_preview_label.setPixmap(pix.scaled(target,Qt.KeepAspectRatio,Qt.SmoothTransformation))
                else:
                    self._slide_preview_label.setPixmap(pix)
            else:
                self._slide_preview_label.setText('Không mở được ảnh: '+Path(img_path).name)
        if not self.preview_seek.isSliderDown():
            blocked=self.preview_seek.blockSignals(True)
            try: self.preview_seek.setValue(self._slide_pos_ms)
            finally: self.preview_seek.blockSignals(blocked)
        self.preview_time.setText(duration_text(self._slide_pos_ms/1000)+' / '+duration_text(self._slide_total_ms/1000))
        if hasattr(self,'_waveform_overlay'): self._waveform_overlay.set_playback(self._slide_pos_ms, self._slide_playing)
    def eventFilter(self, obj, event):
        if obj in (getattr(self, 'preview_host', None), getattr(self, '_fs_stage', None)):
            if getattr(self, 'wf_drag_btn', None) is not None and self.wf_drag_btn.isChecked() and self.waveform_style.currentData() != 'off':
                et = event.type()
                if et in (QEvent.MouseButtonPress, QEvent.MouseMove, QEvent.MouseButtonRelease):
                    ov = getattr(self, '_waveform_overlay', None)
                    rw, rh = max(1, obj.width()), max(1, obj.height())
                    if et == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                        self._wf_dragging = True
                        if ov is not None: ov.drag_active = True
                    if self._wf_dragging and et in (QEvent.MouseButtonPress, QEvent.MouseMove):
                        pos = event.position() if hasattr(event, 'position') else event.pos()
                        self._wf_pos_x = max(0, min(100, round(pos.x() / rw * 100)))
                        self._wf_pos_y = max(0, min(100, round(pos.y() / rh * 100)))
                        self._sync_waveform_overlay()
                        return True
                    if et == QEvent.MouseButtonRelease and self._wf_dragging:
                        self._wf_dragging = False
                        if ov is not None: ov.drag_active = False; ov.update()
                        self.invalidate_overview()
                        self.status.setText(f'Đã đặt vị trí sóng âm tại X={self._wf_pos_x}%, Y={self._wf_pos_y}%.')
                        return True
        if obj in (getattr(self, 'preview_host', None), getattr(self, '_fs_stage', None)) and event.type() == QEvent.Resize:
            ov = getattr(self, '_waveform_overlay', None)
            if ov is not None and ov.parent() is obj:
                ov.setGeometry(obj.rect())
                ov.raise_()
            if obj is getattr(self, '_fs_stage', None) and getattr(self, '_slide_active', False):
                self._slide_render_frame(force=True)
        return super().eventFilter(obj, event)
    def _load_custom_wf_presets(self):
        try:
            raw = QSettings('VNVoice', 'Studio80').value('composer/custom_waveform_presets', '{}')
            data = json.loads(raw) if isinstance(raw, str) and raw else {}
            return data if isinstance(data, dict) else {}
        except (ValueError, TypeError):
            return {}
    def _save_custom_wf_presets_store(self):
        QSettings('VNVoice', 'Studio80').setValue('composer/custom_waveform_presets', json.dumps(self._custom_wf_presets, ensure_ascii=False))
    def _reload_wf_preset_combo(self):
        blocked = self.waveform_preset.blockSignals(True)
        try:
            self.waveform_preset.clear()
            self.waveform_preset.addItem('Tùy chỉnh', 'custom')
            for k, v in WAVEFORM_PRESETS.items():
                self.waveform_preset.addItem(v['label'], k)
            for k, v in sorted(self._custom_wf_presets.items()):
                self.waveform_preset.addItem(f"★ {v.get('label', k)}", f'user:{k}')
        finally:
            self.waveform_preset.blockSignals(blocked)
    def _save_custom_wf_preset(self):
        name, ok = QInputDialog.getText(self, 'Lưu mẫu sóng âm', 'Tên mẫu cá nhân:')
        name = (name or '').strip()
        if not ok or not name:
            return
        key = name.lower().replace(' ', '_')[:32]
        self._custom_wf_presets[key] = {
            'label': name,
            'style': self.waveform_style.currentData(),
            'orientation': self.waveform_orientation.currentData(),
            'position': self.waveform_position.currentData(),
            'color': self.waveform_color.currentData(),
            'size': self.waveform_size.value(),
            'length': self.waveform_length.value(),
            'opacity': self.waveform_opacity.value(),
            'custom_hex': self._wf_custom_hex,
            'pos_x': self._wf_pos_x,
            'pos_y': self._wf_pos_y,
        }
        self._save_custom_wf_presets_store()
        self._reload_wf_preset_combo()
        idx = self.waveform_preset.findData(f'user:{key}')
        if idx >= 0: self.waveform_preset.setCurrentIndex(idx)
        self.status.setText(f'Đã lưu mẫu sóng âm: {name}')
    def _delete_custom_wf_preset(self):
        data = str(self.waveform_preset.currentData() or '')
        if not data.startswith('user:'):
            self.status.setText('Chỉ xóa được mẫu cá nhân (có dấu ★).')
            return
        key = data[5:]
        if key in self._custom_wf_presets:
            self._custom_wf_presets.pop(key)
            self._save_custom_wf_presets_store()
            self._reload_wf_preset_combo()
            self.status.setText('Đã xóa mẫu sóng âm cá nhân.')
    def _pick_waveform_hex(self):
        cur = QColor(resolve_waveform_hex(self.waveform_color.currentData(), self._wf_custom_hex))
        chosen = QColorDialog.getColor(cur, self, 'Chọn màu sóng âm tùy ý')
        if chosen.isValid():
            self._wf_custom_hex = chosen.name().lower()
            self.wf_hex_btn.setText(self._wf_custom_hex)
            self._sync_waveform_overlay()
            self.invalidate_overview()
    def _toggle_waveform_drag(self, active):
        if active:
            self.status.setText('Chế độ kéo vị trí BẬT: nhấn giữ chuột và kéo trên khung Preview để đặt sóng âm.')
        else:
            self._wf_dragging = False
            ov = getattr(self, '_waveform_overlay', None)
            if ov is not None: ov.drag_active = False; ov.update()
    def _reset_wf_free_coords(self, *_):
        if getattr(self, '_applying_wf_preset', False):
            return
        self._wf_pos_x = -1
        self._wf_pos_y = -1
    def open_batch_queue(self):
        from .batch_queue_panel import BatchQueueDialog
        dlg = BatchQueueDialog(self, self)
        dlg.exec()
    def _apply_waveform_preset(self, *_):
        key = str(self.waveform_preset.currentData() or '')
        preset = self._custom_wf_presets.get(key[5:]) if key.startswith('user:') else WAVEFORM_PRESETS.get(key)
        if not preset:
            return
        self._applying_wf_preset = True
        try:
            for combo, val in (
                (self.waveform_style, preset['style']),
                (self.waveform_orientation, preset['orientation']),
                (self.waveform_position, preset['position']),
            ):
                idx = combo.findData(val)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
            self.waveform_size.setValue(preset['size'])
            self.waveform_length.setValue(preset['length'])
            self.waveform_opacity.setValue(preset['opacity'])
            if 'color' in preset:
                ci = self.waveform_color.findData(preset['color'])
                if ci >= 0: self.waveform_color.setCurrentIndex(ci)
            self._wf_custom_hex = normalize_hex_color(preset.get('custom_hex', ''))
            self.wf_hex_btn.setText(self._wf_custom_hex if self._wf_custom_hex else 'Màu hex…')
            self._wf_pos_x = int(preset.get('pos_x', -1))
            self._wf_pos_y = int(preset.get('pos_y', -1))
        finally:
            self._applying_wf_preset = False
        self._on_waveform_option_changed()
        self.invalidate_overview()
    def _mark_waveform_preset_custom(self, *_):
        if getattr(self, '_applying_wf_preset', False) or not hasattr(self, 'waveform_preset'):
            return
        idx = self.waveform_preset.findData('custom')
        if idx >= 0 and self.waveform_preset.currentIndex() != idx:
            blocked = self.waveform_preset.blockSignals(True)
            try:
                self.waveform_preset.setCurrentIndex(idx)
            finally:
                self.waveform_preset.blockSignals(blocked)
    def _on_waveform_orientation_changed(self, *_):
        if getattr(self, '_applying_wf_preset', False):
            return
        ori = self.waveform_orientation.currentData()
        pos = self.waveform_position.currentData()
        if ori == 'vertical' and pos in ('bottom', 'top'):
            idx = self.waveform_position.findData('left')
            if idx >= 0:
                self.waveform_position.setCurrentIndex(idx)
        elif ori == 'horizontal' and pos in ('left', 'right'):
            idx = self.waveform_position.findData('bottom')
            if idx >= 0:
                self.waveform_position.setCurrentIndex(idx)
    def _on_waveform_option_changed(self, *_):
        if not hasattr(self, 'waveform_style'):
            return
        active = self.waveform_style.currentData() != 'off'
        for w in (self.waveform_orientation, self.waveform_color, self.waveform_position, self.waveform_size, self.waveform_length, self.waveform_opacity, self.wf_hex_btn, self.wf_drag_btn, self.wf_save_preset_btn, self.wf_del_preset_btn):
            w.setEnabled(active)
        if active and not self._slide_active and not self._preview_path:
            audio_paths = [self.audio.item(i).data(Qt.UserRole) for i in range(self.audio.count())]
            if audio_paths:
                self._request_waveform_envelope(audio_paths)
        self._sync_waveform_overlay()
    def _sync_waveform_overlay(self):
        ov = getattr(self, '_waveform_overlay', None)
        if ov is None or not hasattr(self, 'waveform_style'):
            return
        style = self.waveform_style.currentData()
        color = self.waveform_color.currentData()
        position = self.waveform_position.currentData()
        ori = self.waveform_orientation.currentData()
        host = ov.parentWidget() or self.preview_host
        ov.setGeometry(host.rect())
        ov.configure(
            style, color, position, self.progress_bar.isChecked(),
            orientation=ori, size=self.waveform_size.value(),
            length=self.waveform_length.value(), opacity=self.waveform_opacity.value(),
            custom_hex=getattr(self, '_wf_custom_hex', ''),
            pos_x=getattr(self, '_wf_pos_x', -1),
            pos_y=getattr(self, '_wf_pos_y', -1),
        )
        if style != 'off':
            ov.raise_()
            if not self._wf_timer.isActive():
                self._wf_timer.start()
        else:
            self._wf_timer.stop()
    def _wf_tick(self):
        ov = getattr(self, '_waveform_overlay', None)
        if ov is None or not ov.isVisible():
            self._wf_timer.stop()
            return
        if not ov.playing or ov.is_demo:
            ov.advance_phase(0.20)
    def _request_waveform_envelope(self, paths):
        ov = getattr(self, '_waveform_overlay', None)
        if ov is None:
            return
        if not paths:
            self._wf_source_key = None
            ov.set_envelope([], 0.0)
            return
        key = tuple(str(p) for p in paths)
        if key == self._wf_source_key and ov.envelope:
            return
        self._wf_source_key = key
        self._wf_token += 1
        token = self._wf_token
        def _worker():
            env, dur = extract_waveform_envelope(key, buckets_per_sec=20, max_buckets=12000)
            self._waveform_ready.emit(token, env, dur)
        threading.Thread(target=_worker, daemon=True).start()
    def _on_waveform_ready(self, token, env, dur):
        if token != self._wf_token:
            return
        ov = getattr(self, '_waveform_overlay', None)
        if ov is not None:
            ov.set_envelope(env, dur)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if getattr(self,'_slide_active',False):
            self._slide_render_frame(force=True)
    def open_clip(self):
        item=self.clips.currentItem()
        if item is None and self.clips.count(): self.clips.setCurrentRow(0); item=self.clips.currentItem()
        if not item: return
        path=item.data(Qt.UserRole)
        if is_slideshow_manifest(path):
            durs=self._audio_chapter_durations()
            total_audio=sum(durs) if durs else None
            try:
                entries,trans_s,_st=load_slideshow_manifest(path,total_audio,require_match=False)
                if total_audio and self.auto_fit_audio.isChecked() and abs(sum(d for _,d in entries)-total_audio)>0.05:
                    entries,trans_s=rescale_slideshow_entries(entries,total_audio,trans_s)
                    note=f'Đang xem thử slideshow ({len(entries)} ảnh · đã tự căn theo {total_audio:.1f}s audio).'
                else:
                    note=f'Đang xem thử slideshow ({len(entries)} ảnh · {sum(d for _,d in entries):.1f}s).'
            except (ValueError,OSError) as exc:
                QMessageBox.warning(self,'Xem thử slideshow',str(exc)); return
            self._slide_start_preview(entries,note,autoplay=True); return
        if is_image_source(path):
            all_imgs=[self.clips.item(i).data(Qt.UserRole) for i in range(self.clips.count())]
            if all(is_image_source(p) for p in all_imgs) and len(all_imgs)>1:
                durs=self._audio_chapter_durations()
                total_audio=sum(durs) if durs else 0.0
                if total_audio>0 and self.auto_fit_audio.isChecked():
                    if len(all_imgs)==len(durs):
                        entries=list(zip(all_imgs,durs))
                        note=f'Đang xem thử {len(entries)} ảnh (tự khớp 1–1 theo {len(durs)} chương audio).'
                    else:
                        slot=total_audio/len(all_imgs)
                        entries=[(p,slot) for p in all_imgs]
                        note=f'Đang xem thử {len(entries)} ảnh (chia đều {total_audio:.1f}s audio).'
                else:
                    entries=[(p,4.0) for p in all_imgs]
                    note=f'Đang xem thử {len(entries)} ảnh (4s/ảnh; thêm audio để tự căn thời gian).'
                self._slide_start_preview(entries,note,autoplay=True); return
            durs=self._audio_chapter_durations()
            dur=sum(durs) if durs else 5.0
            self._slide_start_preview([(path,dur)],f'Đang xem ảnh tĩnh: {Path(path).name} ({dur:.1f}s).',autoplay=bool(durs)); return
        self.preview_mode.setCurrentIndex(0); self.start_preview(path,muted=True)
    def pick_music(self):
        path,_=QFileDialog.getOpenFileName(self,'Chọn nhạc nền',self.music.text(),'Audio (*.wav *.mp3 *.m4a *.aac *.flac *.ogg *.opus);;Tất cả (*)')
        if path: self.music.setText(path)
    def pick_audio(self):
        item=self.audio.currentItem()
        start=(item.data(Qt.UserRole) if item else '') or getattr(self.owner,'_last_audiobook_folder','') or getattr(self.owner,'_last_audio_output','')
        paths,_=QFileDialog.getOpenFileNames(self,'Chọn audio theo chương',start,'Audio (*.wav *.mp3 *.m4a *.aac *.flac *.ogg *.opus);;Tất cả (*)')
        self.audio.add_paths(paths)
    def pick_output(self):
        p,_=QFileDialog.getSaveFileName(self,'Xuất video',self.output.text(),'MP4 (*.mp4)')
        if p: self.output.setText(str(Path(p).with_suffix('.mp4')))
    def manage_cache(self):
        start=self.last_output or self.output.text().strip()
        folder=QFileDialog.getExistingDirectory(self,'Chọn thư mục chứa cache xuất video',str(Path(start).parent) if start else '')
        if not folder: return
        def done(r):
            names=('Video','Chương audio','LUFS','MP4 phục hồi','Thư mục tạm đã ghép')
            detail='\n'.join(f"{name}: {v['files']} tệp · {v['bytes']/1024**2:.2f} MiB"+(' · đang bận/lỗi' if v['skipped'] else '') for name,v in zip(names,r.values()))
            if not any(v['files'] for v in r.values()):
                QMessageBox.information(self,'Cache xuất video',detail); return
            if QMessageBox.question(self,'Cache xuất video',detail+'\n\nDọn cache và thư mục tạm đã ghép bị bỏ lại? Không xóa nguồn và MP4 đã xuất.')!=QMessageBox.Yes: return
            def cleared(report):
                freed=sum(v['freed'] for v in report.values())
                skipped=sum(v['skipped'] for v in report.values())
                QMessageBox.information(self,'Cache xuất video',f'Dung lượng giải phóng ước tính {freed/1024**2:.2f} MiB. Nhóm bận/lỗi: {skipped}.')
            self.owner.enqueue(maintain_cache,folder,True,success=cleared)
        self.owner.enqueue(maintain_cache,folder,success=done)
    def open_result(self):
        if self.last_output and Path(self.last_output).is_file(): QDesktopServices.openUrl(QUrl.fromLocalFile(self.last_output))
        else: QMessageBox.information(self,'Ghép video','Chưa có kết quả.')
    def mark_custom(self,*_):
        if not self._applying_profile: self.profile.setCurrentIndex(self.profile.findData('custom'))
    def apply_profile(self,*_):
        p=self.profile.currentData()
        if p=='custom': return
        size,fps,crf,bitrate,preset,mono={'balanced':((1280,720),24,25,96,'medium',True),'small':((854,480),15,27,80,'slow',True),'quality':((1920,1080),30,22,128,'medium',False)}[p]
        self._applying_profile=True
        for combo,val in ((self.size,size),(self.fps,fps),(self.bitrate,bitrate),(self.preset,preset),(self.codec,'h264'),(self.fit,'contain')):
            for i in range(combo.count()):
                if combo.itemData(i)==val or (isinstance(val,tuple) and tuple(combo.itemData(i))==val): combo.setCurrentIndex(i); break
        self.crf.setValue(crf)
        self.mono.setChecked(mono)
        self._applying_profile=False
    def export_smart_srt(self):
        """Convert a narration script (.txt) into balanced Netflix-style Vietnamese .srt timed to audio."""
        txt_path, _ = QFileDialog.getOpenFileName(self, 'Chọn kịch bản lời đọc (.txt)', '', 'Văn bản (*.txt);;Tất cả (*)')
        if not txt_path:
            return
        durs = self._audio_chapter_durations()
        total_dur = sum(durs) if durs else 0.0
        if total_dur <= 0.5:
            QMessageBox.warning(self, 'Phụ đề SRT', 'Hãy thêm ít nhất một file Audio chương để tự căn thời gian phụ đề.')
            return
        default_out = str(Path(txt_path).with_suffix('.srt'))
        out_path, _ = QFileDialog.getSaveFileName(self, 'Lưu phụ đề SRT thông minh', default_out, 'Phụ đề SRT (*.srt)')
        if not out_path:
            return
        try:
            from .smart_text_studio import segment_vietnamese_subtitles, assign_cue_timings
            raw = Path(txt_path).read_text(encoding='utf-8-sig')
            cues = segment_vietnamese_subtitles(raw, max_chars_per_line=42, max_lines=2)
            timed = assign_cue_timings(cues, 0.0, total_dur)
            def _ts(sec):
                ms = max(0, int(round(sec * 1000)))
                h, ms = divmod(ms, 3600000)
                m, ms = divmod(ms, 60000)
                s, ms = divmod(ms, 1000)
                return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'
            blocks = [
                f"{item['index']}\n{_ts(item['start'])} --> {_ts(item['end'])}\n{item['text']}"
                for item in timed
            ]
            Path(out_path).write_text('\n\n'.join(blocks) + '\n', encoding='utf-8')
            self.status.setText(f'Đã xuất {len(blocks)} dòng phụ đề SRT thông minh → {Path(out_path).name}')
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, 'Phụ đề SRT', f'Không thể tạo phụ đề: {exc}')
    def options(self):
        w,h=self.size.currentData()
        return ComposeOptions(
            width=w, height=h, fps=self.fps.currentData(), codec=self.codec.currentData(),
            crf=self.crf.value(), preset=self.preset.currentData(), audio_kbps=self.bitrate.currentData(),
            mono=self.mono.isChecked(), volume=self.volume.value(), fit=self.fit.currentData(),
            loop=self.loop.isChecked(), smart_compression=self.smart_compression.isChecked(),
            adaptive_fps=self.adaptive_fps.isChecked(), target_mb=self.target_mb.value(),
            music_path=self.music.text().strip(), music_volume=self.music_volume.value(),
            music_duck=self.music_duck.isChecked(), music_fade=self.music_fade.value(),
            normalize_chapters=self.normalize_chapters.isChecked(), loudness_target=self.loudness_target.currentData(),
            duck_ratio=self.duck_ratio.currentData(), music_crossfade=self.music_crossfade.value(),
            slideshow_transition=self.slideshow_transition.currentData(), ken_burns=self.ken_burns.currentData(),
            progress_bar=self.progress_bar.isChecked(), export_youtube_pack=self.export_youtube_pack.isChecked(),
            smart_fit_aspect=self.smart_fit_aspect.isChecked(), auto_fit_audio=self.auto_fit_audio.isChecked(),
            waveform_style=self.waveform_style.currentData(), waveform_color=self.waveform_color.currentData(),
            waveform_position=self.waveform_position.currentData(), waveform_orientation=self.waveform_orientation.currentData(), waveform_size=self.waveform_size.value(), waveform_length=self.waveform_length.value(), waveform_opacity=self.waveform_opacity.value(), waveform_custom_hex=getattr(self, '_wf_custom_hex', ''), waveform_pos_x=getattr(self, '_wf_pos_x', -1), waveform_pos_y=getattr(self, '_wf_pos_y', -1), hw_accel=self.hw_accel.isChecked(),
        )
    def save_profile(self):
        QSettings('VNVoice','Studio80').setValue('composer/custom_profile',json.dumps(asdict(self.options())))
        self.status.setText('Đã lưu cấu hình xuất trên máy này.')
    def load_profile(self):
        try:
            raw=QSettings('VNVoice','Studio80').value('composer/custom_profile','')
            if not raw: self.status.setText('Chưa có cấu hình đã lưu.'); return
            o=ComposeOptions(**json.loads(raw)); o.validate()
        except (ValueError,TypeError):
            self.status.setText('Cấu hình đã lưu không hợp lệ.'); return
        self.profile.setCurrentIndex(self.profile.findData('custom'))
        for widget,value in ((self.size,(o.width,o.height)),(self.fps,o.fps),(self.codec,o.codec),(self.preset,o.preset),(self.fit,o.fit),(self.bitrate,o.audio_kbps)):
            for index in range(widget.count()):
                candidate=widget.itemData(index)
                if candidate==value or (isinstance(value,tuple) and tuple(candidate)==value):
                    widget.setCurrentIndex(index); break
        self.crf.setValue(o.crf); self.volume.setValue(o.volume); self.mono.setChecked(o.mono); self.loop.setChecked(o.loop); self.smart_compression.setChecked(o.smart_compression); self.adaptive_fps.setChecked(o.adaptive_fps); self.target_mb.setValue(o.target_mb); self.music.setText(o.music_path); self.music_volume.setValue(o.music_volume); self.music_duck.setChecked(o.music_duck); self.music_fade.setValue(o.music_fade); self.music_crossfade.setValue(o.music_crossfade); self.normalize_chapters.setChecked(o.normalize_chapters); self.loudness_target.setCurrentIndex(self.loudness_target.findData(o.loudness_target)); self.duck_ratio.setCurrentIndex(self.duck_ratio.findData(o.duck_ratio)); idx=self.slideshow_transition.findData(o.slideshow_transition); self.slideshow_transition.setCurrentIndex(idx if idx>=0 else 0); kb_idx=self.ken_burns.findData(o.ken_burns); self.ken_burns.setCurrentIndex(kb_idx if kb_idx>=0 else 0); self.progress_bar.setChecked(o.progress_bar); self.export_youtube_pack.setChecked(o.export_youtube_pack); self.smart_fit_aspect.setChecked(o.smart_fit_aspect); self.auto_fit_audio.setChecked(o.auto_fit_audio); wf_idx=self.waveform_style.findData(o.waveform_style); self.waveform_style.setCurrentIndex(wf_idx if wf_idx>=0 else 0); wfc_idx=self.waveform_color.findData(o.waveform_color); self.waveform_color.setCurrentIndex(wfc_idx if wfc_idx>=0 else 0); wfp_idx=self.waveform_position.findData(o.waveform_position); self.waveform_position.setCurrentIndex(wfp_idx if wfp_idx>=0 else 0); wfo_idx=self.waveform_orientation.findData(getattr(o,'waveform_orientation','horizontal')); self.waveform_orientation.setCurrentIndex(wfo_idx if wfo_idx>=0 else 0); self.waveform_size.setValue(getattr(o,'waveform_size',100)); self.waveform_length.setValue(getattr(o,'waveform_length',84)); self.waveform_opacity.setValue(getattr(o,'waveform_opacity',95)); self._wf_custom_hex=normalize_hex_color(getattr(o,'waveform_custom_hex','')); self.wf_hex_btn.setText(self._wf_custom_hex if self._wf_custom_hex else 'Màu hex…'); self._wf_pos_x=int(getattr(o,'waveform_pos_x',-1)); self._wf_pos_y=int(getattr(o,'waveform_pos_y',-1)); self.hw_accel.setChecked(getattr(o, 'hw_accel', False)); self._on_waveform_option_changed()
    def inputs(self):
        videos=tuple(self.clips.item(i).data(Qt.UserRole) for i in range(self.clips.count())); audio=tuple(self.audio.item(i).data(Qt.UserRole) for i in range(self.audio.count()))
        if not videos or not audio: raise ValueError('Chọn ít nhất một video/ảnh/slideshow JSON và một audio lời đọc.')
        return videos,audio,self.options()
    def inspect(self):
        self.stop_preview()
        try: videos,audio,o=self.inputs()
        except ValueError as e: QMessageBox.warning(self,'Nguồn',str(e)); return
        revision=self._revision
        self.status.setText('Đang kiểm tra nguồn trong hàng đợi…')
        def done(r):
            if revision!=self._revision: return
            try: _verify_snapshot(r['identities'])
            except RuntimeError as exc: self.status.setText(str(exc)); return
            self._overview_base=overview_text(r,o)
            for widget,details in ((self.clips,r['video_details']),(self.audio,r['audio_details'])):
                for i,detail in enumerate(details):
                    item=widget.item(i); path=item.data(Qt.UserRole)
                    item.setText(Path(path).name+' · '+duration_text(detail['seconds']))
                    item.setToolTip(path+'\n'+source_detail(detail))
            self.status.setText('Đã kiểm tra nguồn · '+self._overview_base.split('\n')[0]); self.status.setToolTip(self._overview_base)
        self.owner.enqueue(inspect_composition,videos,audio,o,success=done,on_error=lambda msg:self.status.setText('Lỗi kiểm tra nguồn: '+str(msg)[:120]))
    def export(self,preview):
        self.stop_preview()
        try:
            videos,audio,o=self.inputs()
            if preview: target=self.owner._named_export(audio[0],'Xem_thu_video','.mp4')
            elif self.output.text().strip(): target=self.owner._reserve_dialog_output(self.output.text().strip(),'.mp4',(*videos,*audio))
            else: target=self.owner._named_export(audio[0],'Truyen_dai','.mp4')
        except (ValueError,OSError,RuntimeError) as e: QMessageBox.warning(self,'Xuất video',str(e)); return
        revision=self._revision
        def done(r):
            if preview:
                if revision!=self._revision: return
                self.last_preview=r['path']; self._sample_revision=revision; self._sample_identity=r.get('sample_identity')
                if not self.sample_is_current():
                    self.update_preview_actions(); self.status.setText('Mẫu hoặc nguồn đã thay đổi; hãy tạo mẫu mới.'); return
                if hasattr(self,'update_preview_actions'): self.update_preview_actions()
            else: self.last_output=r['path']; self.result_button.setEnabled(True); self.result_button.show()
            if revision!=self._revision: return
            detail=f"{'Xem thử' if preview else 'Hoàn thành'} · {r['duration']:.2f}s · {r['size_bytes']/1e6:.2f} MB · {r['path']}"
            if preview: detail+=f"\nƯớc tính toàn audio: {r['estimated_full_bytes']/1e6:.1f} MB ({'từ chu kỳ đầy đủ' if r['estimate_full_cycle'] else 'chỉ từ mẫu đầu; có thể sai lệch lớn'})."
            if r.get('codec_decision'):
                detail+=f"\nCodec tự chọn: {r['codec']} · {len(r['codec_decision']['windows'])} mẫu đối chứng."
            if r.get('fps_decision'):
                detail+=f"\nFPS tự chọn: {r['fps']} · {len(r['fps_decision']['windows'])} mẫu đối chứng."
            if r.get('compression'):
                accepted=sum(d['crf']>o.crf for d in r['compression'])
                detail+=f"\nNén thông minh: {accepted}/{len(r['compression'])} clip chọn CRF cao hơn qua mẫu SSIM."
            if r.get('youtube_pack'):
                yt=r['youtube_pack']
                detail+=f"\nGói YouTube: {yt['chapters_path']}"+(f" · Thumbnail: {yt['thumbnail_path']}" if yt.get('thumbnail_path') else '')
            if r.get('slideshow_modes'):
                modes=', '.join(f"{Path(k).name}: {v}" for k,v in r['slideshow_modes'].items())
                detail+=f"\nChuyển cảnh slideshow đã dùng: {modes}."
            if r.get('mux_recovered'): detail+='\nĐã phục hồi MP4 hoàn thành trước khi hủy.'
            quality=r.get('output_quality') or {}
            if quality:
                detail+=f"\nLệch thời lượng hình/tiếng: {quality['av_delta_seconds']*1000:.0f} ms."
                loud=quality.get('loudness')
                if loud: detail+=f"\nLUFS đầu ra: {loud['lufs']} · True Peak: {loud['true_peak']} dBTP."
                for warning in quality.get('warnings',[]): detail+='\n'+warning
            budget=r.get('target_size')
            if budget:
                verdict='chưa xác nhận (mẫu)' if preview else ('đạt' if budget['met'] else 'vượt mục tiêu')
                detail+=f"\nMục tiêu {budget['target_mb']} MB · {verdict} · ngân sách hình {budget['video_kbps']} kbps."
                if not budget['feasible']: detail+=' Ngân sách quá thấp; giữ chất lượng.'
                retry=budget.get('retry')
                if retry and retry.get('accepted'): detail+=f"\nTối ưu chu kỳ lần hai: {retry['initial_kbps']:.1f} → {retry['candidate_kbps']:.1f} kbps."
                elif retry and retry.get('reason')=='quality_rejected': detail+=' Giữ cấu hình vì đối chứng chất lượng không đạt.'
            self.status.setText(detail.split('\n')[0]+(f" · {r['fps']} FPS" if r.get('fps_decision') else '')+(f' · {verdict}' if budget else '')); self.status.setToolTip(detail)
            if preview: self.status.setText(f"Mẫu đã sẵn sàng · Ước tính MP4 {r['estimated_full_bytes']/1e6:.1f} MB"+('' if r['estimate_full_cycle'] else ' · có thể sai lệch'))
        def on_err(msg):
            self.status.setText('Lỗi xuất video: '+str(msg)[:120])
            self.status.setToolTip(str(msg))
        self.status.setText('Đang xếp hàng tạo mẫu 20 giây…' if preview else 'Đang xếp hàng xuất video đầy đủ…')
        self.owner.enqueue(compose_long_video,videos,audio,str(target),o,preview_seconds=20 if preview else None,success=done,on_error=on_err)
