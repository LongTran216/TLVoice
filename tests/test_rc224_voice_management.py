import sqlite3
from pathlib import Path
import pytest
from vnvoice import voice_storage as v
from vnvoice.subtitle_dubbing import plan_cue_timing
from vnvoice.video_tools import Cue

@pytest.fixture
def database(tmp_path, monkeypatch):
    path=tmp_path/'voices.db'
    def connect():
        db=sqlite3.connect(path);db.row_factory=sqlite3.Row;return db
    monkeypatch.setattr(v,'connect',connect)
    with connect() as db:
        db.executescript('CREATE TABLE voices(id INTEGER PRIMARY KEY,name TEXT,reference_path TEXT); CREATE TABLE voice_settings(name TEXT PRIMARY KEY);')
    return connect

def test_remove_only_confirmed_missing(tmp_path,database):
    ready=tmp_path/'ready.wav';ready.write_bytes(b'voice')
    rows=[{'id':i,'name':name,'reference_path':str(tmp_path/file)} for i,name,file in [(1,'old','old.wav'),(2,'ready','ready.wav'),(3,'changed','changed.wav'),(4,'unselected','unselected.wav')]]
    with database() as db:
        db.executemany('INSERT INTO voices VALUES(:id,:name,:reference_path)',rows)
        db.executemany('INSERT INTO voice_settings VALUES(:name)',rows)
        db.execute('UPDATE voices SET reference_path=? WHERE id=3',(str(ready),))
    assert v.remove_missing_voice_records(rows[:3])==['old']
    assert ready.read_bytes()==b'voice'
    with database() as db:
        assert [r[0] for r in db.execute('SELECT id FROM voices ORDER BY id')]==[2,3,4]
        assert db.execute("SELECT COUNT(*) FROM voice_settings WHERE name='old'").fetchone()[0]==0

def test_restored_and_unavailable_sources(tmp_path,database,monkeypatch):
    row={'id':1,'name':'voice','reference_path':str(tmp_path/'restored.wav')}
    with database() as db: db.execute('INSERT INTO voices VALUES(:id,:name,:reference_path)',row)
    assert v.voice_reference_status(row['reference_path'])=='missing'
    Path(row['reference_path']).write_bytes(b'x')
    assert v.remove_missing_voice_records([row])==[]
    def inaccessible(self): raise PermissionError('offline')
    monkeypatch.setattr(Path,'stat',inaccessible)
    assert v.voice_reference_status(row['reference_path'])=='unavailable'
    assert v.remove_missing_voice_records([row])==[]

@pytest.mark.parametrize('duration',[float('nan'),float('inf'),-1])
def test_invalid_timing_target(duration):
    with pytest.raises(ValueError): plan_cue_timing([Cue(0,500,'x')],[300],duration)

def test_removed_tab_and_management_wiring():
    source=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()
    assert "build_page('Audio subtitles', self._subtitle_tab)" not in source
    assert "build_page('Documents', self._docs_tab)" in source
    assert "build_page('Video editor', self._video_tab)" in source
    assert 'self._remove_missing_voices(False)' in source
    assert 'self._remove_missing_voices(True)' in source
