from vnvoice.character_director import Segment
from vnvoice.story_scene_perspective import enrich_scene_perspective
from vnvoice.story_unified import CharacterIndex
import pytest

def run(quotes,lead='Tô Vân thầm nghĩ:'):
    rows=[]; pos=0
    for i,t in enumerate([lead,*quotes]):
        rows.append(Segment(pos,pos+len(t),t,'narration' if i==0 else 'dialogue','Người kể chuyện' if i==0 else 'Chưa xác định','rule' if i==0 else 'unknown','confirmed' if i==0 else 'pending'));pos+=len(t)
    enrich_scene_perspective(rows,CharacterIndex(rows,{'tô vân':'Tô Vân','y lam':'Y Lam'},include_anchors=False))
    return [r.speaker for r in rows[1:]]

def test_continuity():
    assert run(['“Không thể nào!”','“Mình phải tìm hiểu.”','“Mọi chuyện thật kỳ lạ.”'])==['Tô Vân']*3

def test_bounded():
    assert run(['“Không thể nào!”']*6)==['Tô Vân']*4+['Chưa xác định']*2

@pytest.mark.parametrize('quote',['“Ngươi là ai?”','“Y Lam đã tới.”','“Thật vậy sao?”'])
def test_barrier(quote):
    assert run([quote,'“Mọi chuyện thật kỳ lạ.”'])[-1]=='Chưa xác định'

def test_multi_actor():
    assert run(['“Không thể nào!”','“Mọi chuyện thật kỳ lạ.”'],'Y Lam ngồi xuống. Tô Vân thầm nghĩ:')[-1]=='Chưa xác định'

def test_real_parser_whitespace():
    from vnvoice.character_director import parse_story
    text='Tô Vân thầm nghĩ:\n“Không thể nào!”\n\n“Mọi chuyện thật kỳ lạ.”'
    rows=parse_story(text,known_names=['Tô Vân'])
    assert ''.join(r.text for r in rows)==text
    assert [r.speaker for r in rows if r.kind=='dialogue']==['Tô Vân']*2

def test_scene_separator():
    from vnvoice.character_director import parse_story
    rows=parse_story('Tô Vân thầm nghĩ:\n“Không thể nào!”\n***\n“Mọi chuyện thật kỳ lạ.”',known_names=['Tô Vân'])
    assert [r.speaker for r in rows if r.kind=='dialogue'][-1]=='Chưa xác định'
