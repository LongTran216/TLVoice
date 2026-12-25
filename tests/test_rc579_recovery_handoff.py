from test_rc149_pipeline_recovery import make_pcm, run
from test_rc121_coverage import Model, row
from vnvoice.inference_director import InferenceDirector
from vnvoice.recovery_cost import RecoveryCost


def test_first_pass_budget_denial_preserves_discovery(tmp_path):
    pcm = make_pcm(tmp_path, 60)
    inf = InferenceDirector(60, high_recall=True)
    inf.report['call_limit'] = 1
    pending = []
    model = Model([''])
    out, report = run(model, pcm, [], [(16000,32000),(48000,64000)], 60,
                      high_recall=True, adaptive_gaps=True, inference=inf, pending=pending)
    assert not out and model.calls == 1
    assert pending == [(1.,2.,[]),(3.,4.,[])]
    assert report['budget_gap_handoffs'] == 2
    assert all(x['reason']=='inference_budget' for x in report['unresolved'])


def test_local_prediction_handoff_does_not_spend_shared_budget(tmp_path, monkeypatch):
    pcm = make_pcm(tmp_path, 60)
    inf = InferenceDirector(60, high_recall=True)
    monkeypatch.setattr(RecoveryCost, 'lower_estimate', lambda *args: 10000.)
    pending = []
    model = Model([])
    out, report = run(model, pcm, [], [(16000,32000)], 60,
                      high_recall=True, adaptive_gaps=True, inference=inf, pending=pending)
    assert not out and model.calls == inf.report['calls'] == 0
    assert pending == [(1.,2.,[])]
    assert report['budget_gap_handoffs'] == 1


def test_existing_row_not_sent_as_discovery(tmp_path, monkeypatch):
    pcm = make_pcm(tmp_path, 60)
    monkeypatch.setattr(RecoveryCost, 'lower_estimate', lambda *args: 10000.)
    pending = []
    old = [row(1,2,'原文',-1.4)]
    out, report = run(Model([]), pcm, old, [(16000,32000)], 60,
                      high_recall=True, adaptive_gaps=True, pending=pending)
    assert out == old and not pending
    assert report['unresolved'][0]['kind'] == 'row'


def test_independent_discovery_after_local_denial(tmp_path, monkeypatch):
    from vnvoice.recall_verifier import select_pending, confirm_pending
    from vnvoice.unified_verification import VerificationDirector
    from test_rc123_recall_verifier import Verifier
    pcm = make_pcm(tmp_path, 60)
    inf = InferenceDirector(60, high_recall=True)
    monkeypatch.setattr(RecoveryCost, 'lower_estimate', lambda *args: 10000.)
    pending = []
    out, report = run(Model([]), pcm, [], [(16000,32000)], 60,
                      high_recall=True, adaptive_gaps=True, inference=inf, pending=pending)
    chosen, _ = select_pending(pending, out, VerificationDirector(60,True), report)
    report.update(independent_checked=0, independent_recovered=0)
    out = confirm_pending(out, chosen, pcm, Verifier('你好'), report, inference=inf)
    assert not out and inf.report['calls']==1
    assert report['independent_only']==1
    assert {'inference_budget','independent_only_no_verified_timecode'} <= {r['reason'] for r in report['unresolved']}
