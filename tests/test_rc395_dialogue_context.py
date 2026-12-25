from vnvoice.character_director import Segment
from vnvoice.story_dialogue_context import enrich_dialogue_context
import pytest

def pair(t,speaker='Chưa xác định',review='pending',method='unknown'):
    rows=[Segment(0,3,'“Ừ”','dialogue',speaker,method,review),Segment(3,3+len(t),t,'narration')]
    enrich_dialogue_context(rows,{'tiêu động trần':'Tiêu Động Trần','diệp tử thiến':'Diệp Tử Thiến'})
    return rows[0]

@pytest.mark.parametrize('tag',['\nTiêu Động Trần cung kính nói.','\nTiêu Động Trần vừa cười vừa nói, rồi đi.','\nTiêu Động Trần lẩm bẩm một câu.'])
def test_explicit_post(tag):
    assert pair(tag).speaker=='Tiêu Động Trần'

@pytest.mark.parametrize('tag',['\n\nTiêu Động Trần nói.','\nTiêu Động Trần không nói.','\nTiêu Động Trần gật đầu.','\nTiêu Động Trần nói:','\nTiêu Động Trần nhìn Diệp Tử Thiến nói.'])
def test_no_guess(tag):
    assert pair(tag).speaker=='Chưa xác định'

def test_conflict():
    assert pair(' Tiêu Động Trần nói.','Diệp Tử Thiến','suggested','rule').method=='conflict'

def test_manual():
    assert pair(' Tiêu Động Trần nói.','Diệp Tử Thiến','confirmed','manual').speaker=='Diệp Tử Thiến'

def test_adjacent_gap_union():
    from vnvoice.deep_gap_recovery import residual_windows
    assert residual_windows([(0,60),(60,150)],[],minimum=100)==[(0,150)]
