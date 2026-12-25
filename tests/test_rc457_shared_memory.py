from vnvoice.character_director import Segment, parse_story
from vnvoice.story_unified import CharacterIndex
from vnvoice.story_context_memory import NarrativeContextMemory
from vnvoice.story_continuity import enrich_continuity
from vnvoice.story_scene_perspective import enrich_scene_perspective

def rows_for(text):
    rows=[]; at=0
    for i,s in enumerate(text):
        kind='dialogue' if i%2 else 'narration'
        rows.append(Segment(at,at+len(s),s,kind,'Chưa xác định' if i%2 else 'Người kể chuyện','unknown' if i%2 else 'rule','pending' if i%2 else 'confirmed')); at+=len(s)
    return rows

def index_for(rows):
    return CharacterIndex(rows,{'la thiên':'La Thiên','mã thống':'Mã Thống'},include_anchors=False)

def test_cache_shared_and_text_only():
    rows=rows_for(['La Thiên nói:', '“Ta hiểu rồi.”','\nHắn thở dài.']); m=NarrativeContextMemory(rows,index_for(rows))
    assert m.frame(0) is m.frame(0)
    assert m.tags(1) is m.tags(1,bounded=True)
    assert m.tags(1)[0][0]=='La Thiên'
    rows[1].speaker='Mã Thống'
    assert m.tags(1)[0][0]=='La Thiên'

def test_cache_separate_parse():
    a=rows_for(['La Thiên nói:','“Ừ.”']);b=rows_for(['Mã Thống nói:','“Ừ.”'])
    assert NarrativeContextMemory(a,index_for(a)).tags(1)[0][0]=='La Thiên'
    assert NarrativeContextMemory(b,index_for(b)).tags(1)[0][0]=='Mã Thống'

def test_pronoun_switch_breaks_continuity():
    rows=rows_for(['La Thiên ngồi một mình trong phòng. Hắn thở dài.','“Thật kỳ lạ.”','Nàng thở dài.','“Phải tìm hiểu.”'])
    enrich_continuity(rows,index_for(rows))
    assert rows[1].speaker=='La Thiên' and rows[3].speaker=='Chưa xác định'

def test_mental_object_not_new_speaker():
    rows=rows_for(['La Thiên ngồi một mình trong phòng. Hắn thở dài.','“Thật kỳ lạ.”','Hắn nhớ đến Mã Thống.','“Phải tìm hiểu.”'])
    idx=index_for(rows);enrich_continuity(rows,idx,memory=NarrativeContextMemory(rows,idx))
    assert rows[1].speaker==rows[3].speaker=='La Thiên'

def test_boundary_cache_and_source_integrity():
    s='La Thiên ngồi một mình trong phòng.\n“Thật kỳ lạ.”\n***\n“Phải tìm hiểu.”'
    rows=parse_story(s,known_names=['La Thiên','Mã Thống'])
    assert ''.join(r.text for r in rows)==s
    assert [r.speaker for r in rows if r.kind=='dialogue']==['La Thiên','Chưa xác định']

def test_shared_vs_standalone():
    from copy import copy
    rows=rows_for(['La Thiên tỉnh dậy. Hắn chợt nhớ ra.','“Mình đã quên mất.”','\nHắn thở dài.','“Mình phải đi.”'])
    idx=index_for(rows); a=[copy(r) for r in rows];b=[copy(r) for r in rows]
    enrich_scene_perspective(a,idx);enrich_scene_perspective(b,idx,memory=NarrativeContextMemory(rows,idx))
    assert [(r.speaker,r.method) for r in a]==[(r.speaker,r.method) for r in b]
