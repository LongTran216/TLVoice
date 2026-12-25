"""Interactive timeline; table remains authoritative for subtitle edits."""
from PySide6.QtCore import Qt, Signal, QRectF, QTimer, QSize
from PySide6.QtGui import QPainter, QColor, QPen, QImage, QAction, QPalette
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QCheckBox, QSlider, QLabel, QToolButton, QMenu, QSizePolicy
from threading import Event
from .timeline_media import cancellable_preview, source_signature
from .timeline_math import group_envelope, edit_interval, thumbnail_tiles, drag_mode, visible_peak_indices, group_drag_delta, waveform_layers, CueViewportIndex, pixel_waveform, WaveformGeometryCache, playhead_dirty_spans, follow_offset, ruler_ticks, ruler_label, ruler_dirty_ticks, waveform_pixel_slice, dirty_time_window, cue_at_pixel
from .ui_icons import studio_nav_icon, studio_preview_icon
from .workspace_core import speaker_track_color
from .speech_workspace import SpeechIntervalIndex


class TimelineCanvas(QWidget):
    seek = Signal(int)
    select = Signal(int)
    edit = Signal(int, int, int)
    drag_preview = Signal(int, int, int, int)
    drag_finished = Signal()
    group_edit = Signal(object, int)
    track_action = Signal(int)
    inspect_track = Signal(int)
    inspect_speech = Signal(int, int)

    TRACKS = (
        (0, 'video', 'Video'),
        (1, 'audio', 'Âm thanh gốc'),
        (2, 'captions', 'Phụ đề'),
        (3, 'mic', 'Thuyết minh'),
        (4, 'mic', 'Vai theo câu'),
        (5, 'audio', 'Lời nói VAD / Sherpa'),
    )
    LEFT_WIDTH = 184
    ROW_TOP = 28
    ROW_HEIGHT = 30
    SUBTITLE_TRACK_INDEX = 2
    NARRATION_TRACK_INDEX = 3

    def __init__(self):
        super().__init__()
        self.setFixedHeight(self.ROW_TOP + 4 * self.ROW_HEIGHT + 2)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setToolTip('Kéo khối: di chuyển · Kéo mép: đổi độ dài.\nChọn nhiều câu: kéo nhóm · Shift: di chuyển.')
        self.setAccessibleDescription('Kéo thân khối để di chuyển, kéo mép để đổi độ dài. Shift + kéo để di chuyển. Phím trái/phải dịch 100 ms. Xem Hướng dẫn sử dụng để biết thêm.')
        self.setMinimumWidth(0)
        self.hidden_tracks = {4,5}
        self.speech_spans = ()
        self.speech_gaps = ()
        self._speech_index = SpeechIntervalIndex()
        self._gap_index = SpeechIntervalIndex()
        self.thumbs = []
        self.detail_thumbs = []
        self.detail_range = None
        self.peaks = []
        self.narration_peaks = []
        self.narration_detail = []
        self.narration_range = None
        self.detail_peaks = []
        self.detail_audio_range = None
        self.duration = 1
        self.position = 0
        self.cues = []
        self._cue_index = CueViewportIndex(())
        self._indexed_cues = self.cues
        self._audio_geometry = WaveformGeometryCache()
        self._narration_geometry = WaveformGeometryCache()
        self.zoom = 1.
        self.offset = 0
        self.snap = True
        self.locked = False
        self.drag = None
        self.group_rows = set()
        self.group_drag = None
        self.preview_timer = QTimer(self)
        self.preview_timer.setSingleShot(True)
        self.preview_timer.setInterval(45)
        self.preview_timer.timeout.connect(self.preview_drag)
        self.selected = -1
        self.track_buttons = {}
        self._track_icons = {}
        self._track_icon_color = None
        for i, label, icon, tip in ((1, 'Tắt tiếng gốc', 'volume', 'Bật/tắt âm thanh gốc khi xem video'), (2, 'Phụ đề', 'captions', 'Ẩn/hiện chữ phụ đề trên video preview'), (3, 'Thuyết minh', 'play', 'Nghe riêng file thuyết minh; không trộn realtime')):
            button = QToolButton(self)
            button.setAutoRaise(True)
            button.setFixedSize(24, 24)
            button.setIconSize(QSize(16, 16))
            button.setIcon(studio_nav_icon(icon) if i == 2 else studio_preview_icon(icon))
            button.setAccessibleName(label)
            button.setToolTip(tip)
            button.move(self.LEFT_WIDTH - 30, self.row_y(i) + 2)
            button.clicked.connect(lambda checked=False, track=i: self.track_action.emit(track))
            self.track_buttons[i] = button

    def row_y(self, track_index):
        offset = 1 if track_index == 5 and 4 in self.hidden_tracks else 0
        return self.ROW_TOP + (track_index - offset) * self.ROW_HEIGHT

    def subtitle_band(self):
        return self.row_y(self.SUBTITLE_TRACK_INDEX) + 1

    def narration_center(self):
        return self.row_y(self.NARRATION_TRACK_INDEX) + self.ROW_HEIGHT // 2

    def scale(self):
        return max(1, self.width() - self.LEFT_WIDTH - 2) * self.zoom / max(1, self.duration)

    def x(self, t):
        return self.LEFT_WIDTH + (t - self.offset) * self.scale()

    def time(self, x):
        return max(0, min(self.duration, round((x - self.LEFT_WIDTH) / self.scale() + self.offset)))

    def set_position(self, p):
        previous_x = int(self.x(self.position))
        self.position = p
        new_x = int(self.x(p))
        for x, width in playhead_dirty_spans(previous_x, new_x, self.LEFT_WIDTH, self.width()):
            self.update(x, 0, width, self.height())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self.parentWidget(), '_detail_timer'):
            self.parentWidget()._invalidate_detail()

    def _draw_track_label(self, painter, y, icon, label, hidden):
        painter.fillRect(0, y, self.LEFT_WIDTH - 1, self.ROW_HEIGHT - 2, self.palette().color(QPalette.AlternateBase))
        painter.setPen(self.palette().color(QPalette.PlaceholderText if hidden else QPalette.Text))
        track = (y - self.ROW_TOP) // self.ROW_HEIGHT
        if track == 4 and 4 in self.hidden_tracks and 5 not in self.hidden_tracks:
            track = 5
        color=self.palette().color(QPalette.Text).name()
        if color != self._track_icon_color:
            self._track_icons={i:studio_nav_icon(icon,color).pixmap(16,16) for i,icon,_ in self.TRACKS}
            self._track_icon_color=color
        painter.drawPixmap(8, y + 6, self._track_icons[track])
        painter.drawText(QRectF(29, y, self.LEFT_WIDTH - 62, self.ROW_HEIGHT - 2), Qt.AlignVCenter, painter.fontMetrics().elidedText(label, Qt.ElideRight, self.LEFT_WIDTH - 62))

    def cue_index(self):
        if self._indexed_cues is not self.cues:
            self._cue_index = CueViewportIndex(self.cues)
            self._indexed_cues = self.cues
        return self._cue_index

    def visible_cues(self, left, right, moving=()):
        return self.cue_index().cached_visible(left, right, moving)

    def paintEvent(self, e):
        dirty = e.rect()
        dirty_left, dirty_right = dirty.left()-2, dirty.right()+2
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.fillRect(self.rect(), self.palette().color(QPalette.Window))
        p.setPen(self.palette().color(QPalette.Text))
        for track_index, icon, label in self.TRACKS:
            if track_index in (4,5) and track_index in self.hidden_tracks:
                continue
            y = self.row_y(track_index)
            if dirty_left < self.LEFT_WIDTH:
                self._draw_track_label(p, y, icon, label, track_index in self.hidden_tracks)
            p.fillRect(self.LEFT_WIDTH, y, max(0, self.width() - self.LEFT_WIDTH), self.ROW_HEIGHT - 2, self.palette().color(QPalette.Base))
        p.save()
        p.setClipRect(self.LEFT_WIDTH, 0, max(0, self.width() - self.LEFT_WIDTH), self.height())
        ticks, step = ruler_ticks(self.duration, self.zoom, max(1, self.width()-self.LEFT_WIDTH), self.offset)
        # Bound label overhang using the widest digit and the longest possible label.
        fm = p.fontMetrics()
        sample = ruler_label(max(0, int(self.duration)), step)
        label_width = len(sample) * max(fm.horizontalAdvance(c) for c in "0123456789:.") + 8
        for t in ruler_dirty_ticks(ticks, self.offset, self.scale(), self.LEFT_WIDTH,
                                   dirty_left, dirty_right, label_width):
            x = int(self.x(t))
            p.setPen(self.palette().color(QPalette.Dark))
            p.drawLine(x, 20, x, self.height())
            p.setPen(self.palette().color(QPalette.Text))
            p.drawText(x + 3, 15, ruler_label(t, step))
        if self.duration > 1:
            if 0 not in self.hidden_tracks and dirty.bottom() >= self.row_y(0)-2 and dirty.top() <= self.row_y(0)+self.ROW_HEIGHT+2:
                p.fillRect(QRectF(self.x(0), self.row_y(0) + 1, self.duration * self.scale(), self.ROW_HEIGHT - 8), self.palette().color(QPalette.Highlight))
                p.setPen(self.palette().color(QPalette.HighlightedText))
                if not self.thumbs:
                    p.drawText(self.LEFT_WIDTH + 8, self.row_y(0) + 20, 'Video nguồn')
                p.setRenderHint(QPainter.SmoothPixmapTransform, True)
                overview_frames = [(round((i + .5) * self.duration / 8), img) for i, img in self.thumbs]
                tile_h = self.ROW_HEIGHT - 8
                # Restrict expensive image cropping and scaling to the dirty strip.
                # Preserve the global tile grid and the original tile midpoint.
                for tx, tw in thumbnail_tiles(self.x(0), self.duration * self.scale(),
                                              max(self.LEFT_WIDTH, dirty_left),
                                              min(self.width(), dirty_right + 1),
                                              72 if self.zoom > 1 else max(72, self.duration * self.scale() / 8)):
                    midpoint = self.time(tx + tw / 2)
                    # Keep the overview visible until detailed frames cover this tile.
                    frames = (self.detail_thumbs if self.zoom > 1 and self.detail_thumbs and self.detail_range
                              and self.detail_range[0] <= midpoint <= self.detail_range[1] else overview_frames)
                    if not frames:
                        continue
                    stamp, img = min(frames, key=lambda pair: abs(pair[0] - midpoint))
                    if img.isNull():
                        continue
                    ratio = tw / tile_h
                    sw = min(img.width(), img.height() * ratio)
                    sh = sw / ratio
                    source = QRectF((img.width() - sw) / 2, (img.height() - sh) / 2, sw, sh)
                    p.drawImage(QRectF(tx, self.row_y(0) + 1, tw, tile_h), img, source)
            if 1 not in self.hidden_tracks and dirty.bottom() >= self.row_y(1)-2 and dirty.top() <= self.row_y(1)+self.ROW_HEIGHT+2:
                p.setPen(self.palette().color(QPalette.Highlight))
                center = self.row_y(1) + self.ROW_HEIGHT // 2
                points = self._audio_geometry.points(self.peaks, self.detail_peaks, self.detail_audio_range, self.duration, self.zoom, self.offset, self.width(), self.LEFT_WIDTH)
                for x, peak in waveform_pixel_slice(points, dirty_left, dirty_right):
                    p.drawLine(x, center - int(peak * 10), x, center + int(peak * 10))
        subtitle_y = self.subtitle_band()
        moving = set(self.group_drag[0]) if self.group_drag else set()
        if self.drag: moving.add(self.drag[0])
        cue_left, cue_right = dirty_time_window(self.offset, self.scale(), self.LEFT_WIDTH, self.width(), dirty_left, dirty_right)
        cues = ()
        if self.SUBTITLE_TRACK_INDEX not in self.hidden_tracks or 4 not in self.hidden_tracks:
            if cue_right >= cue_left:
                if dirty_left <= self.LEFT_WIDTH and dirty_right >= self.width()-1:
                    cues = self.visible_cues(cue_left, cue_right, moving)
                else:
                    cues = self.cue_index().visible(cue_left, cue_right, moving)
        for row, a, b, text, speaker in cues:
            if self.group_drag and row in self.group_drag[0]:
                a += self.group_drag[3]; b += self.group_drag[3]
            if self.drag and self.drag[0] == row:
                a, b = self.drag[5]
            if self.x(a) + max(4, (b-a)*self.scale()) < self.LEFT_WIDTH or self.x(a) > self.width():
                continue
            if text and self.SUBTITLE_TRACK_INDEX not in self.hidden_tracks:
                r = QRectF(self.x(a), subtitle_y, max(4, (b - a) * self.scale()), self.ROW_HEIGHT - 8)
                p.setBrush(QColor('#8b5e1b'))
                p.setPen(QPen(QColor('#ffffff' if row == self.selected or row in self.group_rows else '#8ea1b8'), 1))
                p.drawRoundedRect(r, min(6, r.width() / 2), 6)
                p.setBrush(Qt.NoBrush)
                p.setPen(QColor('#ffffff'))
                p.save()
                p.setClipRect(r, Qt.IntersectClip)
                p.drawText(r.adjusted(6, 0, -4, 0), Qt.AlignVCenter, text)
                p.restore()
            if 4 not in self.hidden_tracks:
                role_rect = QRectF(self.x(a), self.row_y(4)+1, max(4, (b-a)*self.scale()), self.ROW_HEIGHT-8)
                p.setBrush(QColor(speaker_track_color(speaker)))
                p.setPen(QPen(QColor('#ffffff' if row == self.selected or row in self.group_rows else '#8ea1b8'), 1))
                p.drawRoundedRect(role_rect, 4, 4)
                p.save()
                p.setClipRect(role_rect, Qt.IntersectClip)
                p.setPen(QColor('#ffffff'))
                p.drawText(role_rect.adjusted(5,0,-3,0), Qt.AlignVCenter, speaker or 'Chưa gán')
                p.restore()
        if 5 not in self.hidden_tracks:
            y = self.row_y(5) + 1
            if not self.speech_spans:
                p.setPen(self.palette().color(QPalette.PlaceholderText))
                p.drawText(self.LEFT_WIDTH+8, y+18, 'Chưa có bản đồ Speech-First cho nguồn này')
            for index, color in ((self._speech_index, '#367c70'), (self._gap_index, '#bc8548')):
                regions = index.visible(cue_left, cue_right)
                p.setPen(Qt.NoPen); p.setBrush(QColor(color))
                for a,b in regions:
                    x1,x2=self.x(a),self.x(b)
                    if x2 < self.LEFT_WIDTH or x1 > self.width(): continue
                    p.drawRoundedRect(QRectF(x1,y,max(1,x2-x1),self.ROW_HEIGHT-8),3,3)
            p.setBrush(Qt.NoBrush)
        if (self.narration_peaks or self.narration_detail) and self.NARRATION_TRACK_INDEX not in self.hidden_tracks:
            p.setPen(self.palette().color(QPalette.Text))
            center = self.narration_center()
            points = self._narration_geometry.points(self.narration_peaks, self.narration_detail, self.narration_range, self.duration, self.zoom, self.offset, self.width(), self.LEFT_WIDTH)
            for x, peak in waveform_pixel_slice(points, dirty_left, dirty_right):
                p.drawLine(x, center - int(peak * 10), x, center + int(peak * 10))
        p.setPen(QPen(QColor('#f87171'), 2))
        x = int(self.x(self.position))
        p.drawLine(x, 0, x, self.height())
        p.restore()
        p.end()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        x, y = e.position().x(), e.position().y()
        t = self.time(x)
        if x < self.LEFT_WIDTH:
            for track, _, _ in self.TRACKS:
                if track in (4,5) and track in self.hidden_tracks: continue
                if self.row_y(track) <= y < self.row_y(track)+self.ROW_HEIGHT:
                    self.inspect_track.emit(track)
                    break
            return
        if 5 not in self.hidden_tracks and self.row_y(5) <= y < self.row_y(5)+self.ROW_HEIGHT:
            region = self._gap_index.at(t) or self._speech_index.at(t)
            if region:
                a,b = region
                self.inspect_speech.emit(a,b); self.seek.emit(a); return
            self.inspect_track.emit(5); self.seek.emit(t); return
        for track in (0,1,3):
            if track not in self.hidden_tracks and self.row_y(track) <= y < self.row_y(track)+self.ROW_HEIGHT:
                self.inspect_track.emit(track)
                break
        subtitle_top = self.subtitle_band()
        subtitle_bottom = subtitle_top + self.ROW_HEIGHT - 8
        if subtitle_top <= y < subtitle_bottom and self.SUBTITLE_TRACK_INDEX not in self.hidden_tracks:
            cue = cue_at_pixel(self.cue_index(), x, self.offset, self.scale(), self.LEFT_WIDTH, require_text=True)
            if cue is not None:
                row, a, b, text, speaker = cue
                self.setFocus()
                self.selected = row
                if not self.locked and row in self.group_rows and len(self.group_rows) > 1:
                    intervals = [(a1,b1) for r,a1,b1,_,_ in self.cues if r in self.group_rows]
                    if len(intervals) == len(self.group_rows):
                        self.group_drag = (frozenset(self.group_rows), group_envelope(intervals), t, 0, a)
                        self.setCursor(Qt.ClosedHandCursor)
                        self.update()
                        return
                self.select.emit(row)
                if not self.locked:
                    mode = drag_mode(x, self.x(a), self.x(b), bool(e.modifiers() & Qt.ShiftModifier))
                    self.drag = (row, a, b, t, mode, (a, b))
                self.setCursor(Qt.ClosedHandCursor if not self.locked else Qt.ArrowCursor)
                self.update()
                return
        if 4 not in self.hidden_tracks and self.row_y(4) <= y < self.row_y(4)+self.ROW_HEIGHT:
            cue = cue_at_pixel(self.cue_index(), x, self.offset, self.scale(), self.LEFT_WIDTH, require_text=False)
            if cue is not None:
                row, a, b, text, speaker = cue
                self.selected = row
                self.select.emit(row)
                self.update()
                return
        self.seek.emit(t)

    def cancel_drag(self):
        """Discard provisional edits and restore the committed preview."""
        active = self.drag is not None or self.group_drag is not None
        self.preview_timer.stop()
        self.drag = self.group_drag = None
        self.unsetCursor()
        if active:
            self.drag_finished.emit()
            self.update()
        return active

    def set_locked(self, locked):
        self.locked = bool(locked)
        if self.locked:
            self.cancel_drag()

    def mouseMoveEvent(self, e):
        if self.locked or self.SUBTITLE_TRACK_INDEX in self.hidden_tracks:
            self.cancel_drag()
            return
        self._update_drag_at(e.position().x())

    def _update_drag_at(self, x):
        if self.group_drag:
            rows, intervals, t, previous_delta, anchor = self.group_drag
            try:
                delta = group_drag_delta(intervals, anchor, self.time(x)-t, self.duration, 100 if self.snap else 0)
            except ValueError:
                delta = 0
            if delta == previous_delta:
                return
            self.group_drag = (rows, intervals, t, delta, anchor)
            if not self.preview_timer.isActive():
                self.preview_timer.start()
            self.update()
            return
        if self.drag:
            row, a, b, t, mode, previous = self.drag
            result = edit_interval(a, b, self.time(x) - t, mode, self.duration, 100 if self.snap else 0)
            if result == previous:
                return
            self.drag = (row, a, b, t, mode, result)
            if not self.preview_timer.isActive():
                self.preview_timer.start()
            self.update()

    def preview_drag(self):
        if self.group_drag:
            rows, _, _, delta, anchor = self.group_drag
            cue = self.cue_index().by_row(self.selected) if self.selected in rows else None
            if cue is not None:
                row, start, end, _, _ = cue
                self.drag_preview.emit(row, start + delta, end + delta, anchor + delta)
        elif self.drag:
            row, _, _, _, mode, (start, end) = self.drag
            self.drag_preview.emit(row, start, end, end - 1 if mode == 'right' else start)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        if self.locked or self.SUBTITLE_TRACK_INDEX in self.hidden_tracks:
            self.cancel_drag()
            return
        if self.drag or self.group_drag:
            self._update_drag_at(e.position().x())
        if self.group_drag:
            rows, _, _, delta, _ = self.group_drag
            self.preview_timer.stop()
            self.group_drag = None
            self.unsetCursor()
            if delta and not self.locked:
                self.group_edit.emit(tuple(sorted(rows)), delta)
            self.drag_finished.emit()
            self.update()
            return
        if self.drag:
            row, a, b, t, mode, result = self.drag
            self.preview_timer.stop()
            self.drag = None
            self.unsetCursor()
            if result != (a, b):
                self.edit.emit(row, *result)
                self.seek.emit(result[1] - 1 if mode == 'right' else result[0])
            self.drag_finished.emit()
            self.update()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape and self.group_drag:
            self.preview_timer.stop()
            anchor = self.group_drag[4]
            self.group_drag = None
            self.unsetCursor()
            self.drag_finished.emit()
            self.seek.emit(anchor)
            self.update()
            return
        if e.key() == Qt.Key_Escape and self.drag:
            self.preview_timer.stop()
            start = self.drag[1]
            self.drag = None
            self.drag_finished.emit()
            self.seek.emit(start)
            self.unsetCursor()
            self.update()
            return
        if not self.locked and self.SUBTITLE_TRACK_INDEX not in self.hidden_tracks and e.key() in (Qt.Key_Left, Qt.Key_Right):
            if self.drag or self.group_drag:
                return
            if self.selected in self.group_rows and len(self.group_rows) > 1:
                intervals = [(a, b) for r, a, b, _, _ in self.cues if r in self.group_rows]
                if len(intervals) == len(self.group_rows):
                    delta = (1000 if e.modifiers() & Qt.ShiftModifier else 100) * (1 if e.key() == Qt.Key_Right else -1)
                    try:
                        delta = group_drag_delta(intervals, intervals[0][0], delta, self.duration)
                    except ValueError:
                        return
                    if delta:
                        self.group_edit.emit(tuple(sorted(self.group_rows)), delta)
                return
            for row, a, b, _, _ in self.cues:
                if row == self.selected:
                    delta = (1000 if e.modifiers() & Qt.ShiftModifier else 100) * (1 if e.key() == Qt.Key_Right else -1)
                    result = edit_interval(a, b, delta, 'move', self.duration, 0)
                    if result != (a, b):
                        self.edit.emit(row, *result)
                    return
        super().keyPressEvent(e)

    def wheelEvent(self, e):
        if e.modifiers() & Qt.ControlModifier:
            self.parentWidget().change_zoom(1.5 if e.angleDelta().y() > 0 else 1 / 1.5, e.position().x())
            e.accept()
        else:
            e.ignore()


class ProTimeline(QWidget):
    undo = Signal()
    redo = Signal()
    inspect_cue = Signal()
    preview_refresh_requested = Signal()

    TRACK_MENU = (
        (0, '🎬 Video'),
        (1, '🔊 Âm thanh gốc'),
        (2, '💬 Phụ đề'),
        (3, '🎙 Thuyết minh'),
        (4, 'Vai theo câu (không phải VAD)'),
        (5, 'Lời nói VAD / Sherpa'),
    )

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        bar = QHBoxLayout()
        # The editor's collapsible header supplies the timeline title.
        bar.setSpacing(4)
        self.command_bar = bar
        bar.addStretch()
        transport = QHBoxLayout()
        transport.setSpacing(4)
        transport.addStretch()
        for name, callback in [('Hoàn tác', self.undo.emit), ('Làm lại', self.redo.emit), ('−', lambda: self.change_zoom(1 / 1.5)), ('+', lambda: self.change_zoom(1.5)), ('Vừa khung', lambda: self.change_zoom(0))]:
            b = QToolButton()
            b.setText(name)
            b.setMinimumHeight(28)
            b.setAutoRaise(True)
            b.setToolTip({'−':'Thu nhỏ dòng thời gian','+':'Phóng to dòng thời gian','Vừa khung':'Hiện toàn bộ video'}.get(name,name))
            b.clicked.connect(callback)
            b.setAccessibleName(b.toolTip())
            transport.addWidget(b)
        self.canvas = TimelineCanvas()
        self.zoom_label = QLabel('100%')
        self.zoom_label.setToolTip('Mức phóng đại timeline')
        transport.addWidget(self.zoom_label)
        tracks = QToolButton()
        tracks.setText('Hiển thị')
        tracks.setObjectName('videoEditCommands')
        tracks.setMinimumHeight(28)
        tracks.setAutoRaise(True)
        tracks.setPopupMode(QToolButton.InstantPopup)
        tracks.setToolTip('Ẩn/hiện các lớp biểu diễn trên timeline; không thay đổi âm thanh hoặc file xuất.')
        menu = QMenu(tracks); menu.setObjectName('videoEditMenu')
        menu.addSection('Lớp cơ bản')
        self.track_actions = {}
        for i, name in self.TRACK_MENU:
            if i == 4:
                menu.addSection('Phân tích lời thoại')
            action = menu.addAction(name)
            self.track_actions[i] = action
            action.setCheckable(True)
            action.setChecked(i not in (4,5))
            action.toggled.connect(lambda visible, index=i: self.set_track_visible(index, visible))
        menu.addSection('Điều hướng')
        self.follow_action = menu.addAction('Theo dõi vị trí phát')
        self.follow_action.setCheckable(True)
        self.follow_action.setChecked(False)
        self.follow_action.toggled.connect(self._follow_toggled)
        menu.addAction('Đến vị trí phát', lambda: self.reveal_time(self.canvas.position))
        menu.addSection('Biên tập')
        snap = menu.addAction('Bám mốc 100 ms'); snap.setCheckable(True); snap.setChecked(True)
        snap.toggled.connect(lambda v: setattr(self.canvas, 'snap', v))
        lock = menu.addAction('Khóa phụ đề'); lock.setCheckable(True)
        self.lock_action = lock
        lock.toggled.connect(self.canvas.set_locked)
        tracks.setMenu(menu)
        tracks.setAccessibleName("Hiển thị lớp timeline")
        transport.addWidget(tracks)
        layout.addLayout(bar)
        layout.addLayout(transport)
        layout.addWidget(self.canvas)
        self.selection_info = QLabel('Chưa chọn phụ đề')
        self.selection_info.setWordWrap(True)
        self.selection_info.setTextFormat(Qt.PlainText)
        self.selection_info.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        info = QHBoxLayout()
        info.addWidget(self.selection_info, 1)
        self.inspect_button = QToolButton(); self.inspect_button.setText('Sửa câu'); self.inspect_button.setToolTip('Mở thuộc tính câu đã chọn')
        self.inspect_button.setEnabled(False)
        self.inspect_button.clicked.connect(self.inspect_cue.emit)
        self.inspect_button.hide()
        self.scroll = QSlider(Qt.Horizontal)
        self.scroll.valueChanged.connect(self.pan)
        self.scroll.setAccessibleName("Cuộn dòng thời gian")
        layout.addLayout(info)
        layout.addWidget(self.scroll)
        self.scroll.hide()
        self._preview_closed = False
        self._tokens = {}
        self._voice_detail_key = None
        self._voice_detail_future = None
        self._media_key = None
        self._future = None
        self._narration_key = None
        self._narration_future = None
        self._detail_future = None
        self._detail_key = None
        self._detail_running_key = None
        self._detail_timer = QTimer(self)
        self._detail_timer.setSingleShot(True)
        self._detail_timer.setInterval(300)
        self._detail_timer.timeout.connect(self._request_detail)
        self._poll = QTimer(self)
        self._poll.setInterval(150)
        self._poll.timeout.connect(self._poll_media)

    def release_preview(self, *, final=False):
        """Cancel in-flight extraction and discard source-specific visual data."""
        self._detail_timer.stop()
        self._poll.stop()
        for slot in ('_future', '_narration_future', '_detail_future', '_voice_detail_future'):
            self._cancel_preview(slot)
        self._media_key = self._narration_key = None
        self._detail_key = self._detail_running_key = self._voice_detail_key = None
        c = self.canvas
        c.thumbs = []; c.peaks = []; c.detail_thumbs = []; c.detail_peaks = []
        c.narration_peaks = []; c.narration_detail = []
        c.detail_range = c.detail_audio_range = c.narration_range = None
        c.update()
        if final:
            self._preview_closed = True
            executor = getattr(self, '_executor', None)
            if executor is not None:
                executor.shutdown(wait=False, cancel_futures=True)
                del self._executor

    def hideEvent(self, event):
        self.release_preview()
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._preview_closed:
            self.preview_refresh_requested.emit()

    def _cancel_preview(self, slot):
        token = self._tokens.pop(slot, None)
        if token:
            token.set()
        future = getattr(self, slot, None)
        if future:
            future.cancel()
        setattr(self, slot, None)

    def _submit_preview(self, slot, fn, *args):
        if self._preview_closed or not self.isVisible():
            return
        self._cancel_preview(slot)
        token = Event()
        self._tokens[slot] = token
        setattr(self, slot, self._executor.submit(cancellable_preview, token, fn, *args))
        self._poll.start()

    def set_media(self, path, duration):
        if self._preview_closed or not self.isVisible():
            return
        from concurrent.futures import ThreadPoolExecutor
        from .timeline_media import extract
        try:
            key = (str(path), source_signature(path), int(duration)) if path and duration > 0 else None
        except OSError:
            key = None
        if key == self._media_key:
            return
        self._media_key = key
        self.canvas.cancel_drag()
        self._detail_key = None
        self.canvas.detail_thumbs = []
        self.canvas.detail_range = None
        self.canvas.detail_peaks = []
        self.canvas.detail_audio_range = None
        self._detail_timer.start()
        self.canvas.thumbs = []
        self.canvas.peaks = []
        self.canvas.update()
        self._cancel_preview('_future')
        self._cancel_preview('_detail_future')
        if not key:
            self._future = None
            return
        if not hasattr(self, '_executor'):
            self._executor = ThreadPoolExecutor(max_workers=1)
        self._submit_preview('_future', extract, *key)

    def set_narration(self, path, duration):
        if self._preview_closed or not self.isVisible():
            return
        from concurrent.futures import ThreadPoolExecutor
        from .timeline_media import audio_peaks
        try:
            key = (str(path), source_signature(path), int(duration)) if path and duration > 0 else None
        except OSError:
            key = None
        if key == self._narration_key:
            return
        self._voice_detail_key = None
        self._cancel_preview('_voice_detail_future')
        self._voice_detail_future = None
        self.canvas.narration_detail = []
        self.canvas.narration_range = None
        self._detail_timer.start()
        self._narration_key = key
        self.canvas.narration_peaks = []
        self.canvas.update()
        self._cancel_preview('_narration_future')
        self._narration_future = None
        if key:
            if not hasattr(self, '_executor'):
                self._executor = ThreadPoolExecutor(max_workers=1)
            self._submit_preview('_narration_future', audio_peaks, *key)

    def _request_detail(self):
        if self._preview_closed or not self.isVisible():
            return
        from .timeline_media import viewport_preview, viewport_audio
        c = self.canvas
        if c.zoom <= 1:
            self._cancel_preview('_detail_future')
            self._cancel_preview('_voice_detail_future')
            self._detail_key = None
            self._voice_detail_key = None
            return
        start = max(0, int(c.offset))
        end = min(c.duration, int(c.offset + c.duration / c.zoom))
        if self._narration_key:
            voice_key = (*self._narration_key[:2], start, end)
            if voice_key != self._voice_detail_key:
                self._voice_detail_key = voice_key
                self._submit_preview('_voice_detail_future', viewport_audio, *voice_key)
        if not self._media_key:
            return
        key = (*self._media_key[:2], start, end, min(32, max(1, (c.width() - c.LEFT_WIDTH + 71) // 72)))
        if key == self._detail_key:
            return
        self._detail_key = key
        self._detail_running_key = key
        self._submit_preview('_detail_future', viewport_preview, *key)

    def _poll_media(self):
        dirty = False
        if self._detail_future and self._detail_future.done():
            try:
                if self._detail_running_key and self._media_key and self._detail_running_key[:2] == self._media_key[:2]:
                    frames, peaks = self._detail_future.result()
                    if frames:
                        self.canvas.detail_thumbs = [(t, QImage.fromData(data)) for t, data in frames]
                        self.canvas.detail_range = self._detail_running_key[2:4]
                    if len(frames) != self._detail_running_key[4] or not peaks:
                        self._detail_key = None
                    if peaks:
                        self.canvas.detail_peaks = peaks
                        self.canvas.detail_audio_range = self._detail_running_key[2:4]
            except Exception:
                self._detail_key = None  # allow a later user seek to retry
            self._detail_future = None
            dirty = True
        if self._future and self._future.done():
            try:
                thumbs, peaks = self._future.result()
                self.canvas.thumbs = [(i, QImage.fromData(data)) for i, data in thumbs]
                self.canvas.peaks = peaks
            except Exception:
                self.canvas.thumbs = []
                self.canvas.peaks = []
            self._future = None
            dirty = True
        if self._narration_future and self._narration_future.done():
            try:
                self.canvas.narration_peaks = self._narration_future.result()
            except Exception:
                self.canvas.narration_peaks = []
            self._narration_future = None
            dirty = True
        if self._voice_detail_future and self._voice_detail_future.done():
            try:
                peaks = self._voice_detail_future.result()
                if peaks:
                    self.canvas.narration_detail = peaks
                    self.canvas.narration_range = self._voice_detail_key[2:4]
                else:
                    self._voice_detail_key = None
            except Exception:
                self._voice_detail_key = None
            self._voice_detail_future = None
            dirty = True
        if dirty:
            self.canvas.update()
        for slot in tuple(self._tokens):
            if getattr(self, slot, None) is None:
                self._tokens.pop(slot, None)
        if not any((self._future, self._narration_future, self._detail_future, self._voice_detail_future)):
            self._poll.stop()

    def _follow_toggled(self, enabled):
        if enabled:
            self.set_playback_position(self.canvas.position)

    def set_playback_position(self, position):
        c = self.canvas
        if self.follow_action.isChecked() and not (c.drag or c.group_drag):
            target = follow_offset(position, c.offset, c.duration, c.zoom)
            if target != c.offset:
                self.scroll.setValue(target)
        c.set_position(position)

    def _invalidate_detail(self):
        """Stop obsolete work immediately; debounce only the next submission."""
        for slot, key in (('_detail_future', '_detail_key'),
                          ('_voice_detail_future', '_voice_detail_key')):
            if getattr(self, slot, None) is not None:
                self._cancel_preview(slot)
                setattr(self, key, None)
                if slot == '_detail_future':
                    self._detail_running_key = None
        self._detail_timer.start()

    def pan(self, v):
        if self.canvas.offset == v:
            return
        self.canvas.offset = v
        self.canvas.update()
        self._invalidate_detail()

    def change_zoom(self, factor, anchor=None):
        c = self.canvas
        anchor = max(c.LEFT_WIDTH, min(c.width(), anchor if anchor is not None else c.x(c.position)))
        t = c.time(anchor)
        if c.drag or c.group_drag:
            return
        new_zoom = max(1, min(64, c.zoom * factor)) if factor else 1.
        if new_zoom == c.zoom and (factor or c.offset == 0):
            return
        c.zoom = new_zoom
        self.zoom_label.setText(f'{round(c.zoom * 100)}%')
        self.update_range()
        self.scroll.setValue(round(t - (anchor - c.LEFT_WIDTH) / c.scale()) if factor else 0)
        c.update()
        self._invalidate_detail()

    def update_range(self):
        c = self.canvas
        self.scroll.setRange(0, max(0, int(c.duration * (1 - 1 / c.zoom))))
        self.scroll.setVisible(c.zoom > 1)
        c.offset = self.scroll.value()

    def set_data(self, duration, cues):
        cues = list(cues)
        new_duration = max(1, duration, max((b for _, a, b, _, _ in cues), default=1))
        cues_changed = cues != self.canvas.cues
        duration_changed = new_duration != self.canvas.duration
        changed = cues_changed or duration_changed
        self.canvas.duration = new_duration
        cancelled = False
        if self.canvas.group_drag and changed:
            cancelled = True
            self.canvas.preview_timer.stop()
            self.canvas.group_drag = None
            self.canvas.unsetCursor()
        if self.canvas.drag and changed:
            cancelled = True
            self.canvas.drag = None
            self.canvas.preview_timer.stop()
            self.canvas.unsetCursor()
        if cues_changed:
            self.canvas.cues = cues
        if duration_changed:
            self.update_range()
            self._invalidate_detail()
        if changed:
            self.canvas.update()
        self.set_selected(self.canvas.selected)
        if cancelled:
            self.canvas.drag_finished.emit()

    def set_track_visible(self, index, visible):
        action = self.track_actions.get(index)
        if action is not None and action.isChecked() != visible:
            blocked=action.blockSignals(True)
            try: action.setChecked(visible)
            finally: action.blockSignals(blocked)
        if (index not in self.canvas.hidden_tracks) == bool(visible):
            return
        if visible:
            self.canvas.hidden_tracks.discard(index)
        else:
            self.canvas.hidden_tracks.add(index)
        if index == self.canvas.SUBTITLE_TRACK_INDEX and not visible:
            self.canvas.cancel_drag()
        if index in (4,5):
            count = len(self.canvas.TRACKS) - sum(i in self.canvas.hidden_tracks for i in (4,5))
            self.canvas.setFixedHeight(self.canvas.ROW_TOP + count*self.canvas.ROW_HEIGHT + 2)
        self.canvas.update()

    def reveal_time(self, position):
        """Reveal a requested time without resetting the user's zoom."""
        c = self.canvas
        if c.zoom > 1 and not c.offset <= position < c.offset+c.duration/c.zoom:
            self.scroll.setValue(round(position-c.duration/c.zoom*.25))
        c.set_position(position)

    def set_speech_map(self, spans, rows):
        from .speech_workspace import uncovered_ms
        new_spans = tuple(spans)
        # Snapshot values, not mutable row-list identity. Keep only one entry.
        key = (new_spans, tuple(tuple(row) for row in rows))
        if getattr(self, "_speech_gap_key", None) == key:
            return
        new_gaps = uncovered_ms(new_spans, key[1], minimum=100) if new_spans else ()
        self._speech_gap_key = key
        changed = new_spans != self.canvas.speech_spans or new_gaps != self.canvas.speech_gaps
        if new_spans != self.canvas.speech_spans:
            self.canvas.speech_spans = new_spans
            self.canvas._speech_index = SpeechIntervalIndex(new_spans)
        if new_gaps != self.canvas.speech_gaps:
            self.canvas.speech_gaps = new_gaps
            self.canvas._gap_index = SpeechIntervalIndex(new_gaps)
        if changed:
            self.canvas.update()

    def set_selected(self, row):
        self.canvas.selected = row
        cue = self.canvas.cue_index().by_row(row)
        key = (row, cue, frozenset(self.canvas.group_rows))
        if self.inspect_button.isEnabled() != (cue is not None):
            self.inspect_button.setEnabled(cue is not None)
        if cue:
            _, a, b, text, speaker = cue
            summary = f'Câu {row + 1} · {a / 1000:.3f}–{b / 1000:.3f} s · {max(0, b - a) / 1000:.2f} s'
            if speaker:
                summary += f' · {speaker}'
            tooltip = text
        else:
            summary, tooltip = 'Chưa chọn phụ đề', ''
        if self.selection_info.text() != summary:
            self.selection_info.setText(summary)
        if self.selection_info.toolTip() != tooltip:
            self.selection_info.setToolTip(tooltip)
        if getattr(self, '_selection_paint_key', None) != key:
            self._selection_paint_key = key
            self.canvas.update()
