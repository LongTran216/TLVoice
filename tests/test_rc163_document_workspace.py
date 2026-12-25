import sys
from types import SimpleNamespace, ModuleType
from threading import Event
import pytest
from vnvoice import book_jobs, text_tools, timeline_media as tm


def test_docx_structured_headings_table_and_preview(tmp_path):
    from docx import Document
    p=tmp_path/'book.docx'; d=Document()
    d.add_paragraph('Lời dẫn')
    d.add_heading('Hành trình', level=1)
    d.add_paragraph('Mở đầu hành trình')
    t=d.add_table(rows=1,cols=2)
    t.cell(0,0).merge(t.cell(0,1)).text='Ô gộp'
    d.add_heading('Chi tiết nhỏ',level=2)
    d.add_paragraph('Nội dung')
    d.add_heading('Kết thúc',level=1)
    d.add_paragraph('Hết')
    d.save(p)
    chapters=list(book_jobs.iter_chapters(p))
    assert [t for t,_ in chapters]==['Mở đầu','Hành trình','Kết thúc']
    assert chapters[1][1].count('Ô gộp')==1
    assert 'Chi tiết nhỏ' in chapters[1][1]
    assert book_jobs.document_overview(p)['preview'].count('Ô gộp')==1
    assert text_tools.read_document(str(p)).count('Ô gộp')==1
    assert text_tools.read_document(str(p)).index('Ô gộp')<text_tools.read_document(str(p)).index('Chi tiết nhỏ')


def test_chinese_headings_and_false_positive():
    t='Lời dẫn\nchapter introduction\n\n第一章 开始\n你好\n第二章 结束\n再见'
    chapters=text_tools.split_chapters(t)
    assert [x[0] for x in chapters]==['Mở đầu','第一章 开始','第二章 结束']
    assert 'chapter introduction' in chapters[0][1]
    assert '\n'.join(x[1] for x in chapters).replace('\n','')==t.replace('\n','')


def test_epub_spine_and_heading_order(tmp_path,monkeypatch):
    class Item:
        def __init__(self,key,html):self.key,self.html=key,html
        def get_id(self):return self.key
        def get_content(self):return self.html.encode()
    class Nav(Item):pass
    items=[Item('b','<html><body><h1>Kết thúc</h1><p>Hết</p></body></html>'),Nav('nav','<p>Mục lục trùng</p>'),Item('a','<html><body><h1>Khởi đầu</h1><p>Xin <em>chào</em>.</p></body></html>')]
    mod=ModuleType('ebooklib');mod.ITEM_DOCUMENT=9
    mod.epub=SimpleNamespace(EpubNav=Nav,read_epub=lambda _:SimpleNamespace(spine=[('a','yes'),('b','yes')],get_items_of_type=lambda _:items))
    monkeypatch.setitem(sys.modules,'ebooklib',mod)
    p=tmp_path/'book.epub';p.touch()
    chapters=list(book_jobs.iter_chapters(p))
    assert chapters==[('Khởi đầu','Khởi đầu\nXin chào.'),('Kết thúc','Kết thúc\nHết')]
    assert 'Mục lục trùng' not in text_tools.read_document(str(p))


def test_frame_reuse_and_source_stamp(monkeypatch,tmp_path):
    source=tmp_path/'sample'; source.touch()
    calls=[]
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    monkeypatch.setattr(tm,'_run',lambda args:calls.append(args) or b'\xff\xd8frame')
    tm._viewport_frame.cache_clear();tm.viewport_thumbnails.cache_clear()
    try:
        assert len(tm.viewport_thumbnails(str(source),1,0,4000,4))==4
        assert len(tm.viewport_thumbnails(str(source),1,1000,5000,4))==4
        assert len(calls)==5
        tm.viewport_thumbnails(str(source),2,1000,5000,4)
        assert len(calls)==9
        event=Event();event.set()
        from vnvoice.task_runtime import TaskCancelled
        with pytest.raises(TaskCancelled):tm.cancellable_preview(event,tm.viewport_thumbnails,str(source),2,1000,5000,4)
    finally:
        tm._viewport_frame.cache_clear();tm.viewport_thumbnails.cache_clear()


def test_real_overlapping_viewport(tmp_path,monkeypatch):
    import shutil,subprocess
    exe=shutil.which('ffmpeg')
    if not exe: pytest.skip('FFmpeg unavailable')
    p=tmp_path/'sample.mp4'
    subprocess.run([exe,'-v','error','-f','lavfi','-i','testsrc2=size=160x90:rate=10','-t','5','-c:v','mpeg4',str(p)],check=True)
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    real=tm._run; calls=[]
    def run(args):
        calls.append(args)
        return real(args)
    monkeypatch.setattr(tm,'_run',run)
    stamp=p.stat().st_mtime_ns
    tm._viewport_frame.cache_clear();tm.viewport_thumbnails.cache_clear()
    try:
        first=tm.viewport_thumbnails(str(p),stamp,0,4000,4)
        second=tm.viewport_thumbnails(str(p),stamp,1000,5000,4)
        assert len(first)==len(second)==4
        assert len(calls)==5
        assert first[1:]==second[:3]
        assert all(b.startswith(b'\xff\xd8') for _,b in first+second)
    finally:
        tm._viewport_frame.cache_clear();tm.viewport_thumbnails.cache_clear()
