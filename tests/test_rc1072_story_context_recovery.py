from test_rc1066_author_continuity import rows
from vnvoice.story_scene_ai import narrative_context, recover_ownership_context, local_ownership_scope


def test_contiguous_recovery():
    r=rows('La Thiên nói: ','“Đi thôi.”','“Nhanh lên.”')
    c=narrative_context(r,2,3,[2],0)
    assert not local_ownership_scope(r,c,[2])[2]
    out=recover_ownership_context(r,c,[2],2000)
    assert local_ownership_scope(r,out,[2])[2]==[0]
    assert [e['id'] for e in out]==[0,1,2]
    assert all(e['text']==r[e['id']].text for e in out)


def test_budget_and_missing_evidence():
    r=rows('La Thiên nói: ','“Đi thôi.”','“Nhanh lên.”')
    c=narrative_context(r,2,3,[2],0)
    assert recover_ownership_context(r,c,[2],len(r[2].text))==c
    r=rows('“Đi thôi.”','“Nhanh lên.”')
    c=narrative_context(r,1,2,[1],0)
    assert recover_ownership_context(r,c,[1],2000)==c


def test_scene_boundary():
    r=rows('La Thiên nói: ','“Đi thôi.”','\nChương 2\n','“Nhanh lên.”')
    c=narrative_context(r,3,4,[3],0)
    assert recover_ownership_context(r,c,[3],2000)==c
