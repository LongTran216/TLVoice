import json
from pathlib import Path
import pytest
from vnvoice import book_jobs, pipeline, service
from vnvoice.audiobook_workspace import inspect_chapter, chunk_digest, checkpoint_audio
from test_rc162_document_production import fake_tts


def setup_book(tmp_path):
    source=tmp_path/'book.txt'
    source.write_text('Chương 1\n'+'Một câu dài. '*150,encoding='utf8')
    opts=dict(voice='',chunk_size=500,semantic=True,chapter_selection='1')
    info=inspect_chapter(source,1,chunk_size=500,semantic=True)
    edit=tmp_path/'edit.json'
    data={'version':1,'source':str(source.resolve()),'chapter':1,'body_hash':chunk_digest(info['body']),'edits':[{'index':2,'original':chunk_digest(info['chunks'][1]),'text':'Đoạn sửa mới.'}]}
    edit.write_text(json.dumps(data),encoding='utf8')
    return source, opts, info, edit, data


def test_edited_export_only_changed_chunk(tmp_path,fake_tts):
    source,opts,info,edit,data=setup_book(tmp_path)
    before=source.read_bytes()
    root=Path(book_jobs.run_audiobook(source,tmp_path/'out',**opts))
    original=(root/'chapter_0001.wav').read_bytes()
    n=len(fake_tts)
    edited=Path(book_jobs.run_audiobook(source,tmp_path/'out',edit_plan_path=str(edit),**opts))
    assert root!=edited and len(fake_tts)==n+1 and fake_tts[-1]=='Đoạn sửa mới.'
    assert source.read_bytes()==before and (root/'chapter_0001.wav').read_bytes()==original
    book_jobs.run_audiobook(source,tmp_path/'out',edit_plan_path=str(edit),**opts)
    assert len(fake_tts)==n+1
    kwargs=dict(voice='',chunk_size=500,semantic=True,pronunciation=False,pdf_ocr=False,pdf_language='vie+eng')
    assert checkpoint_audio(info,2,**kwargs)
    edited_audio=checkpoint_audio(info,2,edits=data['edits'],**kwargs)
    assert edited_audio and edited_audio!=checkpoint_audio(info,2,**kwargs)
    source.write_text('Tài liệu khác',encoding='utf8')
    with pytest.raises(ValueError): checkpoint_audio(info,2,**kwargs)


def test_invalid_edit_no_synthesis(tmp_path,fake_tts):
    source,opts,info,edit,data=setup_book(tmp_path)
    for bad in ('', 'x'*501):
        data['edits'][0]['text']=bad;edit.write_text(json.dumps(data),encoding='utf8')
        with pytest.raises(ValueError):book_jobs.run_audiobook(source,tmp_path/'out',edit_plan_path=str(edit),**opts)
    data['edits'][0].update(text='Sửa',original='wrong');edit.write_text(json.dumps(data),encoding='utf8')
    with pytest.raises(ValueError):book_jobs.run_audiobook(source,tmp_path/'out',edit_plan_path=str(edit),**opts)
    assert not fake_tts


def test_edit_failure_preserves_original(tmp_path,fake_tts,monkeypatch):
    source,opts,info,edit,data=setup_book(tmp_path)
    root=Path(book_jobs.run_audiobook(source,tmp_path/'out',**opts))
    before=(root/'chapter_0001.wav').read_bytes()
    def fail(*a,**k): raise RuntimeError('engine failure')
    monkeypatch.setattr(service.engine,'synthesize',fail)
    with pytest.raises(RuntimeError,match='engine failure'):
        book_jobs.run_audiobook(source,tmp_path/'out',edit_plan_path=str(edit),**opts)
    assert (root/'chapter_0001.wav').read_bytes()==before


def test_changed_unedited_source_rejects_plan(tmp_path,fake_tts):
    source,opts,info,edit,data=setup_book(tmp_path)
    source.write_text(source.read_text(encoding='utf8')+' Kết thúc.',encoding='utf8')
    with pytest.raises(ValueError,match='Chương gốc đã thay đổi'):
        book_jobs.run_audiobook(source,tmp_path/'out',edit_plan_path=str(edit),**opts)
    assert not fake_tts


def test_no_auto_replay_edit_plan(monkeypatch):
    from vnvoice import book_worker
    from vnvoice.tts_memory import TTSMemoryPause
    calls=[]
    def run(*a,**k):
        calls.append(k);raise TTSMemoryPause('low')
    monkeypatch.setattr(book_worker,'_run_isolated_once',run)
    with pytest.raises(TTSMemoryPause):book_worker.run_isolated_audiobook('a','b',auto_resume=True,edit_plan_path='edit.json')
    assert len(calls)==1
