import json, zipfile, sqlite3
from contextlib import closing
from threading import Event
import pytest
from vnvoice.character_director import parse_story, analyze_story_project, project_db, save_chapter, load_chapter
from vnvoice.story_feedback import export_feedback
from vnvoice.deep_gap_recovery import residual_windows

@pytest.mark.parametrize('text,speaker',[
 ('“Bên Trường Lạc Tây Uyển ạ!” Trương Phàm thành thật trả lời.','Trương Phàm'),
 ('“Chẳng lẽ anh không buồn chút nào à?” Vương Tuệ không nhịn được hỏi.','Vương Tuệ'),
 ('“Biến!” Trương Phàm đầu cũng không ngẩng lên.','Trương Phàm'),
])
def test_real_tags(text,speaker):
    rows=parse_story(text)
    assert ''.join(r.text for r in rows)==text
    assert next(r for r in rows if r.kind=='dialogue').speaker==speaker

def test_listener_reaction_not_previous_speaker():
    rows=parse_story('Trương Phàm nói: “A.” Vương Tuệ gật đầu. “B.”')
    assert [r.speaker for r in rows if r.kind=='dialogue']==['Trương Phàm','Vương Tuệ']

def test_no_negated_tag():
    rows=parse_story('“A.” Vương Tuệ không nói. “B.”')
    assert all(r.speaker=='Chưa xác định' for r in rows if r.kind=='dialogue')

def test_feedback_history(tmp_path):
    dbpath=tmp_path/'story.sqlite3'; text='“Xin chào.”'
    rows=analyze_story_project(text,dbpath,chapter_id='1')
    assert rows[0].speaker=='Chưa xác định'
    with closing(project_db(dbpath)) as db:
        save_chapter(db,'1',text,rows)
        rows[0].speaker='Lan';rows[0].method='manual';rows[0].review='confirmed'
        save_chapter(db,'1',text,rows);save_chapter(db,'1',text,rows)
    restored=analyze_story_project(text,dbpath,chapter_id='1')
    assert restored[0].speaker=='Lan' and restored[0].review=='confirmed'
    target=tmp_path/'feedback.zip';export_feedback(dbpath,'1',target)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None and z.read('source.txt').decode()==text
        data=json.loads(z.read('attribution.json'))
    assert data['current'][0]['speaker']=='Lan'
    auto=[s for s in data['snapshots'] if s['stage']=='automatic']
    assert len(auto)==1 and auto[0]['rows'][0]['speaker']=='Chưa xác định'
    assert len([s for s in data['snapshots'] if s['stage']=='saved'])==2

def test_cancel_export_preserves_destination(tmp_path):
    flag=Event();flag.set();dest=tmp_path/'feedback.zip';dest.write_bytes(b'old')
    with pytest.raises(InterruptedError):export_feedback(tmp_path/'db','1',dest,cancel=flag)
    assert dest.read_bytes()==b'old'

@pytest.mark.parametrize('suffix',['','-wal','-shm','-journal'])
def test_protect_database(tmp_path,suffix):
    path=tmp_path/'book.db'
    with pytest.raises(ValueError):export_feedback(path,'1',str(path)+suffix)

def test_gap_union():
    assert residual_windows([(0,1000),(500,1500),(0,1000)],[],200)==[(0,1500)]
