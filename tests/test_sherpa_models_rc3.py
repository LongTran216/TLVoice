from vnvoice import sherpa_models as m
import pytest

def test_shared_root(tmp_path, monkeypatch):
    monkeypatch.setattr(m,'config_file',lambda:tmp_path/'settings.json')
    monkeypatch.delenv('VNVOICE_SHERPA_MODEL_DIR',raising=False)
    root=m.set_root(tmp_path/'shared')
    assert m.model_root()==root
    assert len(m.missing())==2
    with pytest.raises(RuntimeError,match='Cài đặt'): m.require_models()
    for name in m.missing(): (root/name).write_bytes(b'x'*1024)
    assert m.require_models()==root

def test_env_override(tmp_path,monkeypatch):
    monkeypatch.setenv('VNVOICE_SHERPA_MODEL_DIR',str(tmp_path))
    assert m.model_root()==tmp_path
