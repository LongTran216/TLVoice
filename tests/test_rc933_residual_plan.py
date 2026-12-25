from vnvoice.recovery_region_state import summarize_residual, plan_residual
from test_rc928_raw_padding import source, run, Model, DecodeBudget


def test_disjoint_actions_and_priority():
    state=summarize_residual([(0,1000)], {'pcm_zero':[(0,200)], 'primary_budget_deferred':[(0,400)], 'raw_equivalent':[(400,600)], 'raw_budget_deferred':[(400,800)], 'decode_observed':[(800,1000)]})
    plan=plan_residual(state)
    assert plan['duration_by_action_ms']=={'inspect_source':200,'resume_primary':200,'different_strategy':200,'resume_raw':200,'review_alternative':200}
    assert plan['total_ms']==state['total_ms']==1000


def test_short_and_unknown_and_empty():
    plan=plan_residual(summarize_residual([(0,50),(100,300)],{}))
    assert plan['duration_by_action_ms']=={'review_boundary':50,'inspect_unclassified':200}
    assert plan_residual(summarize_residual([],{}))['disposition']=='target_coverage_complete'


def test_integrated_budget(tmp_path):
    p=source(tmp_path/'a.wav');m=Model([])
    out=run(p,m,[(1000,1500)],DecodeBudget(0,0),tmp_path/'cp')
    assert not m.calls
    assert out.deep_report['residual_plan']['duration_by_action_ms']=={'resume_primary':500}
