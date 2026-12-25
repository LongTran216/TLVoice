from vnvoice.recall_verifier import select_pending, _speech_priority
from vnvoice.unified_verification import VerificationDirector
from test_rc513_actionable_recall import row


def test_discovery_prefers_dense_existing_speech_evidence():
    p=[(i,i+1,[[row(i,i+1)]]) for i in range(4)]+[(i,i+1,[]) for i in range(4,8)]
    r={}; d=VerificationDirector(60,True)
    chosen,deferred=select_pending(p,[],d,r,speech_spans=[(6*16000,8*16000)])
    assert chosen==[p[i] for i in (0,1,6,2,3,7)]
    assert deferred==p[4:6] and d.report['reserved_regions']==6
    assert d.report['reserved_seconds']==6 and r['independent_discovery_with_speech_evidence']==2


def test_union_no_double_count_and_partial_coverage():
    rank=_speech_priority([(0,8000),(4000,12000),(32000,48000)],lambda:None)
    assert rank((0,1,[]))==(1,.75,-16000)
    assert rank((1,2,[]))==(0,0,0)
    assert rank((2,3,[]))==(1,1.,-16000)
    assert rank((.25,.5,[]))[1] < 1


def test_unknown_regions_not_excluded_and_stable():
    p=[(i,i+1,[]) for i in range(4)]
    assert select_pending(p,[],VerificationDirector(60,True),{},speech_spans=[])==(p,[])
    assert select_pending(p,[],VerificationDirector(60,True),{},speech_spans=[(48000,64000)])[0]==[p[3],*p[:3]]


def test_deep_mode_preserves_order():
    p=[(i,i+1,[]) for i in range(4)]
    assert select_pending(p,[],VerificationDirector(60,False),{},speech_spans=[(48000,64000)])==(p,[])


def test_short_fully_covered_region_preferred_to_long_equal_density():
    p=[(0,4,[]),(4,5,[]),(5,5.1,[])]
    chosen,_=select_pending(p,[],VerificationDirector(60,True),{},speech_spans=[(0,81600)])
    assert chosen==[p[1],p[0],p[2]]
