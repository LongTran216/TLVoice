from pathlib import Path
from docx import Document
from vnvoice.preferences import load_preferences, save_preferences, folder_for
from vnvoice.book_jobs import iter_chapters, document_overview

def test_preferences_roundtrip(tmp_path):
    f=tmp_path/'settings.json'
    values=load_preferences(f)
    values.update(theme='light', font_color='#334455', wallpaper='', export_dir=str(tmp_path/'out'))
    save_preferences(values,f)
    assert load_preferences(f)['theme']=='light'
    assert folder_for(load_preferences(f),'exports').is_dir()

def test_preferences_invalid_json(tmp_path):
    p=tmp_path/'settings.json';p.write_text('{bad',encoding='utf8')
    assert load_preferences(p)['theme']=='dark'

def test_docx_chapters_and_tables(tmp_path):
    p=tmp_path/'book.docx'; d=Document()
    d.add_paragraph('Chương 1: Khởi đầu')
    d.add_paragraph('Nội dung một.')
    t=d.add_table(rows=1, cols=2);t.cell(0,0).text='Cột A';t.cell(0,1).text='Cột B'
    d.add_paragraph('Chương 2: Tiếp nối')
    d.add_paragraph('Nội dung hai.')
    d.save(p)
    chapters=list(iter_chapters(p))
    assert len(chapters)==2
    assert 'Cột A' in chapters[0][1]
    overview=document_overview(p,preview_chars=30)
    assert overview['chapters']==2
    assert len(overview['preview'])<=30
