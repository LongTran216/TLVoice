import pytest
from test_rc874_recovery_decision import Engine, audit, pcm
from test_rc121_coverage import row

@pytest.mark.parametrize('candidate,metric', [('你快走','contextual_insertion_routed'),('他走','contextual_conflict_routed')])
def test_selective_routes_supported_disagreement(tmp_path,candidate,metric):
    old=row(0,3,'你走',score=-1.2)
    m=Engine([[row(.1,2.9,candidate)],[row(.1,2.9,candidate)]])
    out,r=audit(pcm(tmp_path),m,[old],selective=True,contextual=True,priority_spans=[(0,48000)])
    assert out==[old] and m.calls==2 and r[metric]==1 and r['contextual_review_reused']==1
    if metric=='contextual_insertion_routed':
        assert r['possible_omissions'][0]['missing']==['快']
    else:
        assert r['uncertain_existing'][0]['reason']=='contextual_content_conflict'

@pytest.mark.parametrize('selective,spans', [(True,None),(True,[(0,1600)]),(False,[(0,48000)])])
def test_keep_fallback(tmp_path,selective,spans):
    old=row(0,3,'你走',score=-1.2)
    m=Engine([[row(.1,2.9,'你快走')],[row(.1,2.9,'你快走')],[row(0,3,'你走')]])
    out,r=audit(pcm(tmp_path),m,[old],selective=selective,contextual=True,priority_spans=spans)
    assert out==[old] and m.calls==3 and r['contextual_review_reused']==0

def test_conflicting_views_keep_fallback(tmp_path):
    old=row(0,3,'你走',score=-1.2)
    m=Engine([[row(.1,2.9,'你快走')],[row(.1,2.9,'你慢走')],[row(0,3,'你走')]])
    out,r=audit(pcm(tmp_path),m,[old],selective=True,contextual=True,priority_spans=[(0,48000)])
    assert out==[old] and m.calls==3 and r['contextual_review_reused']==0

def test_zero_pcm_overrides_vad(tmp_path):
    import wave
    path=tmp_path/'zero.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(b'\0\0'*48000)
    old=row(0,3,'你走',score=-1.2)
    m=Engine([])
    out,r=audit(path,m,[old],selective=True,contextual=True,priority_spans=[(0,48000)])
    assert out==[old] and m.calls==0 and r['contextual_review_reused']==0
    assert r['uncertain_existing'][0]['reason']=='exact_zero_pcm'

def test_diagnostics_numeric_only():
    from vnvoice.recognition_report import recognition_diagnostics
    r=recognition_diagnostics({'recall_audit':{'contextual_review_reused':3,'contextual_insertion_routed':2,'contextual_conflict_routed':1,'uncertain_existing':[{'candidate':'private'}]}})['recall_audit']
    assert r['contextual_review_reused']==3 and r['contextual_insertion_routed']==2 and r['contextual_conflict_routed']==1
    assert 'private' not in str(r)
