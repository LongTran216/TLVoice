import threading
import numpy as np
import pytest
from vnvoice import pipeline, narration_content_cache as cache
from vnvoice.voice_reference_quality import inspect_reference
from test_rc162_document_production import fake_tts, write_wav

@pytest.mark.parametrize('samples',[np.zeros(100001,dtype='float32'), np.linspace(-.8,.9,100001,dtype='float32'), np.array([0.,float('nan'),float('inf'),-.5],dtype='float32')])
def test_signal_only_equivalence(tmp_path,samples):
    import soundfile as sf
    p=tmp_path/'signal.wav';sf.write(p,samples,16000,subtype='FLOAT')
    full=inspect_reference(p);fast=inspect_reference(p,signal_only=True)
    assert fast=={k:full[k] for k in fast}
    stop=threading.Event();stop.set()
    with pytest.raises(InterruptedError):inspect_reference(p,signal_only=True,cancel=stop)


def test_repair_corrupt_entry_at_quota(tmp_path):
    src=tmp_path/'source.wav';write_wav(src)
    c=cache.ContentAudioCache(tmp_path/'cache',max_bytes=src.stat().st_size,max_entries=1)
    k=cache.content_key('a','','','model')
    assert c.publish(k,src)
    assert not c.publish(k,src)
    wav=c.root/(k+'.wav'); wav.write_bytes(wav.read_bytes()[:-1]+b'\xff')
    assert c.publish(k,src)
    assert c.fetch(k,tmp_path/'out.wav',pipeline._valid_wav)
    assert (tmp_path/'out.wav').read_bytes()==src.read_bytes()
    assert sum(p.stat().st_size for p in c.root.glob('*.wav'))<=c.max_bytes


def test_cache_reject_changed_source(tmp_path,monkeypatch):
    src=tmp_path/'source.wav';write_wav(src)
    c=cache.ContentAudioCache(tmp_path/'cache');k=cache.content_key('a','','','model')
    original=cache.copy_digest
    def mutate(a,b,cancel=None):
        result=original(a,b,cancel);src.write_bytes(b'changed');return result
    monkeypatch.setattr(cache,'copy_digest',mutate)
    assert not c.publish(k,src)
    assert not list(c.root.glob('*.wav'))


def test_checkpoint_writer_conflict_and_resume(tmp_path,fake_tts,monkeypatch):
    from vnvoice.production_runtime import ProjectLock
    text='Xin chào.';dest=tmp_path/'first.wav'
    pipeline.synthesize_long(text,dest)
    folder=next(p for p in pipeline.PROJECT_DIR.iterdir() if p.is_dir() and (p/'progress.json').is_file())
    state=(folder/'progress.json').read_bytes()
    lock=ProjectLock(folder/'.synthesis.lock');lock.acquire()
    try:
        with pytest.raises(RuntimeError,match='tiến trình khác'):
            pipeline.synthesize_long(text,tmp_path/'second.wav')
        assert (folder/'progress.json').read_bytes()==state
        assert not (tmp_path/'second.wav').exists()
    finally:lock.release()
    pipeline.synthesize_long(text,tmp_path/'second.wav')
    assert len(fake_tts)==1


def test_chapter_validation_cancel_not_cache_miss(tmp_path):
    from vnvoice import book_jobs
    src=tmp_path/'chapter.wav';write_wav(src)
    entry={'body_hash':'body','file':str(src),'digest':book_jobs._file_digest(src)}
    stop=threading.Event();stop.set()
    with pytest.raises(InterruptedError):book_jobs._valid_chapter(entry,src,'body',stop)
