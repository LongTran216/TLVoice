import hashlib
import json
import threading
from pathlib import Path
import pytest
from vnvoice import book_jobs, book_worker, narration_content_cache as cache, pipeline
from vnvoice.narration_intelligence import narration_chunks
from vnvoice.narration_performance import ProgressEstimate
from vnvoice.audiobook_workspace import inspect_chapter, checkpoint_audio
from vnvoice.tts_memory import TTSMemoryPause
from test_rc162_document_production import fake_tts, write_wav


def test_adaptive_deterministic_and_preserves_text():
    text = '第一句话。第二句话！'*200
    normal = narration_chunks(text, 800, semantic=True)
    adaptive = narration_chunks(text, 800, semantic=True, adaptive=True)
    assert ''.join(adaptive) == text
    assert max(map(len, adaptive)) <= 600
    assert len(adaptive) > len(normal)
    assert adaptive == narration_chunks(text, 800, semantic=True, adaptive=True)
    prose = 'x'*1700
    assert narration_chunks(prose,800,semantic=True) == narration_chunks(prose,800,semantic=True,adaptive=True)


def test_adaptive_book_checkpoint_matches_inspector(tmp_path, fake_tts):
    source = tmp_path/'book.txt'
    source.write_text('Chương 1\n'+'Câu một! Câu hai? '*160, encoding='utf8')
    opts = dict(voice='', chunk_size=800, semantic=True, adaptive=True)
    original = book_jobs.run_audiobook(source,tmp_path/'out',voice='',chunk_size=800,semantic=True)
    n = len(fake_tts)
    root = Path(book_jobs.run_audiobook(source,tmp_path/'out',**opts))
    assert str(root) != original
    info = inspect_chapter(source,1,chunk_size=800,semantic=True,adaptive=True)
    assert fake_tts[n:] == info['chunks']
    assert checkpoint_audio(info,1,pronunciation=False,pdf_ocr=False,pdf_language='vie+eng',**opts)
    before = len(fake_tts)
    book_jobs.run_audiobook(source,tmp_path/'out',**opts)
    assert len(fake_tts)==before
    assert json.loads((root/'audiobook.json').read_text())['adaptive']


def test_copy_hash_single_pass_and_cancel(tmp_path):
    src = tmp_path/'source'; src.write_bytes(b'a'* (2*1024**2+5))
    dst = tmp_path/'dest'
    assert cache.copy_digest(src,dst)==hashlib.sha256(src.read_bytes()).hexdigest()
    assert dst.read_bytes()==src.read_bytes()
    stop=threading.Event();stop.set()
    with pytest.raises(InterruptedError):cache.copy_digest(src,dst,stop)


def test_cache_fetch_does_not_read_staging_for_hash(tmp_path,monkeypatch):
    src=tmp_path/'source.wav';write_wav(src)
    c=cache.ContentAudioCache(tmp_path/'cache'); key=cache.content_key('a','','','model')
    def forbidden(*a,**k):raise AssertionError('redundant hash pass')
    monkeypatch.setattr(cache,'digest_file',forbidden)
    assert c.publish(key,src)
    dest=tmp_path/'dest.wav'
    assert c.fetch(key,dest,pipeline._valid_wav)
    assert src.read_bytes()==dest.read_bytes()


def test_eta_requires_stable_samples_and_resets():
    clock=[0.0]; e=ProgressEstimate(100,lambda:clock[0])
    for n in (1,2):
        clock[0]+=5; assert e.observe(n) is None
    clock[0]+=5; assert e.observe(3).startswith('~9 phút')
    assert e.observe(3) is None
    clock[0]+=.01; assert e.observe(4) is None
    e.reset(90); clock[0]+=5;assert e.observe(91) is None


@pytest.mark.parametrize('change', ['none','edit','reference'])
def test_edit_worker_resume_only_unchanged(tmp_path,monkeypatch,change):
    src=tmp_path/'book.txt';src.write_text('book')
    edit=tmp_path/'edit.json';edit.write_text('{}')
    ref=tmp_path/'ref.wav';write_wav(ref)
    monkeypatch.setattr('vnvoice.db.get_voice',lambda _: {'reference_path':str(ref)})
    monkeypatch.setattr('vnvoice.resource_runtime.memory_snapshot',lambda:{'available':4*2**30})
    monkeypatch.setattr(book_worker.time,'sleep',lambda _:None)
    calls=[]
    def run(*args,**kwargs):
        calls.append(kwargs)
        if len(calls)==1:
            if change=='edit':edit.write_text('{"changed":true}')
            if change=='reference':ref.write_bytes(b'changed')
            raise TTSMemoryPause('low')
        return 'done'
    monkeypatch.setattr(book_worker,'_run_isolated_once',run)
    kwargs=dict(auto_resume=True, edit_plan_path=str(edit),voice='clone')
    if change=='none':
        assert book_worker.run_isolated_audiobook(src,tmp_path/'out',**kwargs)=='done'
        assert len(calls)==2 and all(c['growth_guard'] for c in calls)
    else:
        with pytest.raises(RuntimeError,match='thay đổi'):book_worker.run_isolated_audiobook(src,tmp_path/'out',**kwargs)
        assert len(calls)==1
