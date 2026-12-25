import pytest
from vnvoice.character_director import parse_story, Segment
from vnvoice.story_scene_perspective import enrich_scene_perspective
from vnvoice.story_unified import CharacterIndex

TEXT='Bắt đầu thức tỉnh lôi thần thánh thể\nTrong sương phòng.\n“Ừm...”\nTô Vân ngồi bật dậy từ trên giường. Cơn choáng váng vẫn còn vương lại khiến hắn phải đưa tay xoa đầu.\nMàn lụa hồng, thảm lót sàn màu trắng.\n“Đây là đâu?”\nCảnh tượng trong căn phòng khiến ánh mắt hắn thoáng vẻ hoang mang.\nNhưng rất nhanh, như sực nhớ ra điều gì, hắn bất giác vỗ trán một cái.\n“Mình vậy mà lại ngủ quên trong phòng của Y Lam...”'

def test_screenshot_reconstruction():
    for names in ((),('Tô Vân','Y Lam')):
        rows=parse_story(TEXT,known_names=names)
        assert ''.join(r.text for r in rows)==TEXT
        assert [r.speaker for r in rows if r.kind=='dialogue']==['Tô Vân']*3
        assert all(r.review=='suggested' for r in rows if r.kind=='dialogue')

@pytest.mark.parametrize('middle',['Y Lam ngồi xuống. Hắn chợt nhớ ra.','Một người bước vào. Hắn chợt nhớ ra.','Nàng chợt nhớ ra.','Ở một nơi khác, hắn chợt nhớ ra.','Hắn tưởng tượng mình đã nhận ra.'])
def test_abstain(middle):
    texts=['Tô Vân ngồi bật dậy từ trên giường. Hắn đưa tay xoa đầu. '+middle,'“Mình đã quên mất.”']
    rows=[Segment(0,len(texts[0]),texts[0],'narration','Người kể chuyện','rule','confirmed'),Segment(len(texts[0]),sum(map(len,texts)),texts[1],'dialogue','Chưa xác định','unknown','pending')]
    idx=CharacterIndex(rows,{'tô vân':'Tô Vân','y lam':'Y Lam'},include_anchors=False)
    enrich_scene_perspective(rows,idx)
    assert rows[-1].speaker=='Chưa xác định'

def test_manual_unchanged():
    rows=parse_story(TEXT,known_names=['Tô Vân','Y Lam']); r=rows[-1];r.speaker='Y Lam';r.method='manual';r.review='confirmed'
    enrich_scene_perspective(rows,CharacterIndex(rows,{'tô vân':'Tô Vân','y lam':'Y Lam'},include_anchors=False))
    assert (r.speaker,r.method,r.review)==('Y Lam','manual','confirmed')

def test_observer_separates_mention_from_presence():
    facts=[]
    parse_story(TEXT,known_names=['Tô Vân','Y Lam'],perspective_observer=facts.extend)
    assert facts[-1].focus=='Tô Vân'
    assert facts[-1].observed==('Tô Vân',)
    assert facts[-1].mentioned_only==('Y Lam',)
    assert facts[-1].proposal=='Tô Vân'


def test_unregistered_other_actor():
    text='Tô Vân ngồi bật dậy từ trên giường. Lý Minh ngồi xuống. Hắn chợt nhớ ra.\n“Ta đã quên mất.”'
    rows=[Segment(0,text.index('“'),text[:text.index('“')],'narration','Người kể chuyện','rule','confirmed'),Segment(text.index('“'),len(text),text[text.index('“'):],'dialogue','Chưa xác định','unknown','pending')]
    enrich_scene_perspective(rows,CharacterIndex(rows,{},include_anchors=False))
    assert rows[-1].speaker=='Chưa xác định'

def test_positive_solitude_after_ambiguous_scene():
    text='Một người bước vào.\n“Chuyện gì vậy?”\nTô Vân đang ở một mình trong căn phòng. Hắn chợt nhớ ra.\n“Mình đã quên mất.”'
    rows=parse_story(text,known_names=['Tô Vân'])
    assert rows[-1].speaker=='Tô Vân'
    assert rows[-1].review=='suggested'

def test_presence_not_assumed_after_another_actor():
    text='Y Lam ngồi xuống. Tô Vân tỉnh dậy. Hắn chợt nhớ ra.\n“Mình đã quên mất.”'
    rows=[Segment(0,text.index('“'),text[:text.index('“')],'narration','Người kể chuyện','rule','confirmed'),Segment(text.index('“'),len(text),text[text.index('“'):],'dialogue','Chưa xác định','unknown','pending')]
    enrich_scene_perspective(rows,CharacterIndex(rows,{'tô vân':'Tô Vân','y lam':'Y Lam'},include_anchors=False))
    assert rows[-1].speaker=='Chưa xác định'
