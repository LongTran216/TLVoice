"""Read-only chapter playlist; lazy playback without decoding all chapters."""
from PySide6.QtCore import Qt, QUrl
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QListWidget,
                               QPushButton, QSlider, QCheckBox)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from .audiobook_timeline import locate, clock


class AudiobookTimelineDialog(QDialog):
    def __init__(self, chapters, parent=None):
        super().__init__(parent)
        self.chapters = chapters
        self.total = chapters[-1].end_ms
        self.active = -1
        self.pending = None
        self.closing = False
        self.timing_ok = True
        self.setWindowTitle('Timeline audiobook · RC179')
        self.resize(680,440)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f'{len(chapters)} chương · {clock(self.total)} · Chỉ xem và nghe'))
        self.list = QListWidget(self)
        for c in chapters:
            self.list.addItem(f'{c.index}. {c.title}   |   {clock(c.start_ms)} – {clock(c.end_ms)}')
        layout.addWidget(self.list,1)
        self.label = QLabel('Chọn chương để nghe'); self.label.setTextFormat(Qt.PlainText); layout.addWidget(self.label)
        self.slider = QSlider(Qt.Horizontal,self); self.slider.setRange(0,100000); self.slider.setTracking(False)
        layout.addWidget(self.slider)
        self.time = QLabel('00:00:00 / '+clock(self.total)); layout.addWidget(self.time)
        row = QHBoxLayout(); layout.addLayout(row)
        self.play = QPushButton('Phát'); row.addWidget(self.play)
        stop = QPushButton('Dừng'); row.addWidget(stop)
        self.auto = QCheckBox('Phát chương tiếp theo'); self.auto.setChecked(True); row.addWidget(self.auto)
        row.addStretch(1)
        self.player = QMediaPlayer(self); self.audio = QAudioOutput(self); self.player.setAudioOutput(self.audio)
        self.player.positionChanged.connect(self._position)
        self.player.mediaStatusChanged.connect(self._status)
        self.player.durationChanged.connect(self._check_duration)
        self.player.seekableChanged.connect(lambda _: self._apply_pending())
        self.player.errorOccurred.connect(self._error)
        self.player.playbackStateChanged.connect(lambda s: self.play.setText('Tạm dừng' if s == QMediaPlayer.PlayingState else 'Phát'))
        self.list.currentRowChanged.connect(lambda i: self._select(i,0,False))
        self.slider.sliderMoved.connect(lambda v: self.time.setText(clock(round(v*self.total/100000))+' / '+clock(self.total)))
        self.slider.valueChanged.connect(self._seek)
        self.play.clicked.connect(self._toggle)
        stop.clicked.connect(self._stop)
        self.list.setCurrentRow(0)

    def _select(self,i,local,play):
        if not 0 <= i < len(self.chapters): return
        c = self.chapters[i]
        if i == self.active and self.timing_ok and self.player.mediaStatus() in (QMediaPlayer.LoadedMedia,QMediaPlayer.BufferedMedia,QMediaPlayer.EndOfMedia):
            self.player.setPosition(local)
            if play: self.player.play()
            return
        self.pending = None
        self.player.stop()
        self.active = i
        self.timing_ok = True
        self.list.blockSignals(True); self.list.setCurrentRow(i); self.list.blockSignals(False)
        self.pending = (local,play)
        self.label.setText(f'Chương {c.index} · {c.title}')
        self.player.setSource(QUrl())
        self.player.setSource(QUrl.fromLocalFile(str(c.file)))
        self._position(local)

    def _check_duration(self,duration):
        if duration <= 0 or self.active < 0 or self.closing: return
        c = self.chapters[self.active]
        # Allow decoder rounding/MP3 padding, but reject a materially changed chapter.
        if abs(duration-(c.end_ms-c.start_ms)) > 250:
            self.timing_ok = False
            self.pending = None
            self.player.pause()
            self.label.setText('Thời lượng audio khác manifest; hãy xuất lại audiobook.')
        else: self._apply_pending()

    def _apply_pending(self):
        if (self.closing or not self.timing_ok or self.pending is None or
                self.player.duration() <= 0 or not self.player.isSeekable() or
                self.player.mediaStatus() not in (QMediaPlayer.LoadedMedia,QMediaPlayer.BufferedMedia)): return
        pos,play = self.pending; self.pending = None
        self.player.setPosition(min(pos,max(0,self.player.duration()-1)))
        if play: self.player.play()

    def _status(self,status):
        if self.closing: return
        if status in (QMediaPlayer.LoadedMedia,QMediaPlayer.BufferedMedia):
            self._check_duration(self.player.duration())
            self._apply_pending()
        elif status == QMediaPlayer.EndOfMedia and self.timing_ok and self.auto.isChecked() and self.active+1 < len(self.chapters):
            self._select(self.active+1,0,True)

    def _error(self,_error,message):
        self.pending = None
        self.timing_ok = False
        self.label.setText('Không phát được audio: '+str(message))

    def _position(self,local):
        if self.active < 0: return
        c = self.chapters[self.active]
        pos = min(c.end_ms,c.start_ms+max(0,local))
        if not self.slider.isSliderDown():
            self.slider.blockSignals(True); self.slider.setValue(round(pos/self.total*100000)); self.slider.blockSignals(False)
        self.time.setText(clock(pos)+' / '+clock(self.total))

    def _seek(self,value):
        i,local = locate(self.chapters,round(value*self.total/100000))
        self._select(i,local,self.player.playbackState()==QMediaPlayer.PlayingState or bool(self.pending and self.pending[1]))

    def _toggle(self):
        if not self.timing_ok: return
        if self.pending is not None:
            self.pending = (self.pending[0],not self.pending[1]); return
        if self.player.playbackState()==QMediaPlayer.PlayingState: self.player.pause()
        else: self.player.play()

    def _stop(self):
        self.pending = None; self.player.stop()

    def done(self,result):
        self.closing = True
        self._stop(); self.player.setSource(QUrl()); super().done(result)
