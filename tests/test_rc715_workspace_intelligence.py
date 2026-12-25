import pytest
from vnvoice.subtitle_completion import workspace_actions, completion_dashboard
from vnvoice.subtitle_quality_gate import resolution
KEYS=('mixed_auto','mixed_continue','mixed_start','mixed_review','mixed_cancel','pipeline','auto','recover','deep','full','timing','audit','export')
ACTIONS=[(k,k,'') for k in KEYS]
@pytest.mark.parametrize('model,lang,blocked', [('small','zh',set()),('sensevoice','zh',{'mixed_auto','mixed_continue','pipeline','auto','deep','full','timing'}),('small','auto',{'mixed_auto','mixed_continue','pipeline','deep','full'}),('small',' ',{'mixed_auto','mixed_continue','pipeline','deep','full'})])
def test_capability(model,lang,blocked):
    available,notes=workspace_actions(ACTIONS,'dialogue',model,lang)
    assert [a[0] for a in available]==[k for k in KEYS if k not in blocked]
    assert bool(notes)==bool(blocked)
    assert len(notes)==len(set(notes))
def test_translation_and_music():
    available,_=workspace_actions(ACTIONS,'music','small','zh',translated=True)
    assert set(KEYS)-{a[0] for a in available}=={'mixed_auto','mixed_continue','pipeline','auto','deep','full'}
def test_no_arbitrary_export_recommendation():
    status=completion_dashboard({'stage':'scan','gaps':None},{},{},{},{},None,[('export','export','')])
    assert status['recommended_action'] is None
def test_pending_session_not_bypassed():
    result=resolution({'ready':False,'issues':[('mixed_continue','pending'),('recover','gap')]},[('recover','',''),('mixed_cancel','','')],('recover','gap'),{'gaps':[(0,100)]},None,{},None)
    assert result[0] is None
