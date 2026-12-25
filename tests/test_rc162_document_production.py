import json
import os
from pathlib import Path
import threading
import wave
import shutil
import pytest
from vnvoice import book_jobs, pipeline, service, ocr_tools
from vnvoice.text_tools import split_text
from vnvoice.pipeline import Cancelled


def write_wav(path):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,8000,0,'NONE','')); f.writeframes(b'\x02\x00'*800)


@pytest.fixture
def fake_tts(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline,'PROJECT_DIR',tmp_path/'projects')
    monkeypatch.setattr('vnvoice.db.get_voice',lambda *a:None)
    monkeypatch.setattr('vnvoice.db.add_job',lambda *a:None)
    monkeypatch.setattr('vnvoice.tts_memory.before_merge',lambda:None)
    calls=[]
    class Engine:
        _tts=None
        ready=False
        def synthesize(self,text,path,**kwargs):
            calls.append(text); write_wav(path)
    monkeypatch.setattr(service,'engine',Engine())
    return calls


def test_book_final_reuse_and_corruption_rebuild(tmp_path,fake_tts):
    source=tmp_path/'book.txt';source.write_text('Chương 1\n'+'Xin chào. '*100+'\nChương 2\n'+'Hẹn gặp lại. '*100,encoding='utf-8')
    progress=[]
    args=(source,tmp_path/'out')
    kwargs=dict(voice='',chunk_size=500,overall_progress=lambda *x:progress.append(x))
    root=Path(book_jobs.run_audiobook(*args,**kwargs))
    first=len(fake_tts); assert first>2
    files=sorted(root.glob('chapter_*.wav'));assert len(files)==2
    times=[p.stat().st_mtime_ns for p in files]
    assert progress[-1][0]==progress[-1][1] and progress[-1][0]==first
    assert [x[0] for x in progress if x[1]>0]==sorted(x[0] for x in progress if x[1]>0)
    book_jobs.run_audiobook(*args,**kwargs)
    assert len(fake_tts)==first and [p.stat().st_mtime_ns for p in files]==times
    assert json.loads((root/'audiobook.json').read_text())['chapters_reused']==2
    files[1].write_bytes(b'broken')
    book_jobs.run_audiobook(*args,**kwargs)
    assert pipeline._valid_wav(files[1]) and len(fake_tts)==first
    assert files[0].stat().st_mtime_ns==times[0]
    state=json.loads((root/'audiobook.json').read_text());assert state['chapters_reused']==1 and state['status']=='completed'


def test_resume_finished_chapter_after_pause(tmp_path,fake_tts,monkeypatch):
    src=tmp_path/'book.txt';src.write_text('Chương 1\nNội dung một.\nChương 2\nNội dung hai.',encoding='utf8')
    original=book_jobs.synthesize_long
    calls=[]
    def pause_second(*a,**kw):
        calls.append(a[0])
        if len(calls)==2: raise Cancelled('pause')
        return original(*a,**kw)
    monkeypatch.setattr(book_jobs,'synthesize_long',pause_second)
    with pytest.raises(Cancelled):book_jobs.run_audiobook(src,tmp_path/'out',voice='')
    manifest=next((tmp_path/'out').glob('*/audiobook.json'));state=json.loads(manifest.read_text())
    assert state['status']=='paused' and state['chapters_done']==1
    monkeypatch.setattr(book_jobs,'synthesize_long',original)
    book_jobs.run_audiobook(src,tmp_path/'out',voice='')
    assert len(fake_tts)==2
    assert json.loads(manifest.read_text())['chapters_reused']==1


def test_preview_no_duplicate_heading(tmp_path):
    src=tmp_path/'book.txt'; text='Chương 1\nXin chào.\nChương 2\nTạm biệt.';src.write_text(text,encoding='utf8')
    overview=book_jobs.document_overview(src,1000)
    assert overview['preview'].count('Chương 1')==1 and not overview['preview_truncated']
    assert book_jobs.document_overview(src,12)['preview_truncated']


def test_hard_chunk_cap():
    s='字'*1501;chunks=split_text(s,500)
    assert ''.join(chunks)==s and max(map(len,chunks))<=500


def test_pdf_selective_ocr_and_page_cache(tmp_path,monkeypatch):
    from types import SimpleNamespace
    import pypdf
    src=tmp_path/'mixed.pdf';src.write_bytes(b'fake pdf')
    pages=[SimpleNamespace(extract_text=lambda t=t:t) for t in ('Chương 1\nCó chữ','','Kết thúc')]
    monkeypatch.setattr(pypdf,'PdfReader',lambda *a:SimpleNamespace(pages=pages))
    calls=[]
    def ocr(path,*,pages,on_page,**kw):
        calls.extend(pages)
        for i in pages:on_page(i,'Nội dung scan')
        return {i:'Nội dung scan' for i in pages}
    monkeypatch.setattr(ocr_tools,'ocr_pdf',ocr)
    with pytest.raises(ValueError,match='trang'):ocr_tools.extract_pdf_text(src)
    preview=book_jobs.document_overview(src)
    assert preview['pdf_missing_pages']==[2]
    for _ in range(2):
        text,missing=ocr_tools.extract_pdf_text(src,auto_ocr=True,cache_dir=tmp_path/'cache')
        assert not missing and text.index('Có chữ')<text.index('Nội dung scan')<text.index('Kết thúc')
    assert calls==[2]
    ocr_tools.extract_pdf_text(src,auto_ocr=True,cache_dir=tmp_path/'cache',language='eng')
    assert calls==[2,2]
    src.write_bytes(b'changed')
    ocr_tools.extract_pdf_text(src,auto_ocr=True,cache_dir=tmp_path/'cache')
    assert calls==[2,2,2]


def test_pdf_blank_not_silently_omitted(tmp_path,monkeypatch):
    from pypdf import PdfWriter
    src=tmp_path/'blank.pdf';w=PdfWriter();w.add_blank_page(width=612,height=792);w.write(src)
    monkeypatch.setattr(ocr_tools,'ocr_pdf',lambda *a,**kw:{1:''})
    with pytest.raises(ValueError,match='trang'):ocr_tools.extract_pdf_text(src,auto_ocr=True)


def test_ocr_export_atomic(tmp_path,monkeypatch):
    src=tmp_path/'scan.pdf';src.write_bytes(b'PDF');dest=tmp_path/'out.txt';dest.write_text('old')
    monkeypatch.setattr(ocr_tools,'ocr_pdf',lambda *a,**kw:'Xin chào')
    assert ocr_tools.export_ocr_text(src,dest)==str(dest)
    assert dest.read_text(encoding='utf-8-sig')=='Xin chào'
    def mutate(*a,**kw):src.write_bytes(b'changed');return 'new'
    monkeypatch.setattr(ocr_tools,'ocr_pdf',mutate)
    with pytest.raises(RuntimeError):ocr_tools.export_ocr_text(src,dest)
    assert dest.read_text(encoding='utf-8-sig')=='Xin chào'


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg required')
def test_direct_mp3_and_no_intermediate(tmp_path,fake_tts):
    output=tmp_path/'result.mp3';pipeline.synthesize_long('Xin chào. '*150,str(output),chunk_size=500)
    from vnvoice.audio_tools import audio_duration
    assert audio_duration(output)>0 and output.is_file()
    assert not list((tmp_path/'projects').rglob('combined.wav'))


def test_real_worker_reuses_completed_book(tmp_path,fake_tts,monkeypatch):
    from vnvoice import book_worker,config
    from vnvoice.db import init_db
    # Use actual isolated Python process but a fully validated checkpoint, no AI model.
    monkeypatch.setattr(config,'DATA_DIR',tmp_path/'data');monkeypatch.setattr(config,'LOG_DIR',tmp_path/'logs');config.LOG_DIR.mkdir()
    src=tmp_path/'book.txt';src.write_text('Chương 1\nXin chào.',encoding='utf8')
    out=tmp_path/'out';root=Path(book_jobs.run_audiobook(src,out,voice=''))
    progress=[]
    assert book_worker.run_isolated_audiobook(src,out,voice='',overall_progress=lambda *a:progress.append(a))==str(root)
    assert json.loads((root/'audiobook.json').read_text())['chapters_reused']==1
    assert list(config.LOG_DIR.glob('book-worker-*.json'))
    assert progress and progress[-1][0]==progress[-1][1]


def test_isolated_cancel_before_launch(tmp_path):
    from vnvoice.book_worker import run_isolated_audiobook
    stop=threading.Event();stop.set()
    with pytest.raises(Cancelled):run_isolated_audiobook(tmp_path/'missing',tmp_path/'out',cancel=stop)


def test_rc178_completed_chapter_timeline(tmp_path,fake_tts):
    src=tmp_path/'book.txt';src.write_text('Chương 1\nNội dung một.\nChương 2\nNội dung hai.\nChương 3\nNội dung ba.',encoding='utf8')
    opts=dict(voice='',chapter_selection='1,3')
    root=Path(book_jobs.run_audiobook(src,tmp_path/'out',**opts))
    state=json.loads((root/'audiobook.json').read_text())
    timeline=state['chapter_timeline']
    assert [x['index'] for x in timeline]==[1,3]
    assert timeline[0]['start_ms']==0 and timeline[0]['end_ms']==timeline[1]['start_ms']
    assert timeline[1]['end_ms']==round(state['duration_seconds']*1000)>0
    assert all((root/x['file']).is_file() for x in timeline)
    n=len(fake_tts)
    book_jobs.run_audiobook(src,tmp_path/'out',**opts)
    assert len(fake_tts)==n
    assert json.loads((root/'audiobook.json').read_text())['chapter_timeline']==timeline
