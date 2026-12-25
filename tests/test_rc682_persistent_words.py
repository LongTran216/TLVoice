from types import SimpleNamespace as NS
from vnvoice import shared_alignment_evidence as ev
from vnvoice.vietnamese_alignment import AlignedWord

def test_roundtrip_and_invalidation(tmp_path,monkeypatch):
    monkeypatch.setattr(ev,'_disk_key',lambda k: k)
    key='a'*64
    words=[AlignedWord('你好',100,700)]
    assert ev.save_words(tmp_path,key,words)
    assert ev.restore_words(tmp_path,key)==words
    assert ev.restore_words(tmp_path,'b'*64) is None
    path=next(tmp_path.rglob('*.json'))
    path.write_text('{}')
    assert ev.restore_words(tmp_path,key) is None

def test_bad_data(tmp_path,monkeypatch):
    monkeypatch.setattr(ev,'_disk_key',lambda k:k)
    key='a'*64
    assert ev.save_words(tmp_path,key,[AlignedWord('a',100,200)])
    assert not ev.save_words(tmp_path,key,[AlignedWord('a',200,100)])
    assert ev.restore_words(tmp_path,key)==[AlignedWord('a',100,200)]

def test_selective_cues():
    words=[AlignedWord('你',100,200),AlignedWord('好',200,300),AlignedWord('世界',400,600)]
    cues=[NS(start_ms=0,end_ms=350,text='你好！'),NS(start_ms=400,end_ms=600,text='edited')]
    assert ev.evidence_for_cues(words,cues)==(words[:2],1)
    cues[0].end_ms=250
    assert ev.evidence_for_cues(words,cues)==([],0)

def test_versioned_disk_key(monkeypatch):
    import importlib.metadata as md
    monkeypatch.setattr(md,'version',lambda name:'1')
    a=ev._disk_key(('source','model'))
    assert len(a)==64
    monkeypatch.setattr(md,'version',lambda name:'2')
    assert ev._disk_key(('source','model'))!=a
