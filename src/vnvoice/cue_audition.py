"""Play one time-bounded interval of the original source audio."""
from pathlib import Path
from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput


class CueAudition(QMediaPlayer):
    def __init__(self, parent, source):
        super().__init__(parent)
        self.output = QAudioOutput(self)
        self.setAudioOutput(self.output)
        self.interval = None
        self.mediaStatusChanged.connect(self._ready)
        self.positionChanged.connect(self._position)
        parent.finished.connect(self.finish)
        self.setSource(QUrl.fromLocalFile(str(Path(source).resolve())))

    def listen(self, start, end):
        self.finish()
        self.interval = (start, end)
        if self.mediaStatus() == QMediaPlayer.EndOfMedia:
            self.setPosition(start)
        self._ready(self.mediaStatus())

    def _ready(self, status):
        if (self.interval and status in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia)
                and self.playbackState() != QMediaPlayer.PlayingState):
            self.setPosition(self.interval[0])
            self.play()

    def _position(self, position):
        if self.interval and position >= self.interval[1]:
            self.finish()

    def finish(self, *_):
        self.interval = None
        self.pause()
