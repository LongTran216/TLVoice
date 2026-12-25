import pytest
from vnvoice.story_source_ownership import pronoun_witness, extended, resolve, unopposed
from vnvoice.story_unified import CharacterIndex
from test_rc1066_cognitive_scene import build

N={'An Nhiên','Bạch Vân'}
@pytest.mark.parametrize('text,actor',[
 ('An Nhiên giật mình. Hắn lạnh lùng nói:', 'An Nhiên'),
 ('Ánh mắt Bạch Vân thay đổi, nàng giận dữ trừng An Nhiên, nói:', 'Bạch Vân'),
 ('Sắc mặt An Nhiên biến đổi. Hắn nói:', 'An Nhiên'),
])
def test_literal_pronoun_span(text,actor):
    w=pronoun_witness(text,20,N); assert w.actor==actor
    assert text[w.start-20:w.end-20]==w.quote

@pytest.mark.parametrize('text',[
 'An Nhiên giật mình vì người hầu chạy đến. Hắn nói:',
 'An Nhiên nhìn Bạch Vân. Hắn nói:',
 'An Nhiên giật mình.\nHắn nói:',
 'An Nhiên giật mình, người khác tới. Hắn nói:',
 'Nếu An Nhiên giật mình. Hắn nói:',
 'An Nhiên giật mình. Nàng nhìn Bạch Vân nói:',
 'An Nhiên giật mình. Hắn định nói:',
 'An Nhiên giật mình. Hắn nghe Bạch Vân nói:',
 'An Nhiên giật mình. Bạch Vân nói:',
 'An Nhiên giật mình. Hắn nhìn người khác, cô gái nói:',
])
def test_abstain(text):assert pronoun_witness(text,0,N) is None


def fixture(before='An Nhiên đứng đó. Bạch Vân tới. ',after=' Bạch Vân thu quạt lại, giận dữ trừng mắt quát.'):
    r=build([('narration',before),('dialogue','“Đi.”'),('narration',after)])
    return r,CharacterIndex(r,{},include_anchors=False)


def test_post_owner_and_exact_offsets():
    r,i=fixture();w=unopposed(r,i)[1];assert w.actor=='Bạch Vân'
    assert ''.join(x.text for x in r)[w.start:w.end]==w.quote
    resolve(r,i);assert r[1].speaker=='Bạch Vân'


def test_post_newline_not_attributed():
    r,i=fixture(after='\nBạch Vân thu quạt lại, giận dữ trừng mắt quát.');assert 1 not in unopposed(r,i)


def test_post_conflicting_pre():
    r,i=fixture(before='An Nhiên đứng đó. Bạch Vân tới. An Nhiên gật đầu, nói:');assert 1 not in unopposed(r,i)


def test_pronoun_is_not_hard_ai_veto():
    r,i=fixture(before='An Nhiên đứng đó. An Nhiên giật mình. Hắn nói:',after='\n');assert 1 not in unopposed(r,i)
    i=CharacterIndex(r,{'an nhiên':'An Nhiên'},include_anchors=False);resolve(r,i);assert r[1].speaker=='An Nhiên' and r[1].method=='context-source-pronoun'


def test_manual_not_changed():
    r,i=fixture();r[1].speaker='An Nhiên';r[1].review='confirmed';r[1].method='manual';resolve(r,i);assert r[1].speaker=='An Nhiên'
