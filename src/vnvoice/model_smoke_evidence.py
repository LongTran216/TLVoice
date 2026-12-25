"""Strict shared model smoke evidence (not speech-quality certification)."""
import hashlib
import math
from pathlib import Path


def positive(value):
    try:
        return type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        return False


def valid_metrics(metrics, engine):
    if not isinstance(metrics, dict):
        return False
    if engine == 'tts':
        return (positive(metrics.get('duration')) and
                type(metrics.get('sample_rate')) is int and metrics['sample_rate'] > 0)
    if engine not in ('asr', 'sherpa'):
        return False
    count = metrics.get('segments' if engine == 'asr' else 'turns')
    return (type(count) is int and count > 0 and
            positive(metrics.get('speech_seconds')) and metrics['speech_seconds'] <= 30.1)


def speech_sha256(path):
    """Hash actual bytes, detecting ordinary source mutation during reading."""
    path = Path(path)
    def signature():
        s = path.stat()
        return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns
    before = signature()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if signature() != before:
        raise RuntimeError('Speech fixture changed while hashing')
    return digest


def valid_source_result(data, engine, model, version, digest):
    return (isinstance(data, dict) and type(data.get('schema')) is int and data['schema'] == 1
            and data.get('version') == version and data.get('frozen') is False
            and data.get('engine') == engine and data.get('model') == model
            and isinstance(digest, str) and len(digest) == 64
            and all(ch in '0123456789abcdef' for ch in digest)
            and data.get('speech_sha256') == digest and data.get('status') == 'passed'
            and positive(data.get('seconds')) and valid_metrics(data.get('metrics'), engine))
