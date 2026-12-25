from test_rc556_partial_coverage import Engine
from test_rc149_pipeline_recovery import make_pcm, run
from test_rc121_coverage import row
from vnvoice.inference_director import InferenceDirector


def test_confirmed_row_survives_other_text_conflict(tmp_path):
    p=make_pcm(tmp_path,60)
    m=Engine([[row(0,1,'甲'),row(1,2,'乙')],[row(0,1,'甲'),row(1,2,'丙')],
              [row(0,1,'乙')],[row(0,1,'乙')]])
    out,r=run(m,p,[],[(16000,48000)],60,high_recall=True,adaptive_gaps=True)
    assert [(s.start,s.end,s.text) for s in out]==[(1,2,'甲'),(2,3,'乙')]
    assert r['partial_agreement_rows']==1 and r['partial_gap_followups']==1 and m.calls==4


def test_same_text_displaced_internal_row_not_inserted(tmp_path):
    p=make_pcm(tmp_path,60); inf=InferenceDirector(60,high_recall=True); inf.report['call_limit']=2
    m=Engine([[row(0,1,'甲'),row(1,2,'乙'),row(4,5,'丙')],
              [row(0,1,'甲'),row(2.5,3.5,'乙'),row(4,5,'丙')]])
    out,r=run(m,p,[],[(16000,96000)],60,high_recall=True,adaptive_gaps=True,inference=inf)
    assert [s.text for s in out]==['甲','丙'] and r['internal_timing_conflicts']==1
    assert r['partial_agreement_rows']==2 and m.calls==2
    assert r['unresolved'][0]['reason']=='inference_budget'


def test_different_segmentation_full_coverage_accepted(tmp_path):
    p=make_pcm(tmp_path,60)
    m=Engine([[row(0,1,'甲'),row(1,2,'乙')],[row(0,2,'甲乙')]])
    out,r=run(m,p,[],[(16000,48000)],60,high_recall=True,adaptive_gaps=True)
    assert len(out)==2 and m.calls==2 and r['internal_timing_conflicts']==0


def test_overlapping_conflicting_confirmation_veto(tmp_path):
    p=make_pcm(tmp_path,60)
    m=Engine([[row(0,1,'甲')],[row(0,.8,'甲'),row(.8,1,'乙')]])
    out,r=run(m,p,[],[(16000,32000)],60,high_recall=True,adaptive_gaps=True)
    assert not out and r['partial_agreement_rows']==0


def test_internal_boundary_disagreement_with_equal_total_coverage(tmp_path):
    p=make_pcm(tmp_path,60); inf=InferenceDirector(60,high_recall=True); inf.report['call_limit']=2
    m=Engine([[row(0,1,'甲'),row(1,3,'乙')],[row(0,2,'甲'),row(2,3,'乙')]])
    out,r=run(m,p,[],[(16000,64000)],60,high_recall=True,adaptive_gaps=True,inference=inf)
    assert not out and r['internal_timing_conflicts']==1


def test_short_disputed_residual_reported_without_extra_retry(tmp_path):
    p=make_pcm(tmp_path,60); pending=[]
    m=Engine([[row(0,1,'甲'),row(1,1.5,'乙')],[row(0,1,'甲'),row(1,1.5,'丙')]])
    out,r=run(m,p,[],[(16000,40000)],60,high_recall=True,adaptive_gaps=True,pending=pending)
    assert len(out)==1 and m.calls==2
    assert r['unresolved']==[dict(start=2.,end=2.5,reason='partial_agreement_conflict')]
    assert pending==[(2.,2.5,[])]
