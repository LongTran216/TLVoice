from pathlib import Path
from threading import Event
import pytest
from vnvoice.character_director import parse_story, project_db, save_chapter
from vnvoice.story_structure import content_type, import_role_docx, import_role_project

def test_unmatched_does_not_shift():
    text='Đoạn lỗi "chưa đóng\nLan nói: "A."\nMai nói: "B."'
    rows=parse_story(text)
    assert ''.join(r.text for r in rows)==text
    assert [r.speaker for r in rows if r.kind=='dialogue']==['Lan','Mai']

def test_nested_and_types():
    text='Tên "Lôi Hổ Quyền" rất mạnh.\nLan nói: “Ta gọi nó là "A".”\n"Đinh!"\n"Chúc mừng người chơi Lan."\n"Lạch cạch" một tiếng.\nĐẳng cấp: 0 cấp\n“Không thể.” Lan thầm nghĩ.'
    rows=parse_story(text)
    assert ''.join(r.text for r in rows)==text
    assert {'narration','dialogue','thought','system','effect','info'} <= {content_type(r) for r in rows}
    assert any(r.text=='“Ta gọi nó là "A".”' for r in rows)

def write_roles(path, entries):
    from docx import Document
    d=Document();t=d.add_table(rows=0,cols=3)
    for values in [('Loại','Nội dung','Nhân vật'),*entries]:
        for c,v in zip(t.add_row().cells,values):c.text=v
    d.save(path)

def test_import_exact_and_conflict(tmp_path):
    path=tmp_path/'roles.docx';db=tmp_path/'story.db';source='Lan nói:  “A.”\n'
    write_roles(path,[('Dẫn truyện','Lan nói:','Người kể chuyện'),('Lời thoại','“A.”','Mai')])
    rows=import_role_project(source,path,db,'one')
    assert ''.join(r.text for r in rows)==source
    assert any(r.method=='external-conflict' and r.speaker=='Mai' and r.review=='suggested' for r in rows)
    real=parse_story(source);real[-2].review='confirmed' if real[-2].kind=='dialogue' else real[-2].review
    for r in real:
        if r.kind=='dialogue':r.review='confirmed'
    with project_db(db) as conn:save_chapter(conn,'one',source,real)
    with pytest.raises(ValueError):import_role_project(source,path,db,'one')
    with pytest.raises(ValueError):import_role_docx(source+'Thiếu',path)
    with pytest.raises(ValueError):import_role_docx(source.replace('A','B'),path)
    event=Event();event.set()
    with pytest.raises(InterruptedError):import_role_docx(source,path,cancel=event)
