from types import SimpleNamespace as NS
import sys
import pytest
from vnvoice.live_mix import LiveMix, track_ready

class Player:
    def __init__(self, duration=1000, empty=False, invalid=False, seekable=True):
        self.length=duration; self.empty=empty; self.invalid=invalid; self.seekable=seekable
        self.pos=0; self.state=1; self.paused=0; self.seeks=[]
    def source(self): return NS(isEmpty=lambda:self.empty)
    def mediaStatus(self): return 'invalid' if self.invalid else 'loaded'
    def duration(self): return self.length
    def isSeekable(self): return self.seekable
    def position(self): return self.pos
    def playbackState(self): return self.state
    def playbackRate(self): return 1.
    def setPlaybackRate(self,v): pass
    def setPosition(self,v): self.pos=v; self.seeks.append(v)
    def pause(self): self.paused+=1; self.state=0
    def play(self): self.state=1

class Output:
    def __init__(self): self.gain=1.; self.muted=False
    def setVolume(self,v): self.gain=v
    def setMuted(self,v): self.muted=v
    def isMuted(self): return self.muted

@pytest.mark.parametrize('kwargs,pos', [({'duration':0},0),({'empty':True},0),({'invalid':True},0),({'seekable':False},0),({},1000),({},-1)])
def test_unavailable_track(kwargs,pos):
    assert not track_ready(Player(**kwargs),pos,'invalid')

def test_ready(): assert track_ready(Player(),999,'invalid')

@pytest.mark.parametrize('kwargs', [{'duration':0},{'invalid':True},{'seekable':False},{'duration':200}])
def test_unavailable_narration_does_not_attenuate_original(monkeypatch,kwargs):
    monkeypatch.setitem(sys.modules,'PySide6.QtMultimedia',NS(QMediaPlayer=NS(InvalidMedia='invalid',PlayingState=1)))
    mix=LiveMix.__new__(LiveMix); mix.master=Player(2000); mix.master.pos=500
    mix.output=Output(); mix.players={'narration_volume':Player(**kwargs),'music_gain':Player(empty=True)}
    mix.outputs={k:Output() for k in mix.players}; mix._duck_queue=None; mix._duck_envelope=([1.]*40,50); mix._duck_status='test'
    mix.owner=NS(video_pro_mix=NS(isChecked=lambda:True),video_audio_mode=NS(currentData=lambda:'mix'),_video_mix_gains=lambda:dict(original_volume=1.,narration_volume=1.,music_gain=1.),_video_mastering_options=lambda:dict(duck=True,fade_in=0,fade_out=0),video_live_mix_btn=NS(setToolTip=lambda _:None))
    mix._sync_impl(True)
    assert mix.output.gain==1.
    assert mix.outputs['narration_volume'].gain==0
    assert mix.players['narration_volume'].paused==1
    assert not mix.players['narration_volume'].seeks
    # After a track becomes available, it is aligned and plays again.
    mix.players['narration_volume']=Player(2000)
    mix._sync_impl(True)
    assert mix.players['narration_volume'].seeks==[500]
    assert mix.output.gain<.5
