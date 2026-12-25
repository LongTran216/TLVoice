from vnvoice.cue_alignment import propose_speech_alignment, TimingProposal
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W


def fixture():
    texts=['第一句话','今天我们一起去学校吧','第三句话','最后一句话']
    cues=[Cue(i*4000,i*4000+1000,t) for i,t in enumerate(texts)]
    words=[W(t.replace('去','到'),i*4000+5000,i*4000+6000) for i,t in enumerate(texts)]
    return cues,words


def test_guided_near_match_between_exact_anchors():
    cues,words=fixture()
    p,m=propose_speech_alignment(cues,words)
    assert m['mode']=='global_offset'
    assert TimingProposal(1,9000,10000) in p
    assert m['guided_rows']==[1] and m['near_rows']==[1]


def test_no_extrapolation():
    cues,words=fixture()
    cues.append(Cue(16000,17000,'今天我们一起去公园吧'))
    words.append(W('今天我们一起到公园吧',21000,22000))
    p,m=propose_speech_alignment(cues,words)
    assert 4 not in {x.row for x in p}


def test_guided_ambiguous_rejected():
    cues,words=fixture()
    words.append(W('今天我们一起到学校吧',10300,11000))
    p,m=propose_speech_alignment(cues,words)
    assert 1 not in {x.row for x in p}


def test_protected_guided_row():
    cues,words=fixture()
    p,m=propose_speech_alignment(cues,words,locked={1})
    assert 1 not in {x.row for x in p}


def test_guided_drift_between_exact_anchors():
    times=[0,10000,20000,30000,40000]
    texts=['第一句话','第二句话','今天我们一起去学校吧','第四句话','第五句话']
    cues=[Cue(t,t+1000,text) for t,text in zip(times,texts)]
    words=[W(text.replace('去','到'),t+4000+t//50,t+5000+t//50) for t,text in zip(times,texts)]
    p,m=propose_speech_alignment(cues,words)
    assert m['mode']=='global_drift'
    assert TimingProposal(2,24400,25400) in p
    assert m['guided_rows']==[2]


def test_single_index(monkeypatch):
    import vnvoice.cue_alignment as ca
    original=ca._ExactWordIndex.__init__
    calls=[]
    def count(self,*args,**kwargs):
        calls.append(1)
        original(self,*args,**kwargs)
    monkeypatch.setattr(ca._ExactWordIndex,'__init__',count)
    ca.propose_speech_alignment(*fixture())
    assert len(calls)==1
