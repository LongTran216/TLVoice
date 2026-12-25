from pathlib import Path
from vnvoice.model_manager import inspect_model, WHISPER_MODELS

def test_missing_model_not_ready(tmp_path):
    result = inspect_model('large-v3-turbo', tmp_path)
    assert not result['ready']
    assert 'model.bin' in result['missing']

def test_complete_model_ready(tmp_path):
    p = tmp_path/'models'/'whisper'/'large-v3-turbo'
    p.mkdir(parents=True)
    for f in ('model.bin','config.json','tokenizer.json'):
        (p/f).write_bytes(b'x')
    assert inspect_model('large-v3-turbo',tmp_path)['ready']

def test_all_supported_model_names():
    assert 'large-v3-turbo' in WHISPER_MODELS and 'large-v3' in WHISPER_MODELS
