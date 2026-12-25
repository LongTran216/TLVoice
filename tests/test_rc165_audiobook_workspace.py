import json
from pathlib import Path
import pytest
from vnvoice import book_jobs, service
from vnvoice.audiobook_workspace import inspect_chapter
from test_rc162_document_production import fake_tts


def test_inspect_and_regenerate(tmp_path, fake_tts):
    src=tmp_path/'book.txt'
    src.write_text('Chương 1\n'+'Một câu dài. '*150+'\nChương 2\nHai.',encoding='utf8')
    opts=dict(voice='',chapter_selection='1',chunk_size=500,semantic=True)
    info=inspect_chapter(src,1,chunk_size=500,semantic=True)
    root=Path(book_jobs.run_audiobook(src,tmp_path/'out',**opts))
    assert fake_tts==info['chunks'] and len(fake_tts)>2
    original=len(fake_tts)
    book_jobs.run_audiobook(src,tmp_path/'out',regenerate_selection='2',**opts)
    assert len(fake_tts)==original+1 and fake_tts[-1]==info['chunks'][1]
    book_jobs.run_audiobook(src,tmp_path/'out',**opts)
    assert len(fake_tts)==original+1
    assert json.loads((root/'audiobook.json').read_text())['chapters_reused']==1


def test_regeneration_failure_preserves_export(tmp_path,fake_tts,monkeypatch):
    src=tmp_path/'book.txt';src.write_text('Chương 1\n'+'Một câu. '*180,encoding='utf8')
    opts=dict(voice='',chapter_selection='1',chunk_size=500)
    root=Path(book_jobs.run_audiobook(src,tmp_path/'out',**opts))
    output=root/'chapter_0001.wav';before=output.read_bytes()
    def fail(*args,**kwargs):raise RuntimeError('test engine failure')
    monkeypatch.setattr(service.engine,'synthesize',fail)
    with pytest.raises(RuntimeError,match='test engine failure'):
        book_jobs.run_audiobook(src,tmp_path/'out',regenerate_selection='2',**opts)
    assert output.read_bytes()==before
    assert json.loads((root/'audiobook.json').read_text())['status']=='failed'


def test_invalid_regeneration(tmp_path,fake_tts):
    src=tmp_path/'book.txt';src.write_text('Chương 1\nMột.\nChương 2\nHai.',encoding='utf8')
    for selection,regen in [('', '1'),('1-2','1'),('1','99')]:
        with pytest.raises(ValueError):book_jobs.run_audiobook(src,tmp_path/'out',voice='',chapter_selection=selection,regenerate_selection=regen)
    assert not fake_tts
