import json
import pytest
from vnvoice.narration_memory import NarrationMemoryGuard, MIB
from vnvoice.tts_memory import TTSMemoryPause
from vnvoice import book_jobs, book_worker, pipeline
from test_rc162_document_production import fake_tts


def samples(values, available=2500):
    it=iter(values)
    return lambda: {'rss':next(it)*MIB,'available':available*MIB}


def test_growth_guard_only_after_warmup_and_three_samples():
    guard=NarrationMemoryGuard(samples([1000,2000,2800,3000,3700,3750,3800]))
    for _ in range(6): guard.checkpoint()
    with pytest.raises(TTSMemoryPause,match='RSS'): guard.checkpoint()


def test_no_recycle_with_available_ram():
    guard=NarrationMemoryGuard(samples([1000,2000,2800,3000,3700,3750,3800],available=5000))
    for _ in range(7): guard.checkpoint()


def test_missing_telemetry_breaks_streak():
    seq=[{'rss':3000*MIB,'available':2500*MIB}]*4+[{'rss':3800*MIB,'available':2500*MIB}]*2+[None]+[{'rss':3800*MIB,'available':2500*MIB}]*2
    it=iter(seq);guard=NarrationMemoryGuard(lambda:next(it))
    for _ in seq: guard.checkpoint()
    assert guard.streak==2


def test_pause_commits_chunk_and_resume_only_new(tmp_path,fake_tts):
    src=tmp_path/'book.txt';src.write_text('Chương 1\n'+'Xin chào. '*300,encoding='utf8')
    calls=[]
    def pause():
        calls.append(1)
        if len(calls)==2: raise TTSMemoryPause('low')
    opts=dict(voice='',chunk_size=500)
    with pytest.raises(TTSMemoryPause):
        book_jobs.run_audiobook(src,tmp_path/'out',committed_callback=pause,**opts)
    checkpoint=next(pipeline.PROJECT_DIR.glob('*/progress.json'))
    state=json.loads(checkpoint.read_text()); assert state['completed']==2 and state['status']=='paused'
    assert state['performance']['new_chunks']==2 and len(fake_tts)==2
    assert len(list(checkpoint.parent.glob('chunk_*.wav')))==2
    resumed=[]
    book_jobs.run_audiobook(src,tmp_path/'out',committed_callback=lambda:resumed.append(1),**opts)
    final=json.loads(checkpoint.read_text());perf=final['performance']
    assert perf['reused_chunks']==2 and perf['new_chunks']==len(resumed)==len(fake_tts)-2
    assert final['status']=='completed' and perf['merge_seconds']>=0


def test_worker_no_replay_when_source_changed(tmp_path,monkeypatch):
    src=tmp_path/'book.txt';src.write_text('old')
    monkeypatch.setattr('vnvoice.db.get_voice',lambda _:None)
    calls=[]
    def run(*a,**kw):
        calls.append(kw);src.write_text('changed');raise TTSMemoryPause('low')
    monkeypatch.setattr(book_worker,'_run_isolated_once',run)
    monkeypatch.setattr('vnvoice.resource_runtime.memory_snapshot',lambda:{'available':4*2**30})
    monkeypatch.setattr(book_worker.time,'sleep',lambda _:None)
    with pytest.raises(RuntimeError,match='thay đổi'):book_worker.run_isolated_audiobook(src,tmp_path/'out',auto_resume=True)
    assert len(calls)==1 and calls[0]['growth_guard']


def test_signal_checks_not_repeated_for_valid_edited_cache(tmp_path,fake_tts,monkeypatch):
    from vnvoice.audiobook_workspace import chunk_digest
    from vnvoice.narration_intelligence import narration_chunks
    text='Xin chào. '*150
    chunks=narration_chunks(text,500,semantic=True)
    edits=[{'index':2,'original':chunk_digest(chunks[1]),'text':'Bản sửa.'}]
    checks=[]
    def inspect(path,**kw):
        checks.append(str(path));return {'invalid_samples':0,'peak_dbfs':-20}
    monkeypatch.setattr('vnvoice.voice_reference_quality.inspect_reference',inspect)
    kwargs=dict(chunk_size=500,semantic=True,verify_signal=True)
    pipeline.synthesize_long(text,str(tmp_path/'original.wav'),**kwargs)
    pipeline.synthesize_long(text,str(tmp_path/'edited.wav'),segment_edits=edits,**kwargs)
    checks.clear(); before=len(fake_tts)
    pipeline.synthesize_long(text,str(tmp_path/'edited.wav'),segment_edits=edits,**kwargs)
    assert len(checks)==len(chunks) and len(fake_tts)==before
