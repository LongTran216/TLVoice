import sqlite3
import pytest
from vnvoice.character_director import parse_story, project_db, save_chapter, load_chapter, retain_confirmed, confirmed_assignments, to_turns
from vnvoice.story_structure import content_type

@pytest.mark.parametrize('text,kind', [('Lan thầm nghĩ: “Không thể.”','thought'), ('“Đinh!”','system'), ('“Ầm!”','effect')])
def test_subtype_survives_manual_and_sqlite(tmp_path,text,kind):
    rows=parse_story(text); row=next(r for r in rows if r.kind=='dialogue')
    assert content_type(row)==kind
    row.method='manual';row.review='confirmed';row.speaker='Lan'
    assert content_type(row)==kind
    with project_db(tmp_path/'project.db') as db:
        save_chapter(db,'one',text,rows)
        source, restored=load_chapter(db,'one')
    assert source==text
    assert content_type(next(r for r in restored if r.kind=='dialogue'))==kind
    again=retain_confirmed(parse_story(text),confirmed_assignments(restored))
    assert content_type(next(r for r in again if r.kind=='dialogue'))==kind
    assert ''.join(r.text for r in again)==text

def test_legacy_schema_migration(tmp_path):
    p=tmp_path/'old.db'
    with sqlite3.connect(p) as db:
        db.execute('CREATE TABLE segments (chapter_id TEXT NOT NULL,seq INTEGER NOT NULL,start INTEGER NOT NULL,end INTEGER NOT NULL,kind TEXT NOT NULL,speaker TEXT NOT NULL,method TEXT NOT NULL,review TEXT NOT NULL,PRIMARY KEY(chapter_id,seq))')
        db.execute('CREATE TABLE chapters (id TEXT PRIMARY KEY,source_hash TEXT NOT NULL,content TEXT NOT NULL)')
        db.execute("INSERT INTO chapters VALUES ('one','hash','ABC')")
        db.execute("INSERT INTO segments VALUES ('one',0,0,3,'dialogue','Lan','context-thought','suggested')")
    with project_db(p) as db:
        text,rows=load_chapter(db,'one')
        assert content_type(rows[0])=='thought'
        rows[0].method='manual'
        save_chapter(db,'one',text,rows)
        assert content_type(load_chapter(db,'one')[1][0])=='thought'

def test_invalid_offsets_do_not_overwrite(tmp_path):
    text='Lan nói: “A.”';rows=parse_story(text)
    with project_db(tmp_path/'story.db') as db:
        save_chapter(db,'one',text,rows)
        rows[-1].start+=1
        with pytest.raises(ValueError):save_chapter(db,'one',text,rows)
        assert load_chapter(db,'one')[0]==text

@pytest.mark.parametrize('quote',[('“','”'),('「','」')])
def test_explicit_multiline_quote(quote):
    a,b=quote
    text=f'Lan nói: {a}Một câu dài.\nTiếp theo lời thoại.{b}\nMai nói: “Được.”'
    rows=parse_story(text)
    assert ''.join(r.text for r in rows)==text
    assert [r.speaker for r in rows if r.kind=='dialogue']==['Lan','Mai']
    assert next(r for r in rows if r.kind=='dialogue').text==f'{a}Một câu dài.\nTiếp theo lời thoại.{b}'

@pytest.mark.parametrize('gap',['\n\n','\nChương 2\n','\n***\n','\nMai nói: “B.”\n'])
def test_multiline_never_crosses_boundaries(gap):
    text='Lan nói: “Chưa đóng'+gap+'Kết thúc.”\nMai nói: “C.”'
    rows=parse_story(text)
    assert ''.join(r.text for r in rows)==text
    assert not any(r.kind=='dialogue' and r.text.startswith('“Chưa đóng') for r in rows)
