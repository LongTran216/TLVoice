import pytest
from vnvoice import preview_cache as pc
from vnvoice.ocr_timing import refine_rows
from vnvoice.speaker_quality import _union_duration, assess_cues
from types import SimpleNamespace as NS


def test_preview_deep_json_recovers(tmp_path, monkeypatch):
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE', str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE', raising=False)
    source=tmp_path/'media'; source.write_bytes(b'a'); calls=[]
    @pc.persistent_preview('viewport-audio')
    def extract(*args):
        calls.append(1); return [.2,.4]
    assert extract(source,1)==[.2,.4]
    target=next((tmp_path/'cache').glob('*.json'))
    target.write_text('['*2000+'0'+']'*2000)
    assert extract(source,1)==[.2,.4]
    assert extract(source,1)==[.2,.4] and len(calls)==2


def test_ocr_without_checkpoint_does_not_serialize(monkeypatch):
    import hashlib
    def fail(*a, **kw): pytest.fail('unnecessary hashing')
    monkeypatch.setattr(hashlib,'sha256',fail)
    rows=[dict(start_ms=0,end_ms=1000,text='hello')]
    out,stats=refine_rows(rows,1,4,lambda *a: ())
    assert out==rows and stats['boundaries']==0


def test_ocr_dense_boundary_equivalence(tmp_path):
    rows=[dict(start_ms=0,end_ms=1000,text='a') for _ in range(100)]
    def window(start,length,rate):
        for i in range(round(length*rate)):
            yield i,'a' if start+i/rate<.92 else '',.99
    a,sa=refine_rows(rows,2,4,window)
    b,sb=refine_rows(rows,2,4,window,checkpoint=tmp_path/'cp.json')
    assert a==b and sa==sb


def test_single_speaker_support():
    assert _union_duration([(10,50)])==40
    cue=NS(start_ms=0,end_ms=1000)
    turn=NS(start_ms=0,end_ms=1000,speaker='A',support_score=.9)
    result=assess_cues([cue],[turn])[0]
    assert result.speaker=='A' and result.score==.9 and not result.overlap and not result.ambiguous
