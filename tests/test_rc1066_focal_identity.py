import pytest
from vnvoice.story_narrative_resolution import resolve_focal_runs
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.story_dynamic_identity import inspect_identities
from vnvoice.story_scene_ai import scene_review
from test_rc1066_author_continuity import rows,A,B,KNOWN
from test_rc1066_provisional_overflow import anon_reply,run

def solve(r):return resolve_focal_runs(r,CharacterIndex(r,KNOWN,include_anchors=False))

def test_two_sided_cognitive_run():
    r=rows(f'{A} choáng váng. Hắn há hốc mồm.\n','“Chuyện gì thế này?”','\n','“Xuyên không ư?!”','\n','“Ta không thể tin được.”',f'\nMọi thứ xung quanh đối với {A} đều quá xa lạ.')
    before=[(x.start,x.end,x.text,x.subtype) for x in r]
    assert solve(r)=={1:A,3:A,5:A}
    assert [(x.start,x.end,x.text,x.subtype) for x in r]==before
    assert all(r[i].review=='suggested' for i in (1,3,5))

@pytest.mark.parametrize('left,middle,gap,right',[
    (f'{A} choáng váng.','“Ngươi nói gì?”','\n',f'{A} choáng váng.'),
    (f'{A} choáng váng.','“Ta biết.”','\n\n',f'{A} choáng váng.'),
    (f'{A} choáng váng.','“Ta biết.”','\n',f'{B} choáng váng.'),
    (f'{A} choáng váng. Một người bước vào.','“Ta biết.”','\n',f'{A} choáng váng.'),
    (f'{A} choáng váng. Bạch Vân bước tới.','“Ta biết.”','\n',f'{A} choáng váng.'),
    (f'{A} choáng váng.','“Ta biết.”','\n','Mọi người nhìn nhau.'),
    (f'{A} choáng váng.','“Vâng.”','\n',f'{A} choáng váng.'),
    (f'{A} choáng váng.','“Ta biết.”','\n',f'***\n{A} choáng váng.'),
    (f'{A} choáng váng. Hắn nhìn nàng.','“Ta biết.”','\n',f'{A} choáng váng.'),
])
def test_focal_run_veto(left,middle,gap,right):
    r=rows(left,'“Chuyện gì thế này?”',gap,middle,right)
    assert not solve(r)

def test_confirmed_competing_owner_blocks_run():
    r=rows(f'{A} choáng váng.','“Chuyện gì thế này?”','\n','“Ta không hiểu.”',f'{A} choáng váng.')
    r[3].speaker=B;r[3].review='confirmed';r[3].method='manual'
    assert not solve(r);assert r[3].speaker==B

@pytest.mark.parametrize('clause',[f'Cô gái trừng mắt nhìn {A}, nói: ',f'Cô gái liếc nhìn {A}, lẩm bẩm nói: ','Cô gái gật đầu, nói: '])
def test_descriptor_is_actor_not_named_object(clause):
    r=rows(clause,'“Đi đi.”')
    idx=CharacterIndex(r,KNOWN,include_anchors=False)
    hits=inspect_identities(r,idx)
    assert len(hits)==1 and hits[0].quote==clause.rstrip(' :')
    assert hits[0].label.startswith('Cô gái [')
    # Actual scene validation with a fake provider; name may be absent from
    # its independent index unless discovered in additional narrative.
    if A in clause:
        r=rows(f'{A} đứng dậy. {A} nhìn quanh.\n'+clause,'“Đi đi.”')
    out,stats=run(r,lambda e,m,p,**k:anon_reply(p))
    assert stats['anonymous_accepted']==1 and out[1].speaker.startswith('Cô gái [')

@pytest.mark.parametrize('clause',[f'Cô gái nghe {A} nói: ',f'Cô gái nhìn {A} nói: ',f'Cô gái nhìn {A}, {B} nói: ',f'Cô gái nhìn {A}, định nói: ',f'Cô gái nhìn {A}, nói với {B}: '])
def test_descriptor_not_invented_from_ambiguous_predicates(clause):
    r=rows(clause,'“Đi đi.”');assert not inspect_identities(r,CharacterIndex(r,KNOWN,include_anchors=False))


def test_grouping_keeps_small_run_even_if_previous_group_has_room_for_one():
    from vnvoice.story_scene_ai import scene_windows
    r=rows('Mọi người nghe.','“A.”','\nCó tiếng động.\n','“B.”','\nLa Thiên nhíu mày.\n','“C.”','\n','“D.”','\n','“E.”')
    w=list(scene_windows(r,max_chars=1000,max_targets=3))
    assert [t for a,b,t in w]==[[1,3],[5,7,9]]
    assert all(r[b-1].end-r[a].start<=1000 for a,b,t in w)


def test_large_run_split_and_preserve_each_target():
    from vnvoice.story_scene_ai import scene_windows
    r=rows('Nói.','“A.”','\n','“B.”','\n','“C.”','\n','“D.”','\n','“E.”','\n','“F.”')
    assert [t for a,b,t in scene_windows(r,max_chars=1000,max_targets=2)]==[[1,3],[5,7],[9,11]]


def test_grouping_excludes_protected_but_keeps_surrounding_quotes():
    from vnvoice.story_scene_ai import scene_windows
    r=rows('Nói.','“A.”','\n','“B.”','\n','“C.”')
    r[3].speaker=A;r[3].method='rule'
    assert [t for a,b,t in scene_windows(r,max_chars=1000,max_targets=2)]==[[1,5]]
