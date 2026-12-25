from types import SimpleNamespace as NS
from vnvoice import shared_alignment_evidence as ev
from vnvoice.vietnamese_alignment import AlignedWord

def test_cache_budget(tmp_path,monkeypatch):
    monkeypatch.setattr(ev,'_disk_key',lambda k:k)
    monkeypatch.setattr(ev,'MAX_CACHE_ENTRIES',2)
    for k in ['a','b','c']:
        assert ev.save_words(tmp_path,k*64,[AlignedWord(k,0,100)])
    assert len(list(tmp_path.rglob('*.json')))==2
    assert ev.restore_words(tmp_path,'c'*64)

def test_byte_budget(tmp_path,monkeypatch):
    monkeypatch.setattr(ev,'_disk_key',lambda k:k)
    monkeypatch.setattr(ev,'MAX_CACHE_BYTES',600)
    for k in ['a','b','c']:
        assert ev.save_words(tmp_path,k*64,[AlignedWord(k*100,0,100)])
    assert len(list(tmp_path.rglob('*.json')))==1

def test_bad_envelope(tmp_path,monkeypatch):
    monkeypatch.setattr(ev,'_disk_key',lambda k:k)
    key='a'*64
    assert ev.save_words(tmp_path,key,[AlignedWord('a',0,100)])
    path=next(tmp_path.rglob('*.json'))
    for raw in ['[]','null','42','"text"']:
        path.write_text(raw)
        assert ev.restore_words(tmp_path,key) is None

def test_crossing_words_not_matched():
    words=[AlignedWord('previous',0,150),AlignedWord('hello',150,250),AlignedWord('next',250,400)]
    assert ev.evidence_for_cues(words,[NS(start_ms=100,end_ms=250,text='hello')])==([],0)
    assert ev.evidence_for_cues(words,[NS(start_ms=150,end_ms=300,text='hello')])==([],0)
    assert ev.evidence_for_cues(words,[NS(start_ms=150,end_ms=250,text='hello')])==([words[1]],1)

def test_symlink_cache_refused(tmp_path,monkeypatch):
    import pytest
    monkeypatch.setattr(ev,'_disk_key',lambda k:k)
    outside=tmp_path/'outside'; outside.mkdir()
    folder=tmp_path/'subtitle_completion'; folder.mkdir()
    try:
        (folder/'word_evidence').symlink_to(outside,target_is_directory=True)
    except OSError:
        pytest.skip('symlink unavailable')
    assert not ev.save_words(tmp_path,'a'*64,[AlignedWord('a',0,100)])
    assert ev.restore_words(tmp_path,'a'*64) is None
    assert not list(outside.iterdir())

def test_recently_read_entry_retained(tmp_path,monkeypatch):
    import os
    monkeypatch.setattr(ev,'_disk_key',lambda k:k)
    monkeypatch.setattr(ev,'MAX_CACHE_ENTRIES',2)
    for k,stamp in [('a',1),('b',2)]:
        assert ev.save_words(tmp_path,k*64,[AlignedWord(k,0,100)])
        path=next(tmp_path.rglob(k*64+'.json'))
        os.utime(path,(stamp,stamp))
    assert ev.restore_words(tmp_path,'a'*64)
    assert ev.save_words(tmp_path,'c'*64,[AlignedWord('c',0,100)])
    assert ev.restore_words(tmp_path,'a'*64)
    assert ev.restore_words(tmp_path,'b'*64) is None
