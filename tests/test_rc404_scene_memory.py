from vnvoice.story_scene_memory import scene_snapshots, focus_before, post_turn_anchor
from vnvoice.story_unified import CharacterIndex
from vnvoice.character_director import parse_story
A,B,C='Trương Phàm','Vương Tuệ','Dương Linh'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B,C)},include_anchors=False)
def run(s):
    out=[];rows=parse_story(s,known_names=[A,B,C],scene_observer=out.append)
    assert ''.join(r.text for r in rows)==s
    return rows,out[0]
def test_mentions_not_active():
    _,ss=run(f'{A} hỏi {B}: “{C} đã về chưa?”\n“Vâng.”')
    assert ss[0].speaker==A and ss[0].recipient==B
    assert ss[0].active==tuple(sorted((A,B))) and ss[0].mentioned_only==(C,)
    assert ss[1].active==ss[0].active and ss[1].speaker is None

def test_reset():
    _,ss=run(f'{A} hỏi {B}: “{C} đã về chưa?”\n***\n“Vâng.”')
    assert ss[1].scene>ss[0].scene and not ss[1].active and not ss[1].mentioned_only

def test_focus_chain():
    assert focus_before(f'{A} nhíu mày. Hắn thở dài. Hắn lắc đầu.',IDX).actor==A
    assert focus_before(f'{A} nhíu mày. {B} thở dài.',IDX).actor==B
    assert focus_before(f'{A} nhíu mày. Người khác bước tới.',IDX).actor is None
    assert focus_before(f'{A} nhíu mày. Hắn thở dài. Cô lắc đầu.',IDX).actor is None

def test_tag_direction():
    _,ss=run(f'“Xin chào.”\n{A} nói.\n“Chào anh.”')
    assert ss[0].speaker==A and ss[1].speaker is None
    assert post_turn_anchor(f'\n{A} định nói.',IDX) is None
    assert post_turn_anchor(f'\n{A} nói:',IDX) is None

def test_expiration():
    _,ss=run(f'{A} hỏi {B}: “{C} đã về chưa?”'+ '\n“Vâng.”'*7)
    assert not ss[-1].active and not ss[-1].mentioned_only

def test_no_change_default():
    s=f'{A} hỏi {B}: “{C} đã về chưa?”\n“Vâng.”'
    rows,ss=run(s)
    assert rows==parse_story(s,known_names=[A,B,C])

def test_conflicting_edges():
    _,ss=run(f'{A} hỏi {B}: “Đã về chưa?”\n{C} nói.')
    assert ss[0].conflict and ss[0].speaker is None

def test_inferred_labels_do_not_feed_memory():
    rows,ss=run('“Xin chào.”\n“Chào anh.”')
    for row in rows:
        if row.kind=='dialogue':row.speaker=A;row.method='context-guess'
    assert scene_snapshots(rows,IDX)==ss
