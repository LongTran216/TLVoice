from types import SimpleNamespace
from vnvoice.subtitle_quality_gate import mixed_resolution, resolution

def mixed(groups, proposals=(), batches=(), cursor=0, retry=None):
    return SimpleNamespace(groups=groups, proposals=lambda: proposals, recovery_batches=batches,
                           recovery_cursor=cursor, recovery_retry_start=retry)

def test_incomplete_session_before_review():
    assert mixed_resolution(mixed({'addition': []}, [1]))[0]=='mixed_continue'
    assert mixed_resolution(mixed(dict.fromkeys(('addition','content','timing')), [1], [1,2], 1, 1))[0]=='mixed_continue'

def test_finished_session():
    groups=dict.fromkeys(('addition','content','timing'))
    assert mixed_resolution(mixed(groups))[0]=='mixed_cancel'
    assert mixed_resolution(mixed(groups,[1]))[0]=='mixed_review'
    assert mixed_resolution(mixed(groups,[],[1],1,None))[0]=='mixed_continue'

def choose(issues, keys, status, timing=None, plan=None, fallback=('export','')):
    return resolution({'ready':False,'issues':issues},[(k,'','') for k in keys],fallback,status,timing,plan or {},None)[0]

def test_targeted_recovery():
    assert choose([('recover','gap')],['recover','mixed_auto'],{'gaps':[(1,2)]})=='mixed_auto'
    assert choose([('recover','gap')],['recover','mixed_auto','timing'],{'gaps':[(1,2)]},fallback=('timing','edge'))=='timing'
    assert choose([],['recover','mixed_auto'],{'gaps':None})=='recover'

def test_no_repeat_or_export_fallback():
    assert choose([('timing','unsupported')],['timing','audit','export'],{'gaps':[]},{'unchanged':1})=='audit'
    assert choose([('deep','missing')],['deep','audit','timing'],{'gaps':[]},{'unchanged':1},{'regions':[1]})=='deep'
    assert choose([('audit','missing')],['export'],{'gaps':[]},{'unchanged':1}) is None

def test_finished_empty_session_precedes_new_inference():
    assert choose([('mixed_cancel','done'),('recover','gap')],['mixed_cancel','recover'],{'gaps':[(1,2)]})=='mixed_cancel'
