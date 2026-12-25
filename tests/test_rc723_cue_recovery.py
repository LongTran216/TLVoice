import numpy as np
import pytest
import soundfile as sf
from threading import Event
from vnvoice import subtitle_dubbing as dub, service
from vnvoice.video_tools import Cue


def test_retry_only_failed_cue(tmp_path, monkeypatch):
    calls=[]
    def synth(text, output, voice=''):
        calls.append(text)
        sf.write(output,np.full(2400, 0.0 if text=='bad' and calls.count(text)==1 else .2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    report={}
    target=tmp_path/'out.wav'
    dub.render_subtitle_dubbing([Cue(0,500,'good'),Cue(500,1000,'bad'),Cue(1000,1500,'last')],str(target),target_duration_ms=1500,alignment_mode='natural_no_overlap',timing_out=report)
    assert calls==['good','bad','bad','last']
    assert report['cue_audio_retries']==report['cue_audio_recovered']==1
    assert sf.info(target).frames==36000


def test_persistent_failure_preserves_output(tmp_path, monkeypatch):
    calls=[]
    def synth(text,output,voice=''):
        calls.append(text); sf.write(output,np.zeros(2400),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    target=tmp_path/'out.wav'; target.write_bytes(b'old')
    with pytest.raises(dub.InvalidCueAudio):
        dub.render_subtitle_dubbing([Cue(0,500,'bad')],str(target))
    assert calls==['bad','bad'] and target.read_bytes()==b'old'


def test_global_retry_budget(tmp_path,monkeypatch):
    calls=[]
    def synth(text,output,voice=''):
        calls.append(text); sf.write(output,np.full(2400,0.0 if calls.count(text)==1 else .2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    with pytest.raises(dub.InvalidCueAudio):
        dub.render_subtitle_dubbing([Cue(i*500,(i+1)*500,str(i)) for i in range(4)],str(tmp_path/'out.wav'))
    assert calls==['0','0','1','1','2','2','3']


def test_no_retry_on_synthesis_exception(tmp_path,monkeypatch):
    calls=[]
    def synth(text,output,voice=''):
        calls.append(text); raise RuntimeError('backend failure')
    monkeypatch.setattr(service,'synthesize',synth)
    with pytest.raises(RuntimeError,match='backend failure'):
        dub.render_subtitle_dubbing([Cue(0,500,'bad')],str(tmp_path/'out.wav'))
    assert calls==['bad']


def test_cancel_before_retry(tmp_path,monkeypatch):
    stop=Event(); calls=[]
    def synth(text,output,voice=''):
        calls.append(text); sf.write(output,np.zeros(2400),24000)
    def progress(d,t,m):
        if 'Tạo lại' in m: stop.set()
    monkeypatch.setattr(service,'synthesize',synth)
    with pytest.raises(InterruptedError):
        dub.render_subtitle_dubbing([Cue(0,500,'bad')],str(tmp_path/'out.wav'),cancel=stop,progress=progress)
    assert calls==['bad']
