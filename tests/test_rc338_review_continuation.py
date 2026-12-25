from vnvoice.speaker_alignment import analyze_review, continuation_scope, review_summary
from vnvoice.video_tools import Cue
from vnvoice.speaker_diarization import SpeakerTurn as T
from vnvoice.vietnamese_alignment import AlignedWord as W
import pytest

@pytest.mark.parametrize('matched',[True,False])
def test_continuation(monkeypatch,matched):
    import vnvoice.subtitle_ai as a
    import vnvoice.speaker_diarization as d
    import vnvoice.region_asr as r
    cues=[Cue(i*3000,i*3000+2000,'你好再见') for i in range(70)]
    turns=[t for c in cues for t in (T(c.start_ms,c.start_ms+900,'A'),T(c.start_ms+950,c.end_ms,'B'))]
    words=[w for c in cues for w in (W('你好',c.start_ms+100,c.start_ms+800),W('再见',c.start_ms+1000,c.start_ms+1800))]
    calls=[]
    monkeypatch.setattr(d,'diarize_video',lambda *a,**k:turns)
    monkeypatch.setattr(a,'transcribe_video',lambda *a,**k:pytest.fail('full ASR'))
    def region(source,windows,*a,**k):
        calls.extend(windows)
        assert len(windows)<=32 and sum(b-a for a,b in windows)<=120000
        return [w for w in words if any(a<=w.start_ms<w.end_ms<=b for a,b in windows)] if matched else []
    monkeypatch.setattr(r,'recognize_word_regions',region)
    scope=None; key=('source','state','zh'); unresolved=[]; proposals=[]
    for expected in (38,6,0):
        result=analyze_review('v',cues,[],'zh','small',5,'balanced',0,'sherpa_onnx',selected=scope,regional=True,adaptive=True,allow_full_fallback=False)
        assert len(result.unattempted_rows)==expected
        unresolved.extend(result.unresolved_rows); proposals.extend(p.row for p in result.proposals)
        assert result.deferred_count==len(result.unattempted_rows)+len(result.unresolved_rows)
        scope=continuation_scope((key,result.unattempted_rows),key)
    assert scope is None and len(calls)==len(set(calls))==70
    assert (proposals if matched else unresolved)==list(range(70))
    assert not (unresolved if matched else proposals)

def test_changed_context_invalidates_continuation():
    key=('source','state','zh')
    assert continuation_scope((key,(32,33)),key)==(32,33)
    for changed in [('new','state','zh'),('source','edited','zh'),('source','state','en')]:
        assert continuation_scope((key,(32,33)),changed) is None
    assert continuation_scope(None,key) is None
    assert continuation_scope((key,()),key) is None

def test_remap_pending_after_approved_splits():
    from vnvoice.speaker_alignment import remap_pending_rows, SplitProposal
    applied=[SplitProposal(4,(1,2,3),()),SplitProposal(1,(1,2),())]
    assert remap_pending_rows((0,2,5,8),applied)==(0,3,8,11)
    with pytest.raises(ValueError): remap_pending_rows((1,5),applied)
    with pytest.raises(ValueError): remap_pending_rows((5,),applied+applied)
