from threading import Event
from vnvoice.voice_scan_worker import VoiceScanWorker, scan_snapshot
from vnvoice.gui_task_runtime import gui_task_scope
from vnvoice.quality_center import recent
import pytest


def test_scan_single_flight_and_stale():
    entered, release = Event(), Event()
    def scan(directory):
        entered.set(); assert release.wait(3); return directory
    worker = VoiceScanWorker(scan)
    assert worker.start('old') and entered.wait(2)
    assert not worker.start('new')
    assert worker.poll('old') is None
    worker.invalidate()
    release.set()
    worker.pending[2].result(3)
    assert worker.poll('old') is None
    assert worker.start('new')
    worker.pending[2].result(3)
    assert worker.poll('new') == 'new'


def test_scan_directory_change():
    worker = VoiceScanWorker(lambda path: path)
    worker.start('old'); worker.pending[2].result(3)
    assert worker.poll('new') is None


def test_scan_failure_recoverable():
    def fail(path): raise OSError('offline')
    worker = VoiceScanWorker(fail); worker.start('x')
    with pytest.raises(OSError): worker.pending[2].result(3)
    with pytest.raises(OSError): worker.poll('x')
    assert worker.pending is None


def test_scan_snapshot(tmp_path):
    (tmp_path/'a.wav').write_bytes(b'abc')
    (tmp_path/'ignore.txt').write_text('x')
    signature, snapshot = scan_snapshot(tmp_path)
    assert signature[1][0][:2] == ('a.wav',3)
    assert snapshot[1] == [tmp_path/'a.wav']


def test_execution_time_breakdown(tmp_path):
    with gui_task_scope('test',tmp_path): pass
    m=recent(tmp_path/'projects'/'quality_reports')[0]['metrics']
    assert m['admission_wait_seconds'] >= 0
    assert m['work_seconds'] >= 0
    assert m['elapsed_seconds'] + .002 >= m['work_seconds'] + m['admission_wait_seconds']
