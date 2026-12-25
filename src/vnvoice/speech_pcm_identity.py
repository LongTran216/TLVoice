"""Exact mono 16 kHz s16le evidence identity, independent of RIFF metadata.

Each consumer hashes the PCM decoded by its own reader. No resampling,
normalization or fuzzy comparison. Keep raw-file and PCM memo namespaces apart.
"""
from hashlib import sha256
import wave

from .decoded_audio_cache import source_signature, check
from .source_digest_memo import memoized_digest

_BLOCK = 262144


def wave_digest(path, cancel=None):
    check(cancel)
    h = sha256()
    with wave.open(str(path), 'rb') as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1, 2, 16000):
            raise ValueError('PCM cần mono s16le 16 kHz')
        frames = f.getnframes()
        if frames <= 0:
            raise ValueError('PCM rỗng')
        remaining = frames
        while remaining:
            check(cancel)
            n = min(remaining, _BLOCK)
            block = f.readframes(n)
            if len(block) != n * 2:
                raise ValueError('PCM bị cắt cụt')
            h.update(block)
            remaining -= n
    check(cancel)
    return h.hexdigest(), frames


def soundfile_digest(path, cancel=None):
    """Sherpa uses libsndfile; hash the exact integer samples that it decodes."""
    import soundfile as sf
    check(cancel)
    h = sha256()
    with sf.SoundFile(str(path)) as f:
        if (f.channels, f.subtype, f.samplerate) != (1, 'PCM_16', 16000) or f.format not in ('WAV', 'WAVEX', 'RF64'):
            raise ValueError('PCM cần mono s16le 16 kHz')
        frames = f.frames
        if frames <= 0:
            raise ValueError('PCM rỗng')
        remaining = frames
        while remaining:
            check(cancel)
            n = min(remaining, _BLOCK)
            block = f.read(n, dtype='int16', always_2d=False)
            if len(block) != n:
                raise ValueError('PCM bị cắt cụt')
            h.update(block.astype('<i2', copy=False).tobytes())
            remaining -= n
    check(cancel)
    return h.hexdigest(), frames


def decoder_identity(decoder):
    if decoder == 'wave':
        return ('wave-s16le-v1',)
    if decoder == 'soundfile':
        import soundfile as sf
        return ('soundfile-s16le-v1', sf.__version__, sf.__libsndfile_version__)
    raise ValueError('PCM decoder không hỗ trợ')


def identity(path, cancel=None, *, decoder='wave'):
    """Return (SHA-256, frames), with cancellation and file-change validation."""
    stamp = decoder_identity(decoder)
    digest = wave_digest if decoder == 'wave' else soundfile_digest
    result, _ = memoized_digest(path, source_signature, digest, check, cancel,
                                namespace=stamp)
    return result
