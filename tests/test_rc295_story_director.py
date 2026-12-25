import ast
from pathlib import Path
from threading import Event
import pytest
from vnvoice.character_director import (parse_story, analyze_story_project, project_db, save_chapter,
    confirmed_assignments, retain_confirmed, story_review_indices, restore_story_project, read_story_source)

@pytest.mark.parametrize('source,expected',[
 ('Vương Dạ hỏi: “Ngươi là ai?”',[('Vương Dạ','rule')]),
 ('Sau đó, Vương Dạ cười nói: “Đi thôi.”',[('Vương Dạ','rule')]),
 ('Lâm Phong lắc đầu. “Không thể nào!”',[('Lâm Phong','context-action')]),
 ('Vương Dạ đứng dậy. Hắn nói: “Đi thôi!”',[('Vương Dạ','context-pronoun')]),
 ('Tống Thi Nhị gật đầu, cô hỏi: “Thật sao?”',[('Tống Thi Nhị','context-pronoun')]),
 ('Lan nói với Mai: “A”',[('Lan','rule')]),
 ('“A”, Lan nói với Mai.',[('Lan','rule')]),
 ('“A.” Lan nói “B.”',[('Chưa xác định','unknown'),('Lan','rule')]),
 ('“A”\nLan nói: “B”',[('Chưa xác định','unknown'),('Lan','rule')]),
 ('Vương Dạ nhìn Lâm Phong. Hắn nói: “A”',[('Chưa xác định','unknown')]),
 ('Vương Dạ nói: “A”, Lan đáp.',[('Chưa xác định','conflict')]),
 ('Họ nói: “A.”',[('Chưa xác định','unknown')]),
 ('Người Đàn Ông nói: “A.”',[('Chưa xác định','unknown')]),
 ('— Xin chào. — Lan nói.',[('Lan','rule')]),
 ('Lan nói:\n—Xin chào.',[('Lan','rule')]),
 ('Lan im lặng. “A.”',[('Chưa xác định','unknown')]),
 ('“A” “B” “C”',[('Chưa xác định','unknown')]*3),
])
def test_context(source,expected):
    rows=parse_story(source)
    assert ''.join(s.text for s in rows)==source
    assert [(s.speaker,s.method) for s in rows if s.kind=='dialogue']==expected
    assert all(source[s.start:s.end]==s.text for s in rows)
    assert all(a.end==b.start for a,b in zip(rows,rows[1:]))
    assert all(s.review!='confirmed' for s in rows if s.kind=='dialogue')


def test_alias_and_registered_lowercase():
    rows=parse_story('tiểu dạ nói: “A”',known_names=['Vương Dạ'],aliases={'Tiểu Dạ':'Vương Dạ'})
    assert rows[-1].speaker=='Vương Dạ'


def test_dash_tag_is_narration():
    rows=parse_story('— Xin chào. — Lan nói.')
    assert rows[0].text=='— Xin chào.' and rows[1].kind=='narration'


def test_confirmed_chapter_memory(tmp_path):
    dbpath=tmp_path/'story.db'; text='Lan nói: “A”\n“B”'
    rows=parse_story(text); first=next(s for s in rows if s.kind=='dialogue')
    first.speaker='Mai';first.review='confirmed';first.method='manual'
    with project_db(dbpath) as db:save_chapter(db,'one',text,rows)
    again=analyze_story_project(text,dbpath,chapter_id='one')
    assert next(s for s in again if s.kind=='dialogue').speaker=='Mai'
    assert next(s for s in again if s.kind=='dialogue').review=='confirmed'
    assert next(s for s in analyze_story_project(text+'!',dbpath,chapter_id='one') if s.kind=='dialogue').speaker=='Lan'
    assert next(s for s in analyze_story_project('mai nói: “C”',dbpath,chapter_id='two') if s.kind=='dialogue').speaker=='Mai'
    assert restore_story_project(dbpath,'one')[0]==text


def test_manual_override_exact_only():
    source='“A”'; rows=parse_story(source)
    rows[0].speaker='Lan';rows[0].review='confirmed'
    manual=confirmed_assignments(rows)
    assert retain_confirmed(parse_story(source),manual)[0].speaker=='Lan'
    assert retain_confirmed(parse_story('“B”'),manual)[0].speaker=='Chưa xác định'


def test_progress_cancel_and_long_source():
    text=('Lan nói: “A.”\nVương Dạ đứng dậy. Hắn nói: “B.”\n')*5000
    events=[];rows=parse_story(text,progress=lambda a,b,c:events.append((a,b,c)))
    assert ''.join(s.text for s in rows)==text
    assert len([s for s in rows if s.kind=='dialogue'])==10000
    assert events[-1][0]==events[-1][1] and len(events)<=110
    assert all(a[0]<=b[0] for a,b in zip(events,events[1:]))
    cancel=Event()
    def stop(*args):cancel.set()
    with pytest.raises(InterruptedError):parse_story(text,cancel=cancel,progress=stop)


def test_review_indices_and_page_mapping():
    rows=parse_story(('Lan nói: “A.”\n“B.”\n')*250)
    unknown=story_review_indices(rows,'unknown');review=story_review_indices(rows,'review')
    assert len(unknown)==250 and len(review)==500
    idx=unknown[200];rows[idx].speaker='Mai';rows[idx].review='confirmed'
    assert idx not in story_review_indices(rows,'unknown')
    assert idx not in story_review_indices(rows,'review')
    assert len(story_review_indices(rows,'all'))==sum(bool(s.text.strip()) for s in rows)


def test_read_story(tmp_path):
    p=tmp_path/'book.txt';p.write_text('Lan nói: “A.”',encoding='utf-8')
    assert read_story_source(p)=='Lan nói: “A.”'


def test_gui_wiring_static():
    tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/story_workspace_controller.py').read_text())
    methods={n.name:n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)}
    for fn in ('_director_analyze','_director_open','_director_restore'):
        assert any(isinstance(n,ast.Attribute) and n.attr=='_director_submit' for n in ast.walk(methods[fn]))
    assert not any(isinstance(n,ast.Attribute) and n.attr=='toPlainText' for n in ast.walk(methods['_director_refresh_page']))
