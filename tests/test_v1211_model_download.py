from pathlib import Path
import pytest
from vnvoice import model_manager as mm


def test_explicit_consent(tmp_path):
    with pytest.raises(PermissionError):
        mm.download_whisper('small', tmp_path)
    assert not (tmp_path / 'models').exists()


def test_invalid_name(tmp_path):
    with pytest.raises(ValueError):
        mm.inspect_model('../../outside', tmp_path)


def test_local_status_never_downloads(tmp_path):
    status = mm.download_status('small', tmp_path)
    assert status['percent'] is None
    assert status['total_bytes'] is None
    assert not status['ready']
    assert not status['downloading']


def test_ready_model_does_not_access_network(tmp_path):
    target = mm.model_path('small', tmp_path)
    target.mkdir(parents=True)
    for filename in ('model.bin', 'config.json', 'tokenizer.json'):
        (target / filename).write_bytes(b'dummy')
    result = mm.download_whisper('small', tmp_path, allow_network=True)
    assert result['ready']
