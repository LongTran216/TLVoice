from vnvoice.character_director import Segment, parse_story
from vnvoice.story_narrative_resolution import resolve
from vnvoice.story_unified import CharacterIndex
from threading import Event
import pytest

def rows(left, right='', method='unknown', review='pending', speaker='Chưa xác định'):
    q='“Đi thôi.”'
    return [Segment(0,len(left),left,'narration','Người kể chuyện','rule','confirmed','narration'),Segment(len(left),len(left)+len(q),q,'dialogue',speaker,method,review,'dialogue'),Segment(len(left)+len(q),len(left)+len(q)+len(right),right,'narration','Người kể chuyện','rule','confirmed','narration')]

def run(r, cancel=None):
    return resolve(r,CharacterIndex(r,{'la thiên':'La Thiên','la lâm':'La Lâm'},include_anchors=False),cancel)

@pytest.mark.parametrize('left,right',[('La Thiên đứng dậy. Hắn thầm trả lời: ',''),('', ' La Thiên lo lắng nhắc nhở.'),('La Thiên gấp gáp hô: ','')])
def test_direct(left,right):
    r=rows(left,right); before=[(x.start,x.end,x.text) for x in r]; assert run(r)=={1:'La Thiên'}; assert r[1].review=='suggested'; assert [(x.start,x.end,x.text) for x in r]==before

@pytest.mark.parametrize('left,right',[('La Thiên muốn nói: ',''),('La Thiên nhìn La Lâm. Hắn nói: ',''),('', '\nLa Thiên nói.'),('La Thiên nói: ',' La Lâm đáp.'),('La Thiên nói: ',' La Thiên nói: “Khác.”')])
def test_guards(left,right):
    r=rows(left,right); out=run(r)
    if left=='La Thiên nói: ' and right.startswith(' La Thiên'): assert out=={1:'La Thiên'}
    else: assert not out

def test_confirmed_conflict_and_cancel():
    for method,review,speaker in [('manual','confirmed','La Lâm'),('conflict','pending','Chưa xác định')]:
        r=rows('La Thiên nói: ',method=method,review=review,speaker=speaker); assert not run(r); assert r[1].speaker==speaker
    e=Event(); e.set()
    with pytest.raises(InterruptedError):run(rows('La Thiên nói: '),e)

def test_pipeline_lossless():
    s='La Thiên đứng dậy. Hắn thầm trả lời: “Đi thôi.”'; r=parse_story(s,known_names=['La Thiên']); assert ''.join(x.text for x in r)==s

@pytest.mark.parametrize('tag',['thầm nghĩ trong lòng','thầm kêu một tiếng','chửi to','quát lớn'])
def test_expanded_tags(tag):
    r=rows(f'La Thiên {tag}: '); assert run(r)=={1:'La Thiên'}

@pytest.mark.parametrize('gap,tail,anchor,expected',[(' ','Tiếp tục.','La Thiên',True),('\n','Tiếp tục.','La Thiên',False),(' ','Vâng.','La Thiên',False),(' ','Tiếp tục.','La Lâm',False),(' ','La Thiên, đi thôi.','La Thiên',False)])
def test_bridge(gap,tail,anchor,expected):
    from vnvoice.story_narrative_resolution import resolve_bridges
    r=[Segment(0,0,'“Đi thôi.”','dialogue','La Thiên','rule','suggested','dialogue'),Segment(0,0,gap,'narration'),Segment(0,0,'“'+tail+'”','dialogue','Chưa xác định','unknown','pending','dialogue'),Segment(0,0,' ','narration'),Segment(0,0,'“Đến nơi rồi.”','dialogue',anchor,'rule','suggested','dialogue')]
    assert bool(resolve_bridges(r))==expected
    assert r[2].speaker==('La Thiên' if expected else 'Chưa xác định')
