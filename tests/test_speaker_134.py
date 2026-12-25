"""Retired workers must fail before loading any model."""
import json
import sys
import pytest

@pytest.mark.parametrize('engine',['pyannote','speechbrain','unknown'])
def test_retired_worker(tmp_path,monkeypatch,engine):
    from vnvoice import speaker_worker
    request=tmp_path/'request.json'
    request.write_text(json.dumps({'engine':engine}),encoding='utf-8')
    monkeypatch.setattr(sys,'argv',['speaker_worker',str(request)])
    with pytest.raises(ValueError,match='Sherpa'):
        speaker_worker.main()
    assert list(tmp_path.iterdir())==[request]
