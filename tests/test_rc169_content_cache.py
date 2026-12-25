import json
from pathlib import Path
import pytest
from vnvoice import book_jobs, pipeline, narration_content_cache as cache
from test_rc162_document_production import fake_tts, write_wav


def test_cross_document_reuse_and_force(tmp_path, fake_tts, monkeypatch):
    monkeypatch.setenv('HF_HUB_OFFLINE','1')
    monkeypatch.setattr(cache,'local_model_profile',lambda:'model-a')
    monkeypatch.setattr('vnvoice.voice_reference_quality.inspect_reference',lambda *a,**k:{'invalid_samples':0,'peak_dbfs':-20})
    a=tmp_path/'a.txt'; b=tmp_path/'b.txt'
    for p in (a,b): p.write_text('Chương 1\nXin chào thế giới.',encoding='utf8')
    args=dict(voice='',content_cache=True)
    book_jobs.run_audiobook(a,tmp_path/'out',**args)
    assert len(fake_tts)==1
    dest=Path(book_jobs.run_audiobook(b,tmp_path/'out',**args))
    assert len(fake_tts)==1
    assert json.loads((dest/'audiobook.json').read_text())['performance']['content_cache_hits']==1
    book_jobs.run_audiobook(b,tmp_path/'out',chapter_selection='1',regenerate_selection='1',**args)
    assert len(fake_tts)==2
    monkeypatch.setattr(cache,'local_model_profile',lambda:'model-b')
    book_jobs.run_audiobook(a,tmp_path/'out',**args)
    assert len(fake_tts)==3


def test_cache_corruption_and_quota(tmp_path):
    src=tmp_path/'a.wav'; write_wav(src)
    dest=tmp_path/'b.wav'; dest.write_bytes(b'old')
    c=cache.ContentAudioCache(tmp_path/'cache',max_bytes=src.stat().st_size*2,max_entries=1)
    key=cache.content_key('a','voice','','profile')
    assert c.publish(key,src)
    assert c.fetch(key,dest,pipeline._valid_wav)
    assert dest.read_bytes()==src.read_bytes()
    assert not c.publish(cache.content_key('b','voice','','profile'),src)
    p=c.root/(key+'.wav'); data=p.read_bytes(); p.write_bytes(data[:-1]+bytes([data[-1]^1]))
    assert not c.fetch(key,dest,pipeline._valid_wav)
    assert dest.read_bytes()==src.read_bytes()


def test_cache_key_distinguishes_voice_reference_and_model():
    keys={cache.content_key('a',v,r,p) for v in ('a','b') for r in ('1','2') for p in ('x','y')}
    assert len(keys)==8


def test_missing_profile_preserves_legacy_checkpoint(tmp_path,fake_tts,monkeypatch):
    monkeypatch.setenv('HF_HUB_OFFLINE','1')
    monkeypatch.setattr(cache,'local_model_profile',lambda:None)
    src=tmp_path/'a.txt';src.write_text('Xin chào.',encoding='utf8')
    a=book_jobs.run_audiobook(src,tmp_path/'out',voice='')
    b=book_jobs.run_audiobook(src,tmp_path/'out',voice='',content_cache=True)
    assert a==b and len(fake_tts)==1
