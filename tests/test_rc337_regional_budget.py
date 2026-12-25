import pytest
from vnvoice.speaker_alignment import analyze_review, review_summary
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T

@pytest.mark.parametrize('count,language,regional,expected_calls,expected_deferred', [(1,'zh',True,1,0),(40,'zh',True,1,8),(1,'auto',True,0,1),(1,'zh',False,0,1)])
def test_regional_only(monkeypatch,count,language,regional,expected_calls,expected_deferred):
    import vnvoice.subtitle_ai as a
    import vnvoice.speaker_diarization as d
    import vnvoice.region_asr as r
    cues=[]; turns=[]; words=[]; calls=[]
    for i in range(count):
        t=i*3000
        cues.append(Cue(t,t+2000,'你好再见'))
        turns.extend([T(t,t+900,'A'),T(t+950,t+2000,'B')])
        words.extend([W('你好',t+100,t+800),W('再见',t+1000,t+1800)])
    monkeypatch.setattr(d,'diarize_video',lambda *a,**k:turns)
    monkeypatch.setattr(a,'transcribe_video',lambda *a,**k:pytest.fail('unexpected full ASR'))
    def region(source,windows,*a,**k):
        calls.append(windows)
        assert len(windows)<=32 and sum(b-a for a,b in windows)<=120000
        return [w for w in words if any(a<=w.start_ms<w.end_ms<=b for a,b in windows)]
    monkeypatch.setattr(r,'recognize_word_regions',region)
    result=analyze_review('v',cues,[],language,'small',5,'balanced',0,'sherpa_onnx',regional=regional,adaptive=True,allow_full_fallback=False)
    assert len(calls)==expected_calls
    assert result.asr_used==bool(expected_calls)
    assert result.deferred_count==expected_deferred and result.fallback_count==0
    assert len(result.proposals)==count-expected_deferred
    assert all(''.join(p.text for p in row.parts)==cues[row.row].text for row in result.proposals)
    if language=='auto': assert 'Chọn ngôn ngữ nguồn' in review_summary(result)


def test_absolute_duration_budget(monkeypatch):
    import vnvoice.subtitle_ai as a
    import vnvoice.speaker_diarization as d
    import vnvoice.region_asr as r
    cues=[Cue(i*31000,i*31000+29000,'你好再见') for i in range(8)]
    turns=[t for c in cues for t in (T(c.start_ms,c.start_ms+14000,'A'),T(c.start_ms+14000,c.end_ms,'B'))]
    monkeypatch.setattr(d,'diarize_video',lambda *a,**k:turns)
    monkeypatch.setattr(a,'transcribe_video',lambda *a,**k:pytest.fail('unexpected full ASR'))
    def region(source,windows,*a,**k):
        assert len(windows)==4 and sum(b-a for a,b in windows)<=120000
        return []
    monkeypatch.setattr(r,'recognize_word_regions',region)
    result=analyze_review('v',cues,[],'zh','small',5,'balanced',0,'sherpa_onnx',regional=True,adaptive=True,allow_full_fallback=False)
    assert result.deferred_count==8 and result.asr_used
