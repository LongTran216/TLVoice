from pathlib import Path
import pytest
from vnvoice.model_manager import WHISPER_MODELS, model_path, inspect_model, inventory, download_whisper, diagnostic

def test_names(tmp_path):
    assert 'large-v3-turbo' in WHISPER_MODELS
    with pytest.raises(ValueError): model_path('../escape', tmp_path)

def test_missing_model(tmp_path):
    state = inspect_model('small', tmp_path)
    assert not state['ready'] and 'model.bin' in state['missing']
    assert len(inventory(tmp_path)) == len(WHISPER_MODELS)

def test_complete_model(tmp_path):
    folder = model_path('small', tmp_path)
    folder.mkdir(parents=True)
    for name in ('model.bin','config.json','tokenizer.json'):
        (folder / name).write_bytes(b'x')
    assert inspect_model('small', tmp_path)['ready']

def test_explicit_network_consent(tmp_path):
    with pytest.raises(PermissionError): download_whisper('small', tmp_path)
    assert not model_path('small', tmp_path).exists()

def test_diagnostic_is_local(tmp_path):
    data = diagnostic(tmp_path)
    assert data['root'] == str(tmp_path.resolve())
    assert len(data['whisper']) == len(WHISPER_MODELS)
