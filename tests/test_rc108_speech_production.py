from types import SimpleNamespace as S
import wave
from vnvoice.asr_recovery import recover_gaps
from vnvoice.speaker_casting import VoiceProfile, suggest_voices
from vnvoice.autonomous import Production
from dataclasses import asdict

def test_short_clip_recovery_budget(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*32000)
    class Model:
        calls=0
        def transcribe(self,a,**kw):
            self.calls+=1
            return iter([S(start=.1,end=.8,text='你好',avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.,words=[])]),None
    model=Model()
    rows=recover_gaps(model,p,[],'zh',2,{'beam_size':6},speech_spans=[(0,16000)],fraction=.3)
    assert model.calls==2 and len(rows)==1

def test_distinct_casting_preserves_existing():
    profiles=[VoiceProfile(s,'Thiên nam (ước lượng)',.7) for s in ('A','B')]
    suggest_voices(profiles,[{'name':'Nam 1'},{'name':'Nam 2'}],{'A':'Nam 1'})
    assert [p.voice_suggestion for p in profiles]==['Nam 1','Nam 2']

def test_batch_options_roundtrip():
    config=Production('source','workspace',asr_gap_recovery=False,asr_glossary='八戒',subtitle_style={'font_size':48})
    assert Production(**asdict(config))==config
