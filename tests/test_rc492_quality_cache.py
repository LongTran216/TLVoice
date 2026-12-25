import sqlite3
import numpy as np
from vnvoice.speaker_quality_cache import QualityCache
from vnvoice.speaker_acoustic_fusion import propose
from test_rc482_acoustic_fusion import fixture


def tone(a=.04): return a*np.sin(np.arange(16000)*.1)

def test_cross_session(tmp_path):
    p=tmp_path/'q.db'; a=QualityCache(p); q=a(tone()); b=QualityCache(p)
    assert b(tone())==q and b.hits==1 and b.misses==0
    b(tone(.05)); assert b.misses==1

def test_corrupt_payload(tmp_path):
    p=tmp_path/'q.db'; a=QualityCache(p); q=a(tone())
    with sqlite3.connect(p) as db: db.execute("UPDATE quality SET payload='{}'")
    b=QualityCache(p); assert b(tone())==q and b.misses==1

def test_limit(tmp_path):
    p=tmp_path/'q.db'; a=QualityCache(p,limit=2)
    for v in (.01,.02,.03):a(tone(v))
    with sqlite3.connect(p) as db: assert db.execute('SELECT count(*) FROM quality').fetchone()[0]==2

def test_failure_fallback(tmp_path):
    p=tmp_path/'q.db'; p.write_text('bad database'); a=QualityCache(p)
    assert a(tone())['usable'] and a.errors>0

def test_disabled(tmp_path):
    a=QualityCache(None); assert a(tone())['usable'] and a.stats()==dict(hits=0,misses=0,errors=0)

def test_fusion_unchanged(tmp_path):
    f=fixture(); expected=propose(*f); p=tmp_path/'q.db'; a=propose(*f,quality_cache=QualityCache(p)); b=propose(*f,quality_cache=QualityCache(p))
    assert a['results']==b['results']==expected['results']
    assert b['quality_cache']['hits']>0 and b['quality_cache']['misses']==0
