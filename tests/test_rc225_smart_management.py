import sqlite3
import pytest
from vnvoice import voice_storage as v
from vnvoice.subtitle_dubbing import plan_cue_timing
from vnvoice.video_tools import Cue

@pytest.fixture
def library(tmp_path, monkeypatch):
    root = tmp_path / 'library'; root.mkdir()
    def connect():
        db = sqlite3.connect(tmp_path / 'db.sqlite'); db.row_factory = sqlite3.Row; return db
    monkeypatch.setattr(v, 'connect', connect)
    with connect() as db:
        db.executescript('CREATE TABLE voices(id INTEGER PRIMARY KEY, name TEXT UNIQUE, reference_path TEXT, notes TEXT, created_at TEXT); CREATE TABLE voice_settings(name TEXT PRIMARY KEY);')
    return root, connect

def test_ambiguous_repair_never_assigns(library):
    root, connect = library
    (root/'same.wav').write_bytes(b'x')
    with connect() as db:
        db.executemany('INSERT INTO voices(id,name,reference_path) VALUES(?,?,?)', [(1,'a',str(root/'a'/'same.wav')),(2,'b',str(root/'b'/'same.wav'))])
    preview = v.plan_voice_library_sync(root)
    result = v.reconcile_voice_library(root)
    assert preview['ambiguous'] == result['ambiguous'] == ['a','b']
    assert result['updated'] == result['added'] == 0

def test_unavailable_never_removed(library, monkeypatch):
    root, connect = library
    with connect() as db:
        db.execute('INSERT INTO voices(id,name,reference_path) VALUES(1,?,?)', ('a',str(root/'a.wav')))
    monkeypatch.setattr(v,'voice_reference_status',lambda p:'unavailable')
    assert v.plan_voice_library_sync(root, remove_missing=True)['remove'] == []
    assert v.reconcile_voice_library(root, remove_missing=True)['removed'] == 0

def test_snapshot_reuses_scan(library, monkeypatch):
    root, _ = library
    (root/'a.wav').write_bytes(b'x')
    snapshot = (root,v.scan_voice_library(root))
    def fail(*args): raise AssertionError('duplicate directory scan')
    monkeypatch.setattr(v,'scan_voice_library',fail)
    assert v.reconcile_voice_library(root,snapshot=snapshot)['added'] == 1

@pytest.mark.parametrize('end',[float('nan'),float('inf'),0,-1])
def test_invalid_cue_end(end):
    with pytest.raises(ValueError): plan_cue_timing([Cue(0,end,'x')],[100],1000)
