from pathlib import Path
from vnvoice.paths import output_path

def test_adds_missing_extension_and_creates_parent(tmp_path):
    target = output_path(tmp_path / 'new_folder' / 'voice', '.wav')
    assert target.name == 'voice.wav'
    assert target.parent.is_dir()

def test_replaces_wrong_extension_for_operation(tmp_path):
    target = output_path(tmp_path / 'voice.mp3', '.wav')
    assert target.name == 'voice.wav'

def test_existing_directory_gets_default_filename(tmp_path):
    folder = tmp_path / 'exports'
    folder.mkdir()
    target = output_path(folder, '.wav')
    assert target == folder / 'output.wav'
