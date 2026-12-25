import pytest
from vnvoice.speaker_alignment import resolve_locked_roles, bind_split_roles, analyze_review
from vnvoice.video_tools import Cue
from vnvoice.speaker_diarization import SpeakerTurn as T
from vnvoice.vietnamese_alignment import AlignedWord as W


def fixture():
    cues=[Cue(0,1000,'a',speaker='Lan'),Cue(1500,2500,'b',speaker='Lan'),Cue(3000,4000,'c',speaker='Minh'),Cue(4500,5500,'d',speaker='Minh'),Cue(6000,8000,'你好！ 我来了。')]
    turns=[T(0,1000,'B'),T(1500,2500,'B'),T(3000,4000,'A'),T(4500,5500,'A'),T(6000,6900,'B'),T(6950,8000,'A')]
    return cues,turns

@pytest.mark.parametrize('case', ['valid','one','conflict','reverse','weak','overlap'])
def test_anchor_mapping(case):
    cues,turns=fixture(); locked={0,1,2,3}
    if case=='one': locked.remove(1)
    if case=='conflict': cues[1].speaker='Other'
    if case=='reverse': cues[3].speaker='Lan'
    if case=='weak': turns[1]=T(1500,2500,'B',.5)
    if case=='overlap': turns.append(T(1600,1800,'A'))
    result=resolve_locked_roles(cues,turns,locked)
    assert result.get('B')==('Lan' if case=='valid' else None)
    assert result.get('A')==('Minh' if case!='reverse' else None)

@pytest.mark.parametrize('locked,expected', [({0,1,2,3},['Lan','Minh']),({0,2,3},['',''])])
def test_worker_preserves_confirmed_roles(monkeypatch,locked,expected):
    import vnvoice.speaker_diarization as d
    import vnvoice.region_asr as r
    cues,turns=fixture()
    monkeypatch.setattr(d,'diarize_video',lambda *a,**k:turns)
    monkeypatch.setattr(r,'recognize_word_regions',lambda *a,**k:[W('你好！',6100,6800),W('我来了。',7000,7800)])
    review=analyze_review('video',cues,locked,'zh','small',5,'balanced',0,'sherpa_onnx',regional=True,adaptive=True,allow_full_fallback=False)
    assert len(review.proposals)==1
    p=review.proposals[0]
    assert [part.speaker for part in p.parts]==expected
    assert ''.join(part.text for part in p.parts)==cues[4].text
    assert p.speakers==('B','A')
