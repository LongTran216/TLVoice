import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from vnvoice.model_manager import inspect_model, download_whisper
from vnvoice.subtitle_ai import clean_transcription_segments
from types import SimpleNamespace
import pytest

def test_missing_model_never_downloads(tmp_path):
    info = inspect_model('small', tmp_path)
    assert not info['ready']
    with pytest.raises(PermissionError):
        download_whisper('small', tmp_path)

def test_model_inventory_counts_bytes(tmp_path):
    d = tmp_path/'models'/'whisper'/'small'
    d.mkdir(parents=True)
    for name in ('model.bin','config.json','tokenizer.json'):
        (d/name).write_bytes(b'abc')
    info = inspect_model('small', tmp_path)
    assert info['ready'] and info['bytes'] == 9

def test_clean_segments_from_generator():
    segs = (SimpleNamespace(start=i, end=i+0.7, text=f' câu {i}', words=[]) for i in (0, 1))
    cues = clean_transcription_segments(segs)
    assert len(cues) == 2
