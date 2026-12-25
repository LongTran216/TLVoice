from pathlib import Path
import pytest
from vnvoice.audiobook_timeline import Chapter, locate
from vnvoice import audiobook_workspace as ws, book_jobs, pipeline
from test_rc162_document_production import fake_tts


def test_seek_logarithmic():
    class Chapters:
        def __init__(self): self.reads = 0
        def __len__(self): return 100000
        def __getitem__(self, i):
            self.reads += 1
            if i < 0: i += len(self)
            if not 0 <= i < len(self): raise IndexError(i)
            return Chapter(i+1, '', Path('a.wav'), i*1000, (i+1)*1000)
    c = Chapters()
    assert locate(c, 54321123) == (54321,123)
    assert c.reads <= 20
    assert locate(c, 1000000000) == (99999,999)


def test_invalid_index_skips_digest(tmp_path, monkeypatch):
    p = tmp_path/'book.txt'; p.write_text('Xin chào.', encoding='utf8')
    info = ws.inspect_chapter(p, 1)
    monkeypatch.setattr(book_jobs, '_file_digest', lambda *a: pytest.fail('unexpected hash'))
    for index in (0, 99, True, 1.5):
        assert ws.checkpoint_audio(info,index,voice='',chunk_size=800,semantic=False,pronunciation=False,pdf_ocr=False,pdf_language='vie+eng') is None


def test_changed_source_during_audio_lookup(tmp_path, fake_tts, monkeypatch):
    p = tmp_path/'book.txt'; p.write_text('Xin chào.', encoding='utf8')
    info = ws.inspect_chapter(p, 1)
    book_jobs.run_audiobook(p,tmp_path/'out',voice='')
    original = pipeline._valid_wav
    def change(path):
        valid = original(path)
        p.write_text('Nội dung khác hoàn toàn.', encoding='utf8')
        return valid
    monkeypatch.setattr(pipeline,'_valid_wav',change)
    with pytest.raises(ValueError,match='đã thay đổi'):
        ws.checkpoint_audio(info,1,voice='',chunk_size=800,semantic=False,pronunciation=False,pdf_ocr=False,pdf_language='vie+eng')
