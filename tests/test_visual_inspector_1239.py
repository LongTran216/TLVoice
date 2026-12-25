from vnvoice.visual_inspector import sample_times,inspect_visual
import pytest

def test_sample_times():
    assert sample_times(70,6)==[10,20,30,40,50,60]
def test_unknown_duration():
    assert sample_times(0,6)==[0]
def test_invalid_samples():
    with pytest.raises(ValueError):sample_times(100,31)
def test_missing_source(tmp_path):
    with pytest.raises(FileNotFoundError):inspect_visual(tmp_path/'missing.mp4')
