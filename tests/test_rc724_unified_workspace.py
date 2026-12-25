from vnvoice.subtitle_completion import workspace_actions, completion_commands
from vnvoice.subtitle_quality_gate import resolution


def test_translated_dialogue_filters_lexical_automation():
    keys = ('full','deep','pipeline','mixed_auto','mixed_continue','timing','recover','mixed_review','mixed_cancel','audit','export')
    actions, notes = workspace_actions([(k,k,'') for k in keys], 'dialogue','small','zh',translated=True)
    assert [a[0] for a in actions] == list(keys[5:])
    assert len(notes)==1


def test_pending_review_is_recommended_if_continuation_unavailable():
    gate={'ready':False,'issues':[('mixed_continue','pending'),('recover','gap')]}
    actions=[(k,k,'') for k in ('mixed_review','mixed_cancel','recover','export')]
    key, reason=resolution(gate,actions,('recover','gap'),{'gaps':[(0,100)]},None,{},None)
    assert key=='mixed_review'
    assert 'cấu hình' in reason
    primary, export, groups=completion_commands(actions,key)
    assert primary[0]=='mixed_review' and export[0]=='export'
    assert sum(a[0]=='mixed_cancel' for _,items in groups for a in items)==1


def test_unavailable_continuation_does_not_autocancel_or_export():
    gate={'ready':False,'issues':[('mixed_continue','pending')]}
    assert resolution(gate,[('mixed_cancel','',''),('export','','')],(None,''),{},None,{},None)[0] is None
