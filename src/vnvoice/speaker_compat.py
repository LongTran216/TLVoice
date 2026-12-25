"""Worker-local compatibility for legacy SpeechBrain and modern Hub APIs."""
from functools import wraps
import inspect


def install_hub_compat(hub=None):
    if hub is None:
        import huggingface_hub as hub
    original = hub.hf_hub_download
    if getattr(original, '_vnvoice_compat', False):
        return
    parameters = inspect.signature(original).parameters
    if 'use_auth_token' in parameters:
        return
    @wraps(original)
    def download(*args, **kwargs):
        if 'use_auth_token' in kwargs:
            legacy = kwargs.pop('use_auth_token')
            kwargs.setdefault('token', legacy)
        # Hub 1.x+ removed these legacy cache controls.
        for name in ('local_dir_use_symlinks', 'resume_download'):
            if name not in parameters:
                kwargs.pop(name, None)
        return original(*args, **kwargs)
    download._vnvoice_compat = True
    hub.hf_hub_download = download


def load_waveform(path):
    import numpy as np
    import soundfile as sf
    import torch
    audio, rate = sf.read(path, dtype='float32', always_2d=True)
    if rate <= 0 or not audio.size or not np.isfinite(audio).all():
        raise ValueError('WAV không hợp lệ hoặc không có dữ liệu âm thanh.')
    return {'waveform': torch.from_numpy(np.ascontiguousarray(audio.T)), 'sample_rate': int(rate)}
