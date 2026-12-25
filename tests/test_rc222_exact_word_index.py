import random
import threading
import pytest
from vnvoice import cue_alignment as ca
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W


def reference(words,target,lo,hi):
    ws=sorted((w for w in words if 0<=w.start_ms<w.end_ms and ca.normalized(w.text)),key=lambda w:(w.start_ms,w.end_ms))
    out=set()
    for j,w in enumerate(ws):
        if not lo<=w.start_ms<=hi: continue
        combined=''
        for k in range(j,len(ws)):
            v=ws[k]
            if v.end_ms>hi or (k>j and (v.start_ms-ws[k-1].end_ms>650 or v.start_ms<ws[k-1].end_ms)): break
            combined+=ca.normalized(v.text)
            if not target.startswith(combined): break
            if combined==target:
                out.add((w.start_ms,v.end_ms)); break
    return out


def test_randomized_exact_match_equivalence():
    rng=random.Random(222)
    for _ in range(100):
        words=[W(rng.choice(['你','好','世界','a','Ａ','!','é','e\u0301']),a:=rng.randrange(0,5000),a+rng.randrange(-10,700)) for _ in range(50)]
        index=ca._ExactWordIndex(iter(words))
        for _ in range(15):
            target=rng.choice(['你好','世界','aa','é','好','你世界','aé'])
            lo=rng.randrange(0,4000); hi=lo+rng.randrange(0,2000)
            expected=reference(words,target,lo,hi)
            assert index.matches(target,lo,hi)==expected
            unique=index.matches(target,lo,hi,unique_only=True)
            assert unique==expected if len(expected)<=1 else len(unique)==2 and unique<=expected


def test_shared_normalization(monkeypatch):
    words=[W('你好',600,1400),W('世界',1600,2400),W('朋友',2600,3400)]
    cues=[Cue(i*1000,i*1000+800,w.text) for i,w in enumerate(words)]
    original=ca.normalized; calls=[]
    def count(text):
        calls.append(text); return original(text)
    monkeypatch.setattr(ca,'normalized',count)
    p,m=ca.propose_adaptive(cues,iter(words))
    assert m['mode']=='global_offset' and len(p)==3
    assert len(calls)==len(words)+len(cues)


def test_cancellation_before_index_and_during_match():
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError): ca._ExactWordIndex([W('a',0,100)],stop)
    index=ca._ExactWordIndex([W('a',0,100)])
    with pytest.raises(InterruptedError): index.matches('a',0,100,stop)


def test_ambiguity_and_gap():
    words=[W('你',0,100),W('好',800,900),W('你好',1000,1100),W('你好',1200,1300)]
    index=ca._ExactWordIndex(words)
    assert index.matches('你好',0,1500)=={(1000,1100),(1200,1300)}
    assert ca.propose([Cue(200,1500,'你好')],words)==[]


def test_overlapping_native_word_is_not_exact_timing_evidence():
    assert ca._ExactWordIndex([W('你',0,300), W('好',250,500)]).matches('你好',0,1000)==set()
    assert ca._ExactWordIndex([W('你',0,300), W('好',300,500)]).matches('你好',0,1000)=={(0,500)}
