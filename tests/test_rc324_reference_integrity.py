import os
import json
import pytest
from vnvoice import pipeline
from test_rc162_document_production import fake_tts


def test_replaced_reference_cannot_reuse_old_chunks(tmp_path,fake_tts):
    ref=tmp_path/'reference.wav'; ref.write_bytes(b'old')
    opts=dict(reference_audio=str(ref),chunk_size=500)
    pipeline.synthesize_long('Xin chào.',str(tmp_path/'out.wav'),**opts)
    assert len(fake_tts)==1
    pipeline.synthesize_long('Xin chào.',str(tmp_path/'out.wav'),**opts)
    assert len(fake_tts)==1
    st=ref.stat(); replacement=tmp_path/'replacement';replacement.write_bytes(b'new')
    os.utime(replacement,ns=(st.st_atime_ns,st.st_mtime_ns));os.replace(replacement,ref)
    pipeline.synthesize_long('Xin chào.',str(tmp_path/'out.wav'),**opts)
    assert len(fake_tts)==2

@pytest.mark.parametrize('bad',['[]','null','['*2000+'0'+']'*2000])
def test_bad_manifest_resumes_valid_chunks(tmp_path,fake_tts,bad):
    args=('Xin chào.',str(tmp_path/'out.wav'))
    pipeline.synthesize_long(*args,chunk_size=500)
    next(pipeline.PROJECT_DIR.glob('*/progress.json')).write_text(bad)
    pipeline.synthesize_long(*args,chunk_size=500)
    assert len(fake_tts)==1


def test_book_replaced_reference_cannot_reuse_chapter(tmp_path,fake_tts,monkeypatch):
    from vnvoice import book_jobs
    ref=tmp_path/'reference.wav';ref.write_bytes(b'old')
    monkeypatch.setattr('vnvoice.db.get_voice',lambda *a:{'reference_path':str(ref)})
    src=tmp_path/'book.txt';src.write_text('Chương 1\nXin chào.',encoding='utf8')
    opts=dict(voice='Custom',chunk_size=500)
    root=book_jobs.run_audiobook(src,tmp_path/'bookout',**opts)
    before=len(fake_tts)
    assert book_jobs.run_audiobook(src,tmp_path/'bookout',**opts)==root
    assert len(fake_tts)==before
    st=ref.stat(); replacement=tmp_path/'replacement';replacement.write_bytes(b'new')
    os.utime(replacement,ns=(st.st_atime_ns,st.st_mtime_ns));os.replace(replacement,ref)
    assert book_jobs.run_audiobook(src,tmp_path/'bookout',**opts)!=root
    assert len(fake_tts)>before
