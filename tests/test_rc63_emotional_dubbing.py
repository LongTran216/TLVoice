import numpy as np
import soundfile as sf
from types import SimpleNamespace
from vnvoice.video_tools import Cue
from vnvoice.emotional_dubbing import analyse,select_voice,label

class Recognizer:
    def create_stream(self):
        return SimpleNamespace(accept_waveform=lambda *args:None,result=SimpleNamespace(text='你好',emotion='<|ANGRY|>',event='<|Speech|>'))
    def decode_stream(self,stream): pass

def test_evidence(tmp_path):
    wav=tmp_path/'source.wav';sf.write(wav,np.ones(32000)*.1,16000)
    rows=analyse(wav,[Cue(0,1000,'你好！'),Cue(1000,2000,'别走')],Recognizer(),compare=True)
    assert rows[0]['status']=='agreement' and rows[0]['emotion']=='angry'
    assert rows[1]['status']=='review'
    assert select_voice('A',rows[0],{'A':{'angry':'A angry'}})=='A angry'
    assert select_voice('B',rows[0],{'A':{'angry':'A angry'}})=='B'

def test_overlap_and_unknown(tmp_path):
    wav=tmp_path/'source.wav';sf.write(wav,np.ones(32000)*.1,16000)
    rows=analyse(wav,[Cue(0,1500,'a'),Cue(1000,2000,'b')],Recognizer())
    assert all(r['emotion']=='unknown' for r in rows)
    assert label('EMO_UNKNOWN')=='unknown'

def test_emotion_render(tmp_path,monkeypatch):
    import vnvoice.service, vnvoice.chinese_asr, vnvoice.emotional_dubbing
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    calls=[]
    def synth(text,out,voice=''):
        calls.append(voice);sf.write(out,np.sin(np.arange(12000)*.1)*.1,24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    monkeypatch.setattr(vnvoice.chinese_asr,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':'fake'},''))
    monkeypatch.setattr(vnvoice.chinese_asr,'create_recognizer',lambda *a:Recognizer())
    monkeypatch.setattr(vnvoice.emotional_dubbing,'load_bank',lambda p:{'A':{'angry':'A angry'}})
    wav=tmp_path/'source.wav';sf.write(wav,np.sin(np.arange(16000)*.1)*.1,16000)
    report=render_subtitle_dubbing([Cue(0,1000,'Xin chào')],'',voice='A',target_duration_ms=1000,alignment_mode='safe',prosody_source=str(wav),emotion_bank='bank.json',review_only=True,verify_fit=True)
    assert calls==['A angry'] and report['rows'][0]['emotion']=='angry'
