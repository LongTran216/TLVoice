from test_rc1066_narrative_v2 import run, fixture
from test_rc1066_author_continuity import rows


def test_empty_scope_skips_both_calls():
    r=rows('“Đi thôi.”','“Được.”')
    def empty(*a,**kw):return {'results':[]}
    old,a=run(r,empty)
    new,b=run(r,empty,skip_empty_verification=True)
    assert a['calls']==2 and b['calls']==0
    assert new==old and b['completed_targets']==a['completed_targets']
    assert b['groups_skipped_no_ownership']==1
    assert b['targets_skipped_no_ownership']==2


def test_ownership_preserves_two_pass():
    old,a=run(fixture())
    new,b=run(fixture(),skip_empty_verification=True)
    assert new==old and a['calls']==b['calls']==2
    assert b['groups_skipped_no_ownership']==0
