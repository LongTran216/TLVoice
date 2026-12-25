from vnvoice.speaker_quality import SpeakerTurnIndex, assess_cues
from vnvoice.speaker_alignment import propose_splits
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T


def test_index_preserves_overlap_and_support():
    turns=[T(200,900,'B'),T(0,600,'A'),T(100,300,'A'),T(1000,1500,'C')]
    cues=[Cue(0,100,'a'),Cue(100,700,'b'),Cue(700,1000,'c'),Cue(2000,2100,'d')]
    index=SpeakerTurnIndex(turns)
    assert assess_cues(cues,index)==assess_cues(cues,turns)
    assert assess_cues(cues,index)[1].overlap
    assert assess_cues(cues,index)[-1].score is None


def test_sparse_selection_checks_only_matched_words(monkeypatch):
    import vnvoice.speaker_alignment as s
    real=s.assess_cues
    checked=[]
    def count(cues,turns,**kwargs):
        if kwargs.get('conservative'): checked.extend(cues)
        return real(cues,turns,**kwargs)
    monkeypatch.setattr(s,'assess_cues',count)
    words=[W('你好',i*1000,i*1000+400) for i in range(500)]
    words[1]=W('再见',1000,1400)
    cues=[Cue(0,1500,'你好再见')]
    turns=[T(0,400,'A'),T(1000,1400,'B')]
    result=propose_splits(cues,words,turns,adaptive=True)
    assert len(result)==1
    assert len(checked)==2
    assert ''.join(p.text for p in result[0].parts)==cues[0].text
