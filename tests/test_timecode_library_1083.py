from pathlib import Path
from vnvoice.video_tools import Cue
from vnvoice.subtitle_ai import shift_cues
from vnvoice.voice_storage import reconcile_voice_library
from vnvoice import voice_storage
import sqlite3


def test_shift_preserves_content_and_metadata():
    cue = Cue(200, 900, 'Xin chào', 500, 600, True)
    delayed = shift_cues([cue], 150)[0]
    assert (delayed.start_ms, delayed.end_ms, delayed.text, delayed.x, delayed.y, delayed.karaoke) == (350, 1050, 'Xin chào', 500, 600, True)
    assert shift_cues([cue], -500)[0].start_ms == 0


def test_sync_add_and_remove_missing_without_deleting_files(tmp_path, monkeypatch):
    dbpath = tmp_path / 'voice.db'
    library = tmp_path / 'voices'
    library.mkdir()
    def connect():
        conn = sqlite3.connect(dbpath)
        conn.row_factory = sqlite3.Row
        return conn
    monkeypatch.setattr(voice_storage, 'connect', connect)
    with connect() as db:
        db.executescript('CREATE TABLE voices(id INTEGER PRIMARY KEY, name TEXT UNIQUE, reference_path TEXT, notes TEXT, created_at TEXT); CREATE TABLE voice_settings(name TEXT PRIMARY KEY, tags TEXT, settings_json TEXT);')
    file = library / 'sample.wav'
    file.write_bytes(b'RIFF')
    assert reconcile_voice_library(library, remove_missing=True)['added'] == 1
    file.unlink()
    assert reconcile_voice_library(library, remove_missing=True)['removed'] == 1
    with connect() as db:
        assert db.execute('SELECT COUNT(*) FROM voices').fetchone()[0] == 0
    # Missing directory must not erase registered voices.
    library.rmdir()
    try:
        reconcile_voice_library(library, remove_missing=True)
    except FileNotFoundError:
        pass
    else:
        assert False, 'Must not silently reconcile unavailable folders'
