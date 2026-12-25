"""Shared, opt-in unfiltered PCM for speaker and ASR stages (RC260)."""
import shutil
import wave
from pathlib import Path

from .decoded_audio_cache import prepare_audio, check
from .media_integrity import source_signature


def prepare_speaker_wav(source, target, checkpoint_dir, *, ffmpeg=None, cancel=None):
    """Use the existing validated PCM cache, only for the same decoder.

    Recovered AAC is not shared with the speaker pipeline: keep its legacy
    decode policy rather than silently changing its evidence.
    """
    if checkpoint_dir is None:
        return False
    check(cancel)
    if ffmpeg is not None:
        from .runtime_diagnostics import require_executable
        try:
            actual = shutil.which(str(ffmpeg)) or str(ffmpeg)
            if source_signature(actual) != source_signature(require_executable('ffmpeg')):
                return False
        except (OSError, RuntimeError, ValueError):
            return False
    check(cancel)
    try:
        report = prepare_audio(source, target, checkpoint_dir=checkpoint_dir, cancel=cancel)
    except InterruptedError:
        raise
    except (OSError, RuntimeError, ValueError):
        # Preserve the previous speaker decoder for unsupported/corrupt input.
        return False
    if not report or report.get('recovered'):
        Path(target).unlink(missing_ok=True)
        return False
    return True


def wav_to_pcm(wav_path, pcm_path, cancel=None):
    """Copy only PCM frames, not RIFF headers; bounded RAM and exact samples."""
    with wave.open(str(wav_path), 'rb') as wav, open(pcm_path, 'wb') as out:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
            raise ValueError('PCM không hợp lệ')
        remaining = wav.getnframes()
        if remaining <= 0:
            raise ValueError('PCM rỗng')
        while remaining:
            check(cancel)
            count = min(remaining, 524288)
            block = wav.readframes(count)
            if len(block) != count * 2:
                raise ValueError('PCM bị cắt cụt')
            out.write(block)
            remaining -= count
        check(cancel)


def wav_pcm_layout(wav_path, cancel=None):
    """Return byte offset and frame count for a validated mono s16le WAV.

    Use the wave parser rather than assuming a 44-byte header (FFmpeg may
    emit ancillary RIFF chunks). The caller owns the private WAV lifetime.
    """
    check(cancel)
    with open(wav_path, 'rb') as raw, wave.open(raw, 'rb') as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
            raise ValueError('PCM không hợp lệ')
        n = wav.getnframes()
        if n <= 0 or len(wav.readframes(1)) != 2:
            raise ValueError('PCM rỗng hoặc bị cắt cụt')
        offset = raw.tell() - 2
        wav.setpos(n - 1)
        if len(wav.readframes(1)) != 2 or raw.tell() != offset + n * 2:
            raise ValueError('PCM bị cắt cụt')
        check(cancel)
        return offset, n


def pcm_range_digest(path, offset, frames, cancel=None):
    """Hash only the PCM payload, preserving legacy raw PCM cache keys."""
    import hashlib
    check(cancel)
    h = hashlib.sha256()
    remaining = frames * 2
    with open(path, 'rb') as f:
        f.seek(offset)
        while remaining:
            check(cancel)
            block = f.read(min(remaining, 1024**2))
            if not block:
                raise ValueError('PCM bị cắt cụt')
            h.update(block)
            remaining -= len(block)
    check(cancel)
    return h.hexdigest()


from contextlib import contextmanager

@contextmanager
def wav_window_reader(path, cancel=None):
    """Read bounded float32 windows from validated PCM without raw-byte copies.

    Only independent float32 arrays escape the mapping. The caller must keep
    the WAV unchanged during the context (private staging or source checks).
    """
    import mmap
    import numpy as np
    offset, frames = wav_pcm_layout(path, cancel)
    with open(path, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mapped:
        if offset + frames * 2 > len(mapped):
            raise ValueError('PCM bị cắt cụt')
        def read(start, end):
            check(cancel)
            if type(start) is not int or type(end) is not int or not 0 <= start < end or end * 16 > frames:
                return np.empty(0, dtype=np.float32)
            out = np.frombuffer(mapped, dtype='<i2', count=(end-start)*16,
                                offset=offset+start*32).astype(np.float32)
            out /= np.float32(32768)
            check(cancel)
            return out
        yield read
