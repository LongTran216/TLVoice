from vnvoice.speaker_alignment import analyze_review, review_summary, propose_splits
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T
from collections import Counter

def test_punctuation_preserves_text():
    c=[Cue(0,2000,'你好？ 我来了。')]; w=[W('你好，',100,800),W('我来了。',1000,1800)]; t=[T(0,900,'A'),T(950,2000,'B')]
    p=propose_splits(c,w,t,punctuation=True)[0]
    assert ''.join(x.text for x in p.parts)==c[0].text
    assert p.parts[0].text=='你好？ '
    c[0].text='你们？ 我来了。'; d=Counter()
    assert not propose_splits(c,w,t,punctuation=True,diagnostics=d)
    assert d['text_mismatch']==1

def test_skip_asr(monkeypatch):
    import vnvoice.subtitle_ai as a
    import vnvoice.speaker_diarization as d
    monkeypatch.setattr(d,'diarize_video',lambda *args,**kw:[T(0,2000,'A')])
    monkeypatch.setattr(a,'transcribe_video',lambda *args,**kw: (_ for _ in ()).throw(AssertionError('ASR unnecessary')))
    r=analyze_review('v',[Cue(0,2000,'hello')],[],'en','small',5,'balanced',0,'sherpa_onnx')
    assert not r.asr_used and r.reasons=={'single_or_missing_speaker':1}
    assert '1 câu' in review_summary(r)

def test_selected_and_checkpoint(monkeypatch,tmp_path):
    import vnvoice.subtitle_ai as a
    import vnvoice.speaker_diarization as d
    calls=[]
    def diar(*args,**kw):
        calls.append('diar'); return [T(0,900,'A'),T(950,2000,'B')]
    def asr(*args,**kw):
        calls.append('asr'); assert kw['checkpoint_dir']==tmp_path; return [W('你好，',100,800),W('我来了。',1000,1800)]
    monkeypatch.setattr(d,'diarize_video',diar); monkeypatch.setattr(a,'transcribe_video',asr)
    r=analyze_review('v',[Cue(0,2000,'你好？ 我来了。'),Cue(3000,4000,'other')],[],'zh','small',5,'balanced',0,'sherpa_onnx',selected=[0],checkpoint_dir=tmp_path)
    assert calls==['diar','asr'] and r.checked==1 and len(r.proposals)==1

def test_protected_no_model(monkeypatch):
    import vnvoice.speaker_diarization as d
    monkeypatch.setattr(d,'diarize_video',lambda *args,**kw: (_ for _ in ()).throw(AssertionError('diar unnecessary')))
    r=analyze_review('v',[Cue(0,2000,'hello',karaoke=True)],[],'en','small',5,'balanced',0,'sherpa_onnx')
    assert r.reasons=={'protected':1}
