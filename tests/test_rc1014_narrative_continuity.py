import pytest
from vnvoice.character_director import parse_story, retain_confirmed, refresh_quote_runs
from vnvoice.story_quote_continuity import may_inherit

A='Lâm Phong'; B='Tô Vân'; U='Chưa xác định'

def parse(text, **kwargs):
    rows=parse_story(text,known_names=[A,B],**kwargs)
    assert ''.join(r.text for r in rows)==text
    assert all(text[r.start:r.end]==r.text for r in rows)
    return rows, [r for r in rows if r.kind=='dialogue']

@pytest.mark.parametrize('body',['Lâm Phong, đợi đã!','Lâm Phong ơi, đợi đã!','Vâng, thưa ngài.','Dạ, ta hiểu.','Tuân lệnh!','Cảm ơn ngài.','Xin lỗi ngài.'])
def test_turn_veto(body):
    _, d=parse(f'{A} nói: “Đi thôi.” “{body}” “Ta còn việc.”')
    assert [r.speaker for r in d]==[A,U,U]

@pytest.mark.parametrize('question',['Ai?!','Ai？！！','Ai?…'])
def test_question_end(question):
    _, d=parse(f'{A} hỏi: “{question}” “Ta đây.”')
    assert d[1].speaker==U

@pytest.mark.parametrize('body',['Ta đã gặp Tô Vân.','Ta biết.','Tô Vân, đợi đã!'])
def test_positive_continuity(body):
    _, d=parse(f'{A} nói: “Đi thôi.” “{body}” “Ta còn việc.”')
    assert [r.speaker for r in d]==[A,A,A]

def test_alias_vocative():
    _, d=parse(f'{A} nói: “Đi thôi.” “Phong ca, đợi đã!”',aliases={'Phong ca':A})
    assert d[1].speaker==U

def test_manual_correction_invalidates_old_automatic_run():
    rows,d=parse(f'{A} nói: “Đi thôi.” “{B}, đợi đã!” “Ta còn việc.”')
    assert [r.speaker for r in d]==[A,A,A]
    first=d[0]; retain_confirmed(rows,[(first.start,first.end,first.text,B)])
    assert [r.speaker for r in d]==[B,U,U]
    assert first.review=='confirmed'
    assert refresh_quote_runs(rows)==0

def test_manual_confirmation_still_respects_response():
    rows,d=parse('“Đi thôi.” “Vâng, thưa ngài.” “Ta còn việc.”')
    first=d[0]; retain_confirmed(rows,[(first.start,first.end,first.text,A)])
    assert [r.speaker for r in d]==[A,U,U]

def test_independent_manual_reply_protected():
    rows,d=parse(f'{A} nói: “Đi thôi.” “Vâng, thưa ngài.” “Ta còn việc.”')
    retain_confirmed(rows,[(r.start,r.end,r.text,name) for r,name in zip(d[:2],[A,B])])
    assert [r.speaker for r in d]==[A,B,B]
    assert d[1].review=='confirmed'

def test_system_not_an_anchor():
    rows,d=parse('“Đinh!” “Ta còn việc.”')
    d[0].review='confirmed'; refresh_quote_runs(rows)
    assert d[1].speaker==U

def test_thought_not_an_anchor():
    rows,d=parse(f'{A} thầm nghĩ: “Đi thôi.” “Ta còn việc.”')
    assert not may_inherit(d[0],d[1])

@pytest.mark.parametrize('prefix',['Chuong_',''])
def test_numbered_chapter_memory_excludes_future_and_stale_current(tmp_path,prefix):
    from vnvoice.character_director import project_db,save_chapter,save_alias,add_character,Segment,analyze_story_project
    from unittest.mock import patch
    from contextlib import closing
    path=tmp_path/'story.db'
    with closing(project_db(path)) as db:
        for n,name in [(1,A),(2,'Mai'),(3,B)]:
            save_chapter(db,prefix+str(n),'“A.”',[Segment(0,4,'“A.”','dialogue',name,'manual','confirmed')])
        add_character(db,'Lan')
        save_alias(db,'Tiểu Vân',B)
        save_alias(db,'Phong ca',A)
    with patch('vnvoice.character_director.parse_story', wraps=parse_story) as parser:
        analyze_story_project('“B.”',path,chapter_id=prefix+'2')
        assert set(parser.call_args.kwargs['known_names'])=={A,'Lan'}
        assert parser.call_args.kwargs['aliases']=={'Phong ca':A}
    exact=analyze_story_project('“A.”',path,chapter_id=prefix+'2')
    assert exact[0].speaker=='Mai' and exact[0].review=='confirmed'
