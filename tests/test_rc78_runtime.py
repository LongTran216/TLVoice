import sys
from types import SimpleNamespace as S
from pathlib import Path
from vnvoice.resource_runtime import coordinated_external_model
from vnvoice.live_mix import LiveMix

def test_music_reclaims_loaded_tts(monkeypatch):
    from vnvoice import production_runtime
    calls=[]
    engine=S(_tts=object())
    monkeypatch.setitem(sys.modules,'vnvoice.service',S(engine=engine))
    monkeypatch.setattr(production_runtime,'release_tts',lambda: (calls.append('release'),setattr(engine,'_tts',None)))
    @coordinated_external_model
    def run(): calls.append('run');return 42
    assert run()==42 and run()==42
    assert calls==['release','run','run']

def test_music_no_service_import(monkeypatch):
    monkeypatch.delitem(sys.modules,'vnvoice.service',raising=False)
    assert coordinated_external_model(lambda: 1)()==1
    assert 'vnvoice.service' not in sys.modules

def test_lazy_mix(monkeypatch):
    class Signal:
        def connect(self,*a): pass
    class Timer:
        timeout=Signal()
        def __init__(self,*a): pass
        def setInterval(self,*a): pass
        def stop(self): pass
    made=[]
    class Player:
        mediaStatusChanged=Signal()
        def __init__(self,*a): made.append('player')
        def setAudioOutput(self,*a): pass
    class Output:
        def __init__(self,*a): made.append('audio')
    monkeypatch.setitem(sys.modules,'PySide6.QtCore',S(QTimer=Timer))
    monkeypatch.setitem(sys.modules,'PySide6.QtMultimedia',S(QMediaPlayer=Player,QAudioOutput=Output))
    master=S(**{k:Signal() for k in ['playbackStateChanged','playbackRateChanged','sourceChanged','positionChanged']})
    mix=LiveMix(None,master,S(mutedChanged=Signal()))
    assert not made and not mix.players
    mix._ensure_players();mix._ensure_players()
    assert made==['player','audio','player','audio']

def test_audio_dock_lazy_static():
    text=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text() + (Path(__file__).resolve().parents[1]/'src/vnvoice/main_widgets.py').read_text()
    panel=text.split('class AudioPreview(QWidget):')[1].split('class Waveform')[0]
    assert 'QMediaPlayer(' not in panel.split('@property')[0]
    assert 'if self._player is None:' in panel
