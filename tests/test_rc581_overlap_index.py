import random
from types import SimpleNamespace as S
from vnvoice.recall_verifier import SubtitleOverlapIndex, viable_views, confirm_pending
from test_rc121_coverage import pcm
from test_rc123_recall_verifier import Verifier
from test_rc513_actionable_recall import row


def test_index_equivalent_to_original():
    rng=random.Random(581)
    rows=[S(start=a,end=a+rng.uniform(.001,8)) for a in [rng.uniform(0,100) for _ in range(500)]]
    rows += [S(start=5,end=90), S(start=0,end=1)]
    rng.shuffle(rows)
    idx=SubtitleOverlapIndex(rows)
    for a,b in [(0,1),(1,5),(90,91),(110,111)]+[(a,a+rng.random()*2) for a in [rng.uniform(-5,110) for _ in range(2000)]]:
        assert idx.overlaps(a,b)==any(a<t.end and t.start<b for t in rows)


def test_exact_touch_and_nested():
    idx=SubtitleOverlapIndex([S(start=2,end=3), S(start=1,end=10)])
    assert idx.overlaps(8,9)
    assert not idx.overlaps(10,11)
    assert not idx.overlaps(0,1)
    assert SubtitleOverlapIndex([]).overlaps(0,1) is False


def test_nonfinite_preserves_predicate():
    rows=[S(start=float('nan'),end=10),S(start=1,end=float('inf'))]
    assert SubtitleOverlapIndex(rows).overlaps(100,101)


def test_index_invalidated_after_acceptance(pcm):
    pending=[(0,2,[[row(.5,1.5)]]),(1,3,[[row(1.1,1.8)]])]
    report=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=a,end=b) for a,b,_ in pending])
    out=confirm_pending([],pending,pcm,Verifier('你好'),report)
    assert len(out)==1 and out[0].start==.5
    assert report['independent_stale_skipped']==1


def test_incremental_index_equivalence():
    rows=[S(start=0,end=1)]
    idx=SubtitleOverlapIndex(rows)
    for i in range(1,100):
        new=S(start=i*2,end=i*2+1)
        rows.append(new); idx.extend([new])
        for a,b in [(i*2+.1,i*2+.2),(i*2+1,i*2+2),(0,.1),(2,3),(200,201)]:
            assert idx.overlaps(a,b)==any(a<t.end and t.start<b for t in rows)
