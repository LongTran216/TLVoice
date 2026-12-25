"""Explicit packaged-model smoke; no GUI, downloads or release certification."""
import json
import os
from pathlib import Path
import sys
import time
import tempfile


def main():
    from . import __version__
    from .model_manager import WHISPER_MODELS
    from .autonomous import atomic_json
    request = Path(sys.argv[1]).resolve()
    folder = request.parent
    result = folder / 'result.json'
    if result.exists():
        return 2
    data = json.loads(request.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or set(data) != {'engine', 'speech', 'model'} or not all(isinstance(v,str) for v in data.values()):
        return 2
    engine, model = data['engine'], data['model']
    if engine not in ('tts','asr','sherpa') or model not in WHISPER_MODELS:
        return 2
    speech = Path(data['speech']).resolve()
    if not speech.is_file() or speech.suffix.lower() != '.wav':
        return 2
    # Before importing the smoke runtime (which initializes the app DB).
    os.environ.update(VNVOICE_DATA_DIR=str(folder/'profile'), HF_HUB_OFFLINE='1',
                      TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1',
                      VNVOICE_INSTALL_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      PYTHON_KEYRING_BACKEND='keyring.backends.null.Keyring')
    frozen = bool(getattr(sys, 'frozen', False))
    root = Path(sys.executable).resolve().parent if frozen else None
    if frozen:
        hub = str(root/'models/hf_home/hub')
        os.environ.update(HF_HOME=str(root/'models/hf_home'), HF_HUB_CACHE=hub,
                          HUGGINGFACE_HUB_CACHE=hub, TRANSFORMERS_CACHE=hub)
    report = {'schema': 1, 'version': __version__, 'frozen': frozen,
              'engine': engine, 'model': model, 'status': 'failed'}
    started = time.monotonic()
    try:
        from .model_smoke import run_model_smoke
        with tempfile.TemporaryDirectory(prefix='media-', dir=folder) as scratch:
            report['metrics'] = run_model_smoke(engine, str(speech), model, scratch, portable_root=root)
        report['status'] = 'passed'
    except Exception as exc:
        report['error'] = f'{type(exc).__name__}: {exc}'
    report['seconds'] = time.monotonic() - started
    atomic_json(result, report)
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
