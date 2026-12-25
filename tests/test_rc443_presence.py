import pytest
from vnvoice.character_director import Segment
from vnvoice.story_scene_perspective import enrich_scene_perspective
from vnvoice.story_unified import CharacterIndex

def run(narration,quote='“Mình đã quên mất.”'):
    rows=[Segment(0,len(narration),narration,'narration','Người kể chuyện','rule','confirmed'),Segment(len(narration),len(narration)+len(quote),quote,'dialogue','Chưa xác định','unknown','pending')]
    facts=[]
    enrich_scene_perspective(rows,CharacterIndex(rows,{'tô vân':'Tô Vân','y lam':'Y Lam'},include_anchors=False),observer=facts.extend)
    return rows[-1],facts[-1]

def test_other_actor_departure_preserves_focus():
    r,f=run('Y Lam ngồi xuống. Tô Vân tỉnh dậy. Y Lam rời đi. Hắn chợt nhớ ra.')
    assert r.speaker=='Tô Vân' and r.review=='suggested'
    assert f.observed==('Tô Vân',) and f.departed==('Y Lam',)
    assert 'Y Lam' not in f.mentioned_only

@pytest.mark.parametrize('tail',['Y Lam quay trở lại. Tô Vân chợt nhớ ra.','Tô Vân rời đi. Hắn chợt nhớ ra.','Y Lam sẽ rời đi. Hắn chợt nhớ ra.','Y Lam rời đi. Y Lam chợt nhớ ra.','Y Lam rời đi. Một người bước vào. Hắn chợt nhớ ra.'])
def test_uncertainty(tail):
    r,f=run('Y Lam ngồi xuống. Tô Vân tỉnh dậy. '+tail)
    assert r.speaker=='Chưa xác định'

def test_departed_reference_not_presence():
    r,f=run('Y Lam ngồi xuống. Tô Vân tỉnh dậy. Y Lam rời đi. Hắn chợt nhớ ra.','“Mình đang ở phòng của Y Lam.”')
    assert r.speaker=='Tô Vân' and f.departed==('Y Lam',) and f.observed==('Tô Vân',)

def test_scene_reset():
    r,f=run('Y Lam ngồi xuống. Tô Vân tỉnh dậy. Y Lam rời đi.\n***\nTô Vân tỉnh dậy. Hắn chợt nhớ ra.')
    assert f.departed==()
