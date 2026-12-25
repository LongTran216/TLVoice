import pytest
from vnvoice import speaker_alignment as sa, shared_alignment_evidence as ev
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T

@pytest.mark.parametrize('cache_kind,expected_calls', [('full',0),('partial',1),('stale',1),('disabled',1)])
def test_shared_speaker_words(monkeypatch,tmp_path,cache_kind,expected_calls):
    import vnvoice.speaker_diarization as diar
    import vnvoice.region_asr as region
    cues=[Cue(0,2000,'你好！ 我来了。'),Cue(3000,5000,'再见！ 明天见。')]
    words=[W('你好！',100,800),W('我来了。',1000,1800),W('再见！',3100,3800),W('明天见。',4000,4800)]
    turns=[T(0,900,'A'),T(950,2000,'B'),T(3000,3900,'A'),T(3950,5000,'B')]
    calls=[]
    def dia(*a,**kw):
        assert kw['split_clusters'] is True
        if cache_kind!='disabled': assert kw['pcm_checkpoint_dir']==tmp_path
        return turns
    def rec(source,windows,*a,**kw):
        calls.append(windows)
        return words
    monkeypatch.setattr(diar,'diarize_video',dia)
    monkeypatch.setattr(region,'recognize_word_regions',rec)
    monkeypatch.setattr(ev,'evidence_key',lambda *a:'valid')
    data={'key':'invalid' if cache_kind=='stale' else 'valid','words':tuple(words[:2] if cache_kind=='partial' else words)}
    result=sa.analyze_review('video',cues,[],'zh','small',5,'balanced',0,'sherpa_onnx',regional=True,adaptive=True,allow_full_fallback=False,checkpoint_dir=None if cache_kind=='disabled' else tmp_path,alignment_evidence=data,split_clusters=True)
    assert [p.row for p in result.proposals]==[0,1]
    assert len(calls)==expected_calls
    if cache_kind=='partial': assert len(calls[0])==1 and calls[0][0][0]>=2000
    assert result.reasons.get('shared_words',0)=={'full':2,'partial':1}.get(cache_kind,0)
    assert result.asr_used==bool(expected_calls)
