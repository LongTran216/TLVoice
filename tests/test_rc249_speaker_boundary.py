from vnvoice.speaker_alignment import analyze_review, propose_splits, review_summary
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T


def sample():
    return [Cue(1000,3000,'你好！ 我来了。',speaker='Nam (ước lượng)'),Cue(40000,42000,'other')], [W('你好！',1100,1800),W('我来了。',2000,2800)], [T(1000,1900,'A'),T(1950,3000,'B')]


def test_explicit_assigned_review():
    c,w,t=sample()
    assert not propose_splits(c,w,t)
    p=propose_splits(c,w,t,selected=[0],review_assigned=True)[0]
    assert ''.join(x.text for x in p.parts)==c[0].text
    assert all(not x.speaker for x in p.parts)
    assert not propose_splits(c,w,t,locked=[0],selected=[0],review_assigned=True)
    c[0].karaoke=True
    assert not propose_splits(c,w,t,selected=[0],review_assigned=True)


def test_regional_review_no_full_fallback(monkeypatch):
    import vnvoice.subtitle_ai as a
    import vnvoice.speaker_diarization as d
    import vnvoice.region_asr as r
    c,w,t=sample()
    monkeypatch.setattr(d,'diarize_video',lambda *a,**k:t)
    monkeypatch.setattr(a,'transcribe_video',lambda *a,**k: (_ for _ in ()).throw(AssertionError('unexpected full ASR')))
    monkeypatch.setattr(r,'recognize_word_regions',lambda *a,**k:[])
    args=('v',c,[],'zh','small',5,'balanced',0,'sherpa_onnx')
    result=analyze_review(*args,selected=[0],review_assigned=True,regional=True,adaptive=True,allow_full_fallback=False)
    assert result.deferred_count==1 and result.fallback_count==0 and not result.proposals
    assert 'chưa chạy lại toàn video' in review_summary(result)
    monkeypatch.setattr(r,'recognize_word_regions',lambda *a,**k:w)
    result=analyze_review(*args,selected=[0],review_assigned=True,regional=True,adaptive=True,allow_full_fallback=False)
    assert len(result.proposals)==1 and not result.deferred_count
    result=analyze_review(*args,review_assigned=True,regional=True,adaptive=True,allow_full_fallback=False)
    assert not result.proposals and result.reasons['protected']==1
