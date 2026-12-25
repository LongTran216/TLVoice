import wave
import threading
import pytest
from vnvoice import narration_quality, book_worker
from vnvoice.tts_memory import TTSMemoryPause


def wav(path, seconds):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,8000,0,'NONE','')); f.writeframes(b'\x00\x01'*int(8000*seconds))
    return str(path)


def test_screen_and_selective_mapping(tmp_path,monkeypatch):
    paths=[wav(tmp_path/'a.wav',2),wav(tmp_path/'b.wav',.1),wav(tmp_path/'c.wav',2)]
    chunks=['Một câu đọc đủ dài.','Một câu đọc rất dài bất thường.','Một câu khác bình thường.']
    calls=[]
    def review(text, audio, **kw):
        calls.extend(audio)
        return {'model':'mock','chunks':[{'chunk':1,'cer':.5,'review':True}]}
    monkeypatch.setattr('vnvoice.speech_verification.review_chunks',review)
    result=narration_quality.review_narration(chunks,paths,selective_asr=True)
    assert calls==[paths[1]] and result['asr_checked']==1
    assert result['chunks'][1]['asr']['chunk']==2
    assert 'asr' not in result['chunks'][0]


def test_no_asr_when_disabled(tmp_path):
    report=narration_quality.review_narration(['x'*80],[wav(tmp_path/'a.wav',.1)])
    assert report['flagged']==1 and report['asr_checked']==0


def test_cancel_screen(tmp_path):
    stop=threading.Event();stop.set()
    with pytest.raises(InterruptedError): narration_quality.screen_chunks(['x'],[wav(tmp_path/'a.wav',1)],cancel=stop)


def test_worker_resume_once(monkeypatch,tmp_path):
    source=tmp_path/"book.txt"; source.write_text("book")
    monkeypatch.setattr("vnvoice.db.get_voice",lambda _:None)
    calls=[]
    def run(*a,**kw):
        calls.append(kw)
        if len(calls)==1: raise TTSMemoryPause('low')
        return 'done'
    monkeypatch.setattr(book_worker,'_run_isolated_once',run)
    monkeypatch.setattr('vnvoice.resource_runtime.memory_snapshot',lambda:{'available':4*2**30})
    monkeypatch.setattr(book_worker.time,'sleep',lambda _:None)
    assert book_worker.run_isolated_audiobook(source,'b',auto_resume=True)=='done'
    assert len(calls)==2


def test_worker_no_replay_regeneration(monkeypatch):
    def run(*a,**kw): raise TTSMemoryPause('low')
    monkeypatch.setattr(book_worker,'_run_isolated_once',run)
    with pytest.raises(TTSMemoryPause):book_worker.run_isolated_audiobook('a','b',auto_resume=True,regenerate_selection='1')

from test_rc162_document_production import fake_tts

def test_book_review_reuses_raw_chunks(tmp_path, fake_tts, monkeypatch):
    import json
    from pathlib import Path
    from vnvoice import book_jobs, pipeline
    src=tmp_path/'book.txt'; src.write_text('Chương 1\nMột đoạn văn bản khá dài.',encoding='utf8')
    monkeypatch.setattr('vnvoice.voice_reference_quality.inspect_reference',lambda *a,**kw:{'invalid_samples':0,'peak_dbfs':-20})
    normal=book_jobs.run_audiobook(src,tmp_path/'out',voice='')
    calls=len(fake_tts)
    reviewed=book_jobs.run_audiobook(src,tmp_path/'out',voice='',narration_review=True)
    assert normal!=reviewed and len(fake_tts)==calls
    reports=list(pipeline.PROJECT_DIR.glob('*/narration-quality.json'))
    assert len(reports)==1 and json.loads(reports[0].read_text())['flagged']==1
    assert json.loads((Path(reviewed)/'audiobook.json').read_text())['narration_review']
