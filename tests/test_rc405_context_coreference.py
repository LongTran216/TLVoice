import pytest
from vnvoice.character_director import Segment,parse_story
from vnvoice.story_registry import DiscoveryFacts
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.story_context_coreference import collect,enrich_context_coreference
A,B='Tiêu Động Trần','Diệp Tử Thiến'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B)},include_anchors=False)
def rows(before,after,speaker=UNKNOWN,method='unknown',review='pending'):
    return [Segment(0,len(before),before,'narration'),Segment(len(before),len(before)+7,'“Được.”','dialogue',speaker,method,review),Segment(0,0,after,'narration')]
def test_discovery_rejects_operators():
    r=rows('Nếu Tiêu Động Trần nói.\nBị Tiêu Động Trần nhìn.\nNhưng Tiêu Động Trần hỏi.\nTiêu Động Trần nói.\nTiêu Động Trần hỏi.','')
    f=DiscoveryFacts.collect(r);assert f.counts=={A:2}
@pytest.mark.parametrize('before,after,direction',[(f'{A} gật đầu.\n','\nHắn nói.','after'),(f'{A} gật đầu.\nHắn khẽ nói: ','','before'),(f'Cơ thể {A} chấn động, hai mắt hắn đột nhiên mở ra.\n','\nHắn lẩm bẩm, trong mắt có niềm vui.','after')])
def test_candidate(before,after,direction):
    r=rows(before,after);f=collect(r,IDX);assert len(f)==1 and f[0].actor==A and f[0].direction==direction
    enrich_context_coreference(r,IDX);assert r[1].speaker==UNKNOWN
    enrich_context_coreference(r,IDX,experimental=True);assert r[1].speaker==A
@pytest.mark.parametrize('before,after',[(f'{B} nhìn {A}. {A} gật đầu.','Hắn nói.'),(f'{A} gật đầu.\n***\n','Hắn nói.'),(f'{A} gật đầu.','Hắn định nói.'),(f'{A} gật đầu.','Hắn nói:'),(f'{A} gật đầu. Hắn thở dài.','Nàng nói.'),(f'{A} gật đầu.','\n\nHắn nói.')])
def test_veto(before,after):assert not collect(rows(before,after),IDX)
@pytest.mark.parametrize('speaker,method,review',[(B,'manual','confirmed'),(B,'external-import','suggested'),(UNKNOWN,'conflict','pending'),(B,'rule','suggested')])
def test_protection(speaker,method,review):
    r=rows(f'{A} gật đầu.','Hắn nói.',speaker,method,review);enrich_context_coreference(r,IDX,experimental=True);assert (r[1].speaker,r[1].method,r[1].review)==(speaker,method,review)
def test_observer_no_mutation():
    s=f'{A} gật đầu.\n“Được.”\nHắn nói.';out=[]
    r=parse_story(s,known_names=[A,B],coreference_observer=out.append);assert r==parse_story(s,known_names=[A,B]);assert ''.join(x.text for x in r)==s;assert len(out[0])==1
