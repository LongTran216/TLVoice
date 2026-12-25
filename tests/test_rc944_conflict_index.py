import random
from vnvoice.recovery_content_audit import _StrongOverlapIndex, report_conflicts, select_rows
from test_rc937_confidence_conflict import hypothesis


def test_index_equivalent_to_exhaustive():
    rng = random.Random(944)
    for _ in range(80):
        entries = [(a, a+rng.randrange(1,100), rng.choice('ABC')) for a in (rng.randrange(500) for _ in range(100))]
        idx = _StrongOverlapIndex(entries)
        queries = entries + [(a,a+10,'A') for a in range(0,500,3)]
        for lo, hi, identity in queries:
            assert idx.competes(lo,hi,identity) == any(l<hi and h>lo and (l,h)!=(lo,hi) and k!=identity for l,h,k in entries)


def test_empty_touching_and_nested():
    assert not _StrongOverlapIndex([]).competes(0,10,'A')
    idx = _StrongOverlapIndex([(0,100,'B'),(20,30,'A'),(30,40,'A')])
    assert idx.competes(20,30,'A')
    assert not idx.competes(100,110,'A')
    assert not _StrongOverlapIndex([(20,30,'B')]).competes(20,30,'A')


def test_report_examples_exact_order():
    c = {(i,i+2,i,i+2,'A','B') for i in range(100)}
    report=report_conflicts(c)
    assert report['count']==100
    assert [r['kept_start_ms'] for r in report['examples']]==list(range(50))


def test_many_nonoverlapping_hypotheses():
    rows=[]
    for i in range(300):
        rows.extend([hypothesis(i+1,i+1.5,'A',.5),hypothesis(i+1,i+1.5,'B',.96)])
    conflicts=set()
    out=select_rows(rows,1000,301000,conflicts)
    assert len(out)==300 and all(r.text=='B' for r in out) and len(conflicts)==300
