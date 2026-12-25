"""Exact waveform evidence for the optional Sherpa refinement pass.

Not a cache of speaker labels: clustering and overlap checks always run anew.
"""
from collections import OrderedDict
import hashlib
import os
from pathlib import Path
import json
from importlib.metadata import version, PackageNotFoundError
import numpy as np
from .decoded_audio_cache import digest, check, source_signature
from .source_digest_memo import memoized_digest
from .asr_checkpoint import _checksum, prune_cache
from .emotional_dubbing import atomic_json
from .evidence_lock import evidence_lock
from .cache_telemetry import record as record_cache


def refinement_cache_root():
    """One namespace for exact waveform embeddings across speaker stages."""
    root = Path(os.environ.get('VNVOICE_PORTABLE_ROOT', Path(__file__).resolve().parents[2])).resolve()
    return Path(os.environ.get('VNVOICE_SPEAKER_CACHE', str(root / 'data' / 'speaker_cache'))) / 'refinement'


class EmbeddingCache:
    def __init__(self, root, model, rate, threads, factory):
        self.root = Path(root) if root else None
        self.model = Path(model)
        self.rate, self.factory = rate, factory
        self.engine = None
        self.identity = None
        self.signature = None
        self.active = None
        self.hits = self.misses = 0
        self._recent = OrderedDict()
        self.memory_hits = 0
        if self.root is None or os.environ.get('VNVOICE_DISABLE_SPEAKER_CACHE') == '1':
            return
        try:
            self.signature = self.model_signature(self.model)
            sha, _ = memoized_digest(self.model, source_signature, digest, check, None)
            if self.signature == self.model_signature(self.model):
                self.identity = ['sherpa-refine-v1', version('sherpa-onnx'), sha, rate, threads, 'cpu']
        except (OSError, ValueError, PackageNotFoundError):
            pass

    @staticmethod
    def model_signature(path):
        return source_signature(path)

    def unchanged(self):
        try:
            return self.signature == self.model_signature(self.model)
        except OSError:
            return False

    @staticmethod
    def valid(value):
        try:
            raw = np.asarray(value)
            if raw.ndim != 1 or not 0 < raw.size <= 4096 or raw.dtype.kind not in "fiu":
                return False
            if isinstance(value, (list, tuple)) and any(isinstance(v, (bool, np.bool_)) for v in value):
                return False
            x = raw.astype(np.float64, copy=False)
            if not np.isfinite(x).all():
                return False
            norm = np.linalg.norm(x)
            return bool(np.isfinite(norm) and norm >= 1e-8)
        except (ValueError, TypeError, OverflowError, RecursionError):
            return False

    def _remember(self, key, value):
        if self.valid(value):
            self._recent[key] = tuple(np.asarray(value, dtype=np.float64).tolist())
            self._recent.move_to_end(key)
            if len(self._recent) > 32:
                self._recent.popitem(last=False)

    def _read(self, path, key):
        if self.root.is_symlink() or path.parent.is_symlink() or path.is_symlink():
            return None
        try:
            if path.stat().st_size <= 256*1024:
                data = json.loads(path.read_text(encoding='utf-8'))
                value = data['vector']
                if isinstance(value, list) and self.valid(value) and data['checksum'] == _checksum([key, value]) and self.unchanged():
                    self.hits += 1
                    record_cache('speaker_embedding', 'hit')
                    try: path.touch()
                    except OSError: pass
                    self._remember(key, value)
                    return value
        except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError):
            pass
        return None

    def _infer(self, samples, path=None, key=None):
        if self.identity is not None and not self.unchanged():
            raise RuntimeError('Model embedding đã thay đổi trong khi phân vai')
        self.misses += 1
        record_cache('speaker_embedding', 'miss')
        if self.engine is None:
            self.engine = self.factory(self.model)
        result = self.engine(samples)
        if self.identity is not None and not self.unchanged():
            raise RuntimeError('Model embedding đã thay đổi trong khi phân vai')
        if path is not None and self.valid(result) and not (self.root.is_symlink() or path.parent.is_symlink() or path.is_symlink()):
            value = np.asarray(result, dtype=np.float64).tolist()
            try:
                atomic_json(path, {'vector': value, 'checksum': _checksum([key, value])})
                self.active = path.parent
                record_cache('speaker_embedding', 'store')
            except (OSError, ValueError, TypeError):
                pass
        if key is not None:
            self._remember(key, result)
        return result

    def __call__(self, samples):
        if self.identity is None or not self.unchanged():
            return self._infer(samples)
        x = np.ascontiguousarray(samples)
        key = _checksum([self.identity, x.dtype.str, list(x.shape), hashlib.sha256(memoryview(x).cast('B')).hexdigest()])
        if key in self._recent and self.unchanged():
            self._recent.move_to_end(key)
            self.memory_hits += 1
            self.hits += 1
            record_cache('speaker_embedding', 'hit')
            return list(self._recent[key])
        path = self.root / key / 'evidence.json'
        value = self._read(path, key)
        if value is not None:
            return value
        # Same lock protocol as ASR/CTC. Never hold a lock across samples.
        # Worker admission precedes this lock; no nested model admission here.
        with evidence_lock(self.root, key) as locked:
            if locked:
                value = self._read(path, key)
                if value is not None:
                    return value
            return self._infer(samples, path if locked else None, key)

    def close(self):
        self.engine = None
        self._recent.clear()
        if self.active is not None and not self.root.is_symlink():
            prune_cache(self.root, self.active, max_bytes=16*1024**2, max_entries=512)
