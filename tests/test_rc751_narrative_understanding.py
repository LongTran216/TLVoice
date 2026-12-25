from types import SimpleNamespace
import pytest
from vnvoice.story_scene_memory import focus_before, post_turn_anchor, scene_snapshots
from vnvoice.story_interaction import Turn
from vnvoice.story_unified import CharacterIndex
A,B='Tần Dịch','Tiểu Hi'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B)},include_anchors=False)

@pytest.mark.parametrize('op,cl',[('“','”'),('「','」'),('『','』'),('«','»'),('"','"')])
def test_quoted_scene_marker_does_not_reset(op,cl):
    narrative=f'{op}Sáng hôm sau.{cl}'
    rows=[SimpleNamespace(kind='dialogue',text='“Chào.”'),SimpleNamespace(kind='narration',text=narrative),SimpleNamespace(kind='dialogue',text='“Vâng.”')]
    for i,row in enumerate(rows): row.start=i*100
    turns={0:Turn(0,A,B,(),(),False),2:Turn(2,None,None,(),(),False)}
    before,after=scene_snapshots(rows,IDX,turns=turns)
    assert after.scene==before.scene
    assert after.active==before.active==(A,B) or after.active==before.active==tuple(sorted((A,B)))
    assert rows[1].text==narrative
    rows[1].text='Sáng hôm sau.'
    before,after=scene_snapshots(rows,IDX,turns=turns)
    assert after.scene==before.scene+1 and not after.active

def test_focus_does_not_use_quoted_action():
    assert focus_before(f'“Ví dụ. {A} nhíu mày',IDX).actor is None
    assert focus_before(f'“Sáng hôm sau.”. {B} nhíu mày.',IDX).actor==B
    assert focus_before(f'{A} nhíu mày.',IDX).actor==A

def test_post_tag_never_crosses_quoted_material():
    assert post_turn_anchor(f'“{A} nói.”',IDX) is None
    assert post_turn_anchor(f'{A} nói.',IDX)==A
