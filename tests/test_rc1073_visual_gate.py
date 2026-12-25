import random
from types import SimpleNamespace
import pytest
from vnvoice.smart_hybrid import VisualIndex, corroborated

@pytest.mark.parametrize('a,b',[('price 1.25','price 125'),('minus -100','minus 100'),('now here','nowhere'),('今天价格100元','今天价格100元')])
def test_lexical(a,b):
    r=SimpleNamespace(start=1,end=2,text=a,avg_logprob=-.7,compression_ratio=1,no_speech_prob=.1)
    v=dict(start_ms=1000,end_ms=2000,text=b,review=False,count=4,confidence=.98)
    assert corroborated(r,VisualIndex([v])) == (a==b)
    v['confidence']=float('inf')
    assert not corroborated(r,[v])

def test_index_equivalence():
    rng=random.Random(1073)
    rows=[dict(start_ms=a,end_ms=a+rng.randrange(1,10000)) for a in [rng.randrange(50000) for _ in range(1000)]]
    index=VisualIndex(rows)
    for _ in range(300):
        a=rng.randrange(50000); b=a+rng.randrange(1,5000)
        expected=[v for v in rows if min(b,v['end_ms'])>max(a,v['start_ms'])]
        assert sorted(index.overlaps(a,b),key=lambda v:(v['start_ms'],v['end_ms']))==sorted(expected,key=lambda v:(v['start_ms'],v['end_ms']))
