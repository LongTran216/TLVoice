import json
from pathlib import Path
from unittest.mock import patch
from vnvoice.speaker_progress import write_progress


def test_progress_atomic(tmp_path):
    p = tmp_path / 'progress.json'
    assert write_progress(p, 2, 10, 'Đang phân vai')
    assert json.loads(p.read_text(encoding='utf-8')) == {'done': 2, 'total': 10, 'stage': 'Đang phân vai'}
    assert not list(tmp_path.glob('*.tmp'))


def test_locked_progress_is_nonfatal(tmp_path):
    p = tmp_path / 'progress.json'
    p.write_text('{"old":true}', encoding='utf-8')
    with patch('vnvoice.speaker_progress.os.replace', side_effect=PermissionError(5, 'Access denied')):
        assert write_progress(p, 1, 2, 'running', retries=2, delay=0) is False
    assert json.loads(p.read_text(encoding="utf-8")) == {'old': True}
    assert not list(tmp_path.glob('*.tmp'))


def test_no_progress_path():
    assert write_progress(None, 1, 1, 'ok') is False
