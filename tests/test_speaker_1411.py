from types import SimpleNamespace
from vnvoice.speaker_compat import install_hub_compat, load_waveform
import pytest

@pytest.mark.parametrize('legacy', [True, False, None, 'example'])
def test_legacy_hub(legacy):
    def modern(repo_id, *, token=None):
        return repo_id, token
    hub = SimpleNamespace(hf_hub_download=modern)
    install_hub_compat(hub)
    install_hub_compat(hub)
    assert hub.hf_hub_download('model', use_auth_token=legacy) == ('model', legacy)
    assert hub.hf_hub_download('model', use_auth_token=legacy, token='explicit') == ('model', 'explicit')

def test_waveform(tmp_path, monkeypatch):
    import numpy as np
    import soundfile as sf
    import sys
    monkeypatch.setitem(sys.modules, 'torch', SimpleNamespace(from_numpy=lambda x:x))
    p = tmp_path/'test.wav'
    sf.write(p, np.zeros((1600,2), dtype='float32'), 16000)
    result = load_waveform(p)
    assert result['waveform'].shape == (2,1600)
    assert result['waveform'].dtype == np.float32
    assert result['sample_rate'] == 16000
