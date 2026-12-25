import random
from types import SimpleNamespace
import pytest
from vnvoice.timeline_math import CueViewportIndex
from vnvoice import resource_runtime as r


def test_nested_long_cues_and_moving_rows():
    cues = [(0,0,200000,'long','')] + [(i%17,i*10,i*10+5,'short','') for i in range(1,10000)]
    idx = CueViewportIndex(cues)
    for left,right,moving in [(99900,99950,()),(99900,99950,(3,)),(0,200000,()),(200001,200002,(0,)),(100,90,())]:
        expected = [c for c in cues if (c[1]<=right and c[2]>=left) or c[0] in moving]
        assert idx.visible(left,right,moving)==expected


def test_randomized_viewport_parity():
    rng=random.Random(354)
    for n in (0,1,64,129,1024,4000):
        cues=[(rng.randrange(30), (a:=rng.randrange(100000)), a+rng.randrange(100000),str(i),'') for i in range(n)]
        idx=CueViewportIndex(cues)
        for _ in range(60):
            left=rng.randrange(200000); right=left+rng.randrange(20000); moving=[rng.randrange(30)]
            assert idx.visible(left,right,moving)==[c for c in cues if c[1]<=right and c[2]>=left or c[0] in moving]

@pytest.mark.parametrize('available,total',[(True,100),(10.5,100),(101,100),(0,0),(-1,100),(float('nan'),100)])
def test_invalid_ram(monkeypatch,available,total):
    import psutil
    monkeypatch.setattr(psutil,'virtual_memory',lambda:SimpleNamespace(available=available,total=total))
    assert r.memory_snapshot() is None


def test_partial_ram(monkeypatch):
    import psutil
    monkeypatch.setattr(psutil,'virtual_memory',lambda:SimpleNamespace(available=100))
    assert r.memory_snapshot()['available']==100
