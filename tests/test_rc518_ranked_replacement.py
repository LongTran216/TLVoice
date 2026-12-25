from vnvoice.recall_verifier import select_pending, confirm_pending
from vnvoice.unified_verification import VerificationDirector
from vnvoice.inference_director import InferenceDirector
from test_rc513_actionable_recall import row
from test_rc121_coverage import pcm
from test_rc123_recall_verifier import Verifier


def run(pcm, spans, *, invalid=False, limit=2):
    p=[(0,1,[[row(.1,.4)]]), (0,1.1,[[row(.2,.5)]]) if not invalid else (3,4,[[row(3.1,3.4)] ]), (1,2,[[row(1.1,1.4)]]),(2,3,[[row(2.1,2.4)]])]
    d=VerificationDirector(60,True); d.limit=4
    r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=a,end=b) for a,b,_ in p])
    chosen,spare=select_pending(p,[],d,r)
    r['independent_budget_deferred']=len(spare)
    inf=InferenceDirector(60); inf.report['call_limit']=limit
    out=confirm_pending([],chosen,pcm,Verifier('你好'),r,inference=inf,adaptive=True,verification=d,deferred=spare,speech_spans=spans)
    return out,d,r,inf


def test_replacement_prefers_existing_speech_evidence(pcm):
    out,d,r,inf=run(pcm,[(32000,48000)])
    assert [s.start for s in out]==[.1,2.1]
    assert r['independent_replacement_acoustic_ranked'] and r['independent_replacements']==1
    assert d.report['reserved_regions']==2 and d.report['reserved_seconds']==2
    assert inf.report['calls']==2


def test_no_evidence_keeps_source_order(pcm):
    out,d,r,inf=run(pcm,[])
    assert [s.start for s in out]==[.1,1.1]


def test_out_of_bounds_unused_reservation_recycled(pcm):
    out,d,r,inf=run(pcm,[(32000,48000)],invalid=True)
    assert [s.start for s in out]==[.1,2.1]
    assert r['independent_unused_reservations']==1 and inf.report['calls']==2


def test_actual_cap_still_applies(pcm):
    out,d,r,inf=run(pcm,[(32000,48000)],limit=1)
    assert len(out)==1 and inf.report['calls']==1
    assert r['independent_inference_deferred']==1
