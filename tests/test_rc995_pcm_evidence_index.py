import random
from collections import OrderedDict
from vnvoice.recovery_evidence import PCMRecoveryEvidence


def test_randomized_legacy_equivalence():
    rng = random.Random(995)
    e = PCMRecoveryEvidence(64)
    old = OrderedDict()
    hits = scans = byte_count = 0
    for _ in range(20000):
        a = rng.randrange(100)
        b = a + rng.randrange(-1, 25)
        key = (a,b)
        if rng.random() < .4:
            v = bool(rng.randrange(2))
            e.remember(a,b,v,42)
            old[key] = v
            old.move_to_end(key)
            if len(old)>64: old.popitem(last=False)
            scans += 1; byte_count += 42
        else:
            if key in old:
                expected=old[key]; old.move_to_end(key)
            else:
                expected=next((v for (lo,hi),v in old.items() if (not v and lo<=a<b<=hi) or (v and a<=lo<hi<=b)),None)
            assert e.lookup(a,b) is expected
            hits += expected is not None
        assert e.ranges == old
    assert e.report()==dict(hits=hits,scans=scans,bytes_read=byte_count,entries=len(old))


def test_index_bounded_and_overwrite():
    e=PCMRecoveryEvidence(2)
    e.remember(0,10,False,20)
    e.remember(0,10,True,20)
    assert e.lookup(1,9) is None
    assert e.lookup(-1,11) is True
    e.remember(20,30,False,20)
    e.remember(40,50,False,20)
    assert e.lookup(-1,11) is None
    assert sum(map(len,e._starts.values()))==2
    assert sum(map(len,e._ends.values()))==2
