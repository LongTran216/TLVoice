import json
from vnvoice import autonomous
from vnvoice.smart_subtitle_removal import find_subtitle_boxes
import pytest

def test_invalid_roi_before_engine_import():
    with pytest.raises(ValueError):
        find_subtitle_boxes(None, bottom_fraction=0)

def test_atomic_windows_sharing_retry(tmp_path, monkeypatch):
    real = autonomous.os.replace
    calls = []
    def replace(src, dst):
        calls.append(1)
        if len(calls) <= 2:
            exc = PermissionError('sharing violation')
            exc.winerror = 32
            raise exc
        return real(src, dst)
    monkeypatch.setattr(autonomous.os, 'replace', replace)
    monkeypatch.setattr(autonomous.time, 'sleep', lambda _: None)
    p = tmp_path / 'state.json'
    autonomous.atomic_json(p, {'ok': True})
    assert len(calls) == 3
    assert json.loads(p.read_text()) == {'ok': True}
    assert list(tmp_path.iterdir()) == [p]
