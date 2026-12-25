"""Release smoke must fail closed on malformed evidence (native FFmpeg, fake inference)."""
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import types
import pytest
ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture
def fixture(tmp_path, monkeypatch):
    import numpy as np
    import soundfile as sf
    from vnvoice import db, model_manager, runtime_diagnostics, sherpa_models
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        pytest.skip('FFmpeg required')
    monkeypatch.setattr(db, 'init_db', lambda: None)
    monkeypatch.setattr(runtime_diagnostics, 'configure_ffmpeg', lambda: None)
    monkeypatch.setattr(runtime_diagnostics, 'require_executable', lambda name: ffmpeg)
    monkeypatch.setattr(model_manager, 'inspect_model', lambda *a: {'ready':True,'path':str(tmp_path)})
    monkeypatch.setattr(sherpa_models, 'require_models', lambda *a: tmp_path)
    speech = tmp_path/'speech.wav'
    sf.write(speech, np.sin(np.arange(16000)*.03)*.2, 16000)
    return speech

@pytest.mark.parametrize('bad', [(0, 2, 'bad'), (float('nan'), .5, 'bad'), (False, .5, 'bad'), (.6, .5, 'bad'), (.3, .5, None), (.3, 2, '')])
def test_mixed_asr_output_rejected(fixture, tmp_path, monkeypatch, bad):
    from vnvoice.model_smoke import run_model_smoke
    class FakeWhisper:
        def __init__(self, *a, **k): pass
        def transcribe(self, *a, **k):
            return iter(types.SimpleNamespace(start=x,end=y,text=t) for x,y,t in [(0,.2,'good'),bad]), None
    monkeypatch.setitem(sys.modules,'faster_whisper',types.SimpleNamespace(WhisperModel=FakeWhisper))
    with pytest.raises(RuntimeError, match='Invalid ASR'):
        run_model_smoke('asr',str(fixture),'small',tmp_path)

@pytest.mark.parametrize('bad', [[False,200,'Speaker'],[0,200,'   '],[0,float('nan'),'Speaker'],None])
def test_malformed_speaker_output_rejected(fixture,tmp_path,monkeypatch,bad):
    from vnvoice import model_smoke,sherpa_speaker
    def fake(req):
        Path(req['output']).write_text(json.dumps({'turns':[[0,100,'A'],bad]}))
    monkeypatch.setattr(sherpa_speaker,'run',fake)
    with pytest.raises(RuntimeError,match='Invalid or missing speaker turns'):
        model_smoke.run_model_smoke('sherpa',str(fixture),'small',tmp_path)

def test_silent_source_rejected_before_inference(fixture,tmp_path,monkeypatch):
    import numpy as np
    import soundfile as sf
    from vnvoice import model_smoke,sherpa_speaker
    sf.write(fixture,np.zeros(16000),16000)
    def fake(req):
        pytest.fail('Inference called on silent input')
    monkeypatch.setattr(sherpa_speaker,'run',fake)
    with pytest.raises(RuntimeError,match='silent speech'):
        model_smoke.run_model_smoke('sherpa',str(fixture),'small',tmp_path)

def test_inventory_ignores_unsupported_whisper_directory(tmp_path):
    spec = importlib.util.spec_from_file_location('verify_rc1022',ROOT/'portable_build/verify_portable.py')
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    folder=tmp_path/'models/whisper/unknown';folder.mkdir(parents=True)
    for name in ('model.bin','config.json','tokenizer.json'):
        (folder/name).write_bytes(b'fixture')
    assert 'complete Whisper model' in module.verify(tmp_path, models_only=True)
    folder.rename(folder.parent/'small')
    assert 'complete Whisper model' not in module.verify(tmp_path, models_only=True)

def test_explicit_offline_build_contract():
    text=(ROOT/'portable_build/build_portable.ps1').read_text()
    for token in ('[switch]$OfflineBuild', '$SkipModelDownload = $true', "'--offline'", "'--no-python-downloads'", "$env:UV_OFFLINE = '1'", "$env:UV_PYTHON_DOWNLOADS = 'never'"):
        assert token in text
    assert text.index('if ($OfflineBuild)') < text.index('& uv @syncArgs')
