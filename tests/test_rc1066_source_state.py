import pytest
from vnvoice.story_source_ownership import state_witness, finite_witness, resolve, extended, unopposed
from vnvoice.story_unified import CharacterIndex
from test_rc1066_cognitive_scene import build
N={'An Nhiên','Bạch Vân'}

@pytest.mark.parametrize('text,actor',[
 ('An Nhiên đứng trên lôi đài, ánh mắt sáng rực. Hắn nói lớn:', 'An Nhiên'),
 ('Sắc mặt An Nhiên kinh ngạc, lập tức nghĩ đến cảnh tượng ở phía sau núi. Hắn mấp máy môi, trong lòng hỏi:', 'An Nhiên'),
 ('Hai chân Bạch Vân bị ép lún vào trong đất bùn, sắc mặt đỏ bừng. Hắn lần nữa gào thét một tiếng:', 'Bạch Vân'),
 ('An Nhiên gật đầu. Hắn đứng dậy. Hắn nói:', 'An Nhiên'),
 ('An Nhiên đứng dậy. Bạch Vân gật đầu. Hắn nói:', 'Bạch Vân'),
 ('An Nhiên đứng dậy.\nHắn nói:', 'An Nhiên'),
])
def test_state_witness(text,actor):
    w=state_witness(text,13,N);assert w and w.actor==actor
    assert text[w.start-13:w.end-13]==w.quote

@pytest.mark.parametrize('text',[
 'An Nhiên gật đầu.\n\nHắn nói:',
 'An Nhiên gật đầu. Chương 22. Hắn nói:',
 'An Nhiên gật đầu. Ở nơi khác. Hắn nói:',
 'An Nhiên gật đầu. Một người bước vào. Hắn nói:',
 'An Nhiên nhìn Bạch Vân. Hắn nói:',
 'An Nhiên gật đầu. Hắn nhìn Bạch Vân nói:',
 'An Nhiên gật đầu. Hắn nhìn Bạch Vân lạnh lùng nói:',
 'An Nhiên gật đầu. Hắn nghe Bạch Vân nói:',
 'An Nhiên gật đầu. Hắn định nói:',
 'An Nhiên gật đầu. Hắn nhìn Bạch Vân, cô gái nói:',
 'Nếu An Nhiên gật đầu. Hắn nói:',
 'An Nhiên gật đầu! Hắn nói:',
 'An Nhiên gật đầu. Hắn nhìn Bạch Vân, Bạch Vân nói:',
 'An Nhiên gật đầu. Hắn nhìn Bạch Vân trừng mắt, nói:',
 'An Nhiên gật đầu. Hắn vừa nhìn cô gái. Hắn nói:',
])
def test_abstain_on_uncertain_subject(text):assert state_witness(text,0,N) is None

@pytest.mark.parametrize('text',[
 'Phó tổng quản Bạch Vân đứng dậy, đi đến trước, nói:',
 'Bạch Vân ngón trỏ nhẹ nhàng vuốt nhẹ sống mũi An Nhiên, ôn nhu nói:',
 'Bạch Vân túm lấy An Nhiên, sau đó đẩy An Nhiên ra, quát:',
])
def test_named_finite(text):
    w=finite_witness(text,11,N);assert w and w.actor=='Bạch Vân' and w.quote==text

@pytest.mark.parametrize('text',[
 'Phó tổng quản chưa rõ tên nói:',
 'Phó tổng quản Bạch Vân nghe An Nhiên nói:',
 'Bạch Vân nhìn An Nhiên nói:',
 'Bạch Vân nhìn An Nhiên lạnh lùng nói:',
 'Bạch Vân túm lấy An Nhiên, An Nhiên quát:',
 'Nếu Bạch Vân đứng dậy, nói:',
])
def test_finite_unsafe(text):assert finite_witness(text,0,N) is None


def fixture(after='\n'):
    r=build([('narration','Bạch Vân đứng trên lôi đài, ánh mắt sáng rực. Hắn nói lớn:'),('dialogue','“Đi.”'),('narration',after)])
    return r,CharacterIndex(r,{'bạch vân':'Bạch Vân','an nhiên':'An Nhiên'},include_anchors=False)


def test_resolve_and_audit():
    r,idx=fixture();source=''.join(x.text for x in r);f=resolve(r,idx)
    assert r[1].speaker=='Bạch Vân' and r[1].method=='context-source-state' and r[1].review=='suggested'
    assert source[f[1].start:f[1].end]==f[1].quote
    assert extended(r,idx)[1][1]==f[1]
    assert 1 not in unopposed(r,idx) # weak evidence must not veto independent AI


def test_conflict_and_manual():
    r,idx=fixture(' An Nhiên nói.');resolve(r,idx);assert r[1].speaker!='Bạch Vân'
    r,idx=fixture();r[1].speaker='An Nhiên';r[1].method='manual';r[1].review='confirmed';resolve(r,idx);assert r[1].speaker=='An Nhiên'
