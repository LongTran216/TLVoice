from types import SimpleNamespace as S
from vnvoice.word_acoustic_audit import audit_words

def w(a,b,text='test'):
    return S(start_ms=a,end_ms=b,text=text)

def test_overlap_and_outside():
    r=audit_words([w(0,200),w(200,400),w(450,650),w(700,900)],[(0,200),(400,500),(600,800)],1000)
    assert (r['total'],r['unsupported'],r['partial'])==(4,1,0)
    assert r['examples']==[(200,400,'test')]

def test_partial_and_short():
    r=audit_words([w(0,200),w(200,250),w(300,500)],[(0,50)],1000)
    assert (r['partial'],r['unsupported'])==(1,1)

def test_invalid_and_missing():
    assert audit_words([],None,1000) is None
    assert audit_words(None,[],1000) is None
    assert audit_words([],[(0,500),(400,600)],1000) is None
    assert audit_words([w(0,0),w(0,1001),w(float('nan'),2)],[],1000)['invalid']==3


def test_randomized_overlap_reference():
    import random
    rng=random.Random(681)
    for _ in range(1000):
        points=sorted(rng.sample(range(1001),20))
        spans=list(zip(points[::2],points[1::2]))
        a,b=sorted(rng.sample(range(1001),2))
        cov=sum(max(0,min(b,y)-max(a,x)) for x,y in spans)
        r=audit_words([w(a,b)],spans,1000)
        assert r['unsupported']==int(b-a>=100 and cov==0)
        assert r['partial']==int(b-a>=100 and 0<cov<(b-a)*.5)
