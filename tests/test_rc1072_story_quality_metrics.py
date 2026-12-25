from test_rc1066_narrative_v2 import fixture, run, provider

def test_quality_scope_and_coverage():
    out,s=run(fixture(),selected_target_ids=[1])
    q=s['quality_control']
    assert q['scope']==1 and q['completed_coverage']==1 and q['agreement_rate']==1
    assert out[1].speaker=='Lưu Ngự'

def test_no_agreement_not_accuracy():
    out,s=run(fixture(),lambda *a,**kw:{'results':[]},skip_empty_verification=True)
    q=s['quality_control']
    assert q['agreement_rate']==0 and q['resolved_to_named']==0
    assert q['unresolved_before']==q['unresolved_after']

def test_duplicate_audit_preserved():
    def p(*a,**kw):
        x=provider(*a,**kw);x['results']+=x['results'][:1];return x
    out,s=run(fixture(),p)
    assert len(s['diagnostics'][0]['reader_raw'])==2
    assert s['diagnostics'][0]['reader']=='duplicate_target'
