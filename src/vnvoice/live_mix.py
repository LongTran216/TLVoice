"""Preview-only mix, using Qt media clocks. Final render remains authoritative."""
import math
from threading import Event, Thread
from queue import Queue, Empty
from .preview_duck import narration_envelope, duck_factor

def preview_gains(gains):
    # QAudioOutput supports only 0..1. Preserve relative balance without clipping.
    values={}
    for key,value in gains.items():
        gain=float(value)
        if not math.isfinite(gain): raise ValueError("Âm lượng preview không hợp lệ")
        values[key]=max(0.,gain)
    scale=max(1.,sum(values.values()))
    return {k:v/scale for k,v in values.items()}


def preview_fade(position_ms, duration_ms, fade_in=0., fade_out=0.):
    """Linear envelope matching the offline fade duration policy."""
    if duration_ms<=0: return 1.
    duration=duration_ms/1000.; position=max(0.,min(duration,position_ms/1000.))
    fi,fo=(min(max(0.,float(f)),duration/2) for f in (fade_in,fade_out))
    return min(1.,position/fi if fi else 1.,(duration-position)/fo if fo else 1.)


def needs_seek(master_ms, slave_ms, tolerance=180):
    return abs(master_ms-slave_ms)>tolerance


def track_ready(player, position, invalid_status):
    """Exclude loading, ended and invalid tracks from preview gain allocation."""
    return (not player.source().isEmpty() and player.mediaStatus() != invalid_status
            and player.duration() > 0 and 0 <= position < player.duration()
            and player.isSeekable())


class LiveMix:
    def __init__(self, owner, master, output):
        from PySide6.QtCore import QTimer
        self.owner=owner; self.master=master; self.output=output; self.enabled=False
        self.players={};self.outputs={}; self.prior_volume=1.; self._syncing=False
        self._duck_cancel=None; self._duck_queue=None; self._duck_envelope=None
        self._duck_status="Chưa phân tích track"
        self.timer=QTimer(owner);self.timer.setInterval(50);self.timer.timeout.connect(self.sync)
        master.playbackStateChanged.connect(self.sync)
        master.playbackRateChanged.connect(self.sync)
        master.sourceChanged.connect(lambda *_:self.disable())
        master.positionChanged.connect(self.on_position)
        output.mutedChanged.connect(self.sync)

    def _ensure_players(self):
        from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
        for key in ('narration_volume', 'music_gain'):
            if key in self.players: continue
            p=QMediaPlayer(self.owner); o=QAudioOutput(self.owner)
            p.setAudioOutput(o)
            self.players[key]=p; self.outputs[key]=o
            p.mediaStatusChanged.connect(self.sync)

    def on_position(self,*_):
        from PySide6.QtMultimedia import QMediaPlayer
        if self.enabled and self.master.playbackState()!=QMediaPlayer.PlayingState: self.sync(force_seek=True)

    def enable(self, paths):
        from PySide6.QtCore import QUrl
        from pathlib import Path
        self.disable(); self._ensure_players(); self.prior_volume=self.output.volume()
        for key,p in self.players.items():
            path=paths.get(key,'').strip()
            p.setSource(QUrl.fromLocalFile(str(Path(path).resolve())) if path and Path(path).is_file() else QUrl())
        path=paths.get('narration_volume','').strip()
        if path and Path(path).is_file():
            token=Event(); results=Queue(maxsize=1)
            self._duck_cancel=token; self._duck_queue=results
            self._duck_status='Đang phân tích track thuyết minh'
            def analyze():
                try: results.put((narration_envelope(path,token), 'Ducking preview theo RMS'))
                except Exception as exc: results.put((None, 'Không phân tích được track: '+str(exc)))
            Thread(target=analyze,daemon=True,name='vnvoice-preview-duck').start()
        self.enabled=True
        self.timer.start();self.sync()

    def disable(self):
        from PySide6.QtCore import QUrl
        was=self.enabled;self.enabled=False;self.timer.stop()
        if self._duck_cancel is not None: self._duck_cancel.set()
        self._duck_cancel=None;self._duck_queue=None;self._duck_envelope=None
        self._duck_status='Chưa phân tích track'
        for p in self.players.values(): p.stop();p.setSource(QUrl())
        if was:self.output.setVolume(self.prior_volume)

    def sync(self,*_,force_seek=False):
        if not self.enabled or self._syncing:return
        self._syncing=True
        try: self._sync_impl(force_seek)
        finally: self._syncing=False

    def _sync_impl(self, force_seek):
        from PySide6.QtMultimedia import QMediaPlayer
        w=self.owner
        if not w.video_pro_mix.isChecked() or w.video_audio_mode.currentData()!='mix':self.disable();return
        gains=w._video_mix_gains()
        pos = self.master.position()
        for key,p in self.players.items():
            if not track_ready(p, pos, QMediaPlayer.InvalidMedia): gains[key]=0.
        narration_gain=gains['narration_volume']
        options=w._video_mastering_options()
        if self._duck_queue is not None:
            try:
                self._duck_envelope,self._duck_status=self._duck_queue.get_nowait()
                self._duck_queue=None
            except Empty: pass
        w.video_live_mix_btn.setToolTip('Gain/mute/solo, fade; '+self._duck_status+'; chưa áp dụng LUFS hoặc limiter thời gian thực.')
        gains=preview_gains(gains)
        if options['duck']:
            factor=duck_factor(self._duck_envelope,self.master.position(),narration_gain)
            for key in ('original_volume','music_gain'): gains[key]*=factor
        envelope=preview_fade(self.master.position(),self.master.duration(),options['fade_in'],options['fade_out'])
        gains={k:v*envelope for k,v in gains.items()}
        self.output.setVolume(gains['original_volume'])
        playing=self.master.playbackState()==QMediaPlayer.PlayingState
        for key,p in self.players.items():
            o=self.outputs[key];o.setVolume(gains[key]);o.setMuted(self.output.isMuted())
            if not track_ready(p, pos, QMediaPlayer.InvalidMedia):
                p.pause();continue
            target=pos
            p.setPlaybackRate(self.master.playbackRate())
            if p.isSeekable() and ((force_seek and target!=p.position()) or needs_seek(target,p.position())):p.setPosition(target)
            if playing and p.playbackState()!=QMediaPlayer.PlayingState:p.play()
            elif not playing and p.playbackState()==QMediaPlayer.PlayingState:p.pause()
