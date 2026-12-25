import pytest
from vnvoice.story_source_ownership import owner,unopposed,resolve
from vnvoice.story_unified import CharacterIndex
from vnvoice.story_narrative_v2 import validate
from test_rc1066_cognitive_scene import build

@pytest.mark.parametrize('clause,actor',[
 ('Mấy phút sau, hai mắt An Nhiên bỗng nhiên chấn động, lớn tiếng cười điên cuồng:','An Nhiên'),
 ('Không đợi hắn nói chuyện, ánh mắt Bạch Vân chợt lóe lên, tiến lên một bước, nói:','Bạch Vân'),
 ('Giọng An Nhiên có chút run rẩy, đồng tử tan rã, nói:','An Nhiên'),
 ('An Nhiên cũng đi đến, nặng nề quát:','An Nhiên'),
 ('An Nhiên lấy ra một chiếc túi đưa cho Bạch Vân, cười hì hì nói:','An Nhiên'),
 ('Nhìn bóng lưng Bạch Vân, ánh mắt An Nhiên biến đổi, lẩm bẩm:','An Nhiên'),
 ('An Nhiên nhìn Bạch Vân, An Nhiên gật đầu, nói:','An Nhiên'),
])
def test_explicit_main_actor(clause,actor):
    assert owner(clause,{'An Nhiên','Bạch Vân'})==actor

@pytest.mark.parametrize('clause',[
 'An Nhiên nghe Bạch Vân nói:',
 'An Nhiên nhìn Bạch Vân nói:',
 'An Nhiên nhìn Bạch Vân lạnh lùng nói:',
 'An Nhiên nhìn Bạch Vân, nàng nói:',
 'An Nhiên nhìn Bạch Vân, cô gái nói:',
 'An Nhiên đi tới, Bạch Vân nói:',
 'An Nhiên định trầm giọng nói:',
 'An Nhiên giả vờ cười nói:',
 'Nếu An Nhiên đi tới, Bạch Vân nói:',
 'An Nhiên nhìn Bạch Vân, không nói:',
 'An Nhiên nhìn Bạch Vân, giọng Bạch Vân run rẩy, nói:',
 'An Nhiên khiến Bạch Vân nói:',
 'An Nhiên nói',
 'An Nhiên nhìn Bạch Vân, \ufffc nói:',
])
def test_abstain_on_other_actor_or_unreal(clause):
    assert owner(clause,{'An Nhiên','Bạch Vân'}) is None


def fixture(after='\n'):
    r=build([('narration','Bạch Vân tới.\nAn Nhiên đứng đó.\nKhông đợi hắn nói chuyện, ánh mắt Bạch Vân chợt lóe lên, tiến lên một bước, nói:'),('dialogue','“Đi.”'),('narration',after)])
    return r,CharacterIndex(r,{},include_anchors=False)


def test_no_name_index_dependency_and_correction():
    r,index=fixture();r[1].speaker='An Nhiên';r[1].method='context-subject-tag';r[1].review='suggested'
    src=''.join(x.text for x in r);f=resolve(r,index)
    assert r[1].speaker=='Bạch Vân' and r[1].review=='suggested'
    assert src[f[1].start:f[1].end]==f[1].quote
    assert ''.join(x.text for x in r)==src


def test_manual_immutable():
    r,index=fixture();r[1].speaker='An Nhiên';r[1].method='manual';r[1].review='confirmed';resolve(r,index)
    assert r[1].speaker=='An Nhiên' and r[1].review=='confirmed'


def test_opposing_post_tag():
    r,index=fixture(' An Nhiên nói.');assert not unopposed(r,index)


def test_unindexed_embedded_speaker():
    assert owner('An Nhiên nhìn Bạch Vân lạnh lùng nói:',{'An Nhiên'}) is None


def test_new_witness_is_used_in_ai_validator():
    r,index=fixture();p=dict(context=[dict(id=0,kind='narration',type='narration',text=r[0].text)],targets=[1]);w=unopposed(r,index)
    # Cite an exact, complete narrative line containing both names where needed.
    a={'results':[dict(id=1,speaker='An Nhiên',evidence=[dict(id=0,quote='An Nhiên đứng đó.')])]}
    assert validate(a,p,r,'hash',source_owners=w)[1][1]=='source_owner_conflict'
    b={'results':[dict(id=1,speaker='Bạch Vân',evidence=[dict(id=0,quote=w[1].quote)])]}
    assert validate(b,p,r,'hash',source_owners=w)[0][1][0]=='Bạch Vân'
