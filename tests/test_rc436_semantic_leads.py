import pytest
from vnvoice.story_clause import before_roles
from vnvoice.story_unified import CharacterIndex
from vnvoice.character_director import parse_story
IDX=CharacterIndex([],{'tần dịch':'Tần Dịch','tần minh':'Tần Minh'},include_anchors=False)
@pytest.mark.parametrize('tag',['Tần Dịch dừng bước xoay người lại:', 'Tần Dịch mang theo nụ cười giả tạo:', 'Tần Dịch cười quỷ dị:', 'Tần Dịch hít vào một ngụm khí lạnh:', 'Không đợi nàng nói xong, Tần Dịch gật đầu:'])
def test_direct(tag):
    assert before_roles(tag,IDX).speaker=='Tần Dịch'
    text=tag+' “Ta hiểu rồi.”'
    rows=parse_story(text,known_names=['Tần Dịch','Tần Minh'])
    assert ''.join(r.text for r in rows)==text
    assert next(r for r in rows if r.kind=='dialogue').speaker=='Tần Dịch'
@pytest.mark.parametrize('tag',['Tần Dịch định cười quỷ dị:', 'Tần Dịch không hít vào một ngụm khí lạnh:', 'Tần Dịch nhìn Tần Minh cười quỷ dị:', 'Không đợi nàng nói xong, Tần Dịch nhìn Tần Minh:'])
def test_reject(tag): assert before_roles(tag,IDX) is None
