"""Opt-in, local, bounded audio reuse for exact narration inputs.

A local HF inventory is a conservative namespace, not a proof of the weights
actually mapped by a third-party SDK. Use only with a verified offline inventory.
No existing project/checkpoint files are deleted or hard-linked.
"""
from contextlib import contextmanager
from hashlib import sha256
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import re
import stat
import tempfile

POLICY = 'narration-content-v2'
CACHE_DIRECTORY = '.' + POLICY
MAX_BYTES = 1024**3
MAX_ENTRIES = 2048


def digest_file(path, cancel=None):
    h = sha256()
    with Path(path).open('rb') as stream:
        while True:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã dừng kiểm tra cache audio')
            block = stream.read(1024*1024)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def copy_digest(source, dest, cancel=None):
    """Copy and hash in one bounded pass; cancellation leaves staging only."""
    h = sha256()
    with Path(source).open('rb') as inp, Path(dest).open('wb') as out:
        while True:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã dừng sao chép cache audio')
            block = inp.read(1024*1024)
            if not block: break
            out.write(block)
            h.update(block)
    return h.hexdigest()


def _digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


def _adapter_digest():
    # Preserve the exact profile hash. Only memoize the small adapter digest;
    # always enumerate HF refs/snapshots anew, including deletions and additions.
    from .source_digest_memo import memoized_digest
    from .media_integrity import source_signature
    return memoized_digest(Path(__file__).with_name('engine.py'), source_signature,
                           digest_file, lambda _: None, None)[0]


def local_model_profile():
    """Identify the local cached Turbo inventory without loading models/network.

    Include all HF model snapshots and refs, since SDK codec assets can live in
    another repository. Bound traversal, fail closed on missing/unknown assets.
    Snapshot revisions and file metadata are used, not full multi-GB weight hashes.
    """
    try:
        versions = [metadata.version(n) for n in ('vieneu', 'onnxruntime')]
        home = Path(os.environ.get('HF_HOME') or (Path(os.environ.get('XDG_CACHE_HOME') or Path.home()/'.cache')/'huggingface'))
        hub = Path(os.environ.get('HF_HUB_CACHE') or os.environ.get('HUGGINGFACE_HUB_CACHE') or home/'hub').resolve()
        if not hub.is_dir():
            return None
        records = []
        turbo_ready = False
        for repo in sorted(hub.glob('models--*')):
            if not repo.is_dir():
                continue
            for ref in sorted((repo/'refs').rglob('*')):
                try:
                    ref_stat = ref.stat()
                except FileNotFoundError:
                    # A disappearing inventory entry cannot authorize reuse.
                    return None
                if stat.S_ISREG(ref_stat.st_mode):
                    if ref_stat.st_size > 1024: return None
                    records.append((str(ref.relative_to(hub)), ref.read_text(encoding='utf-8').strip()))
                    if len(records)>4096: return None
            for snapshot in sorted((repo/'snapshots').glob('*')):
                if not snapshot.is_dir(): continue
                names = set()
                for item in sorted(snapshot.rglob('*')):
                    try:
                        st = item.stat()
                    except FileNotFoundError:
                        return None
                    if not stat.S_ISREG(st.st_mode): continue
                    if st.st_size <= 0: return None
                    records.append((str(item.relative_to(hub)), str(item.resolve()), st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns))
                    if len(records)>4096: return None
                    names.add(item.name)
                if repo.name.lower() == 'models--pnnbao-ump--vieneu-tts-v3-turbo' and {'vieneu_prefill.onnx','vieneu_decode_step.onnx'} <= names:
                    turbo_ready = True
        if not turbo_ready: return None
        return _digest([POLICY, versions, platform.machine(), str(hub), records,
                        _adapter_digest(),
                        sorted((k,v) for k,v in os.environ.items() if k.startswith('VIENEU_') or k in ('VNVOICE_TTS_CACHE_EPOCH', 'VNVOICE_TTS_REF_REUSE'))])
    except (OSError, ValueError, RuntimeError, metadata.PackageNotFoundError):
        return None


def shared_audio_profile():
    """Opt-in for ordinary tasks; never infer offline status from a cached file."""
    if os.environ.get('VNVOICE_TTS_SHARED_AUDIO') != '1' or os.environ.get('HF_HUB_OFFLINE') != '1':
        return None
    return local_model_profile()


def reference_fingerprint(path, cancel=None):
    if not path: return ''
    from .voice_reference_quality import reference_signature
    from .source_digest_memo import memoized_digest
    def check(event):
        if event is not None and event.is_set():
            raise InterruptedError('Đã dừng kiểm tra mẫu giọng')
    try:
        result, _ = memoized_digest(Path(path), reference_signature, digest_file, check, cancel)
    except InterruptedError:
        raise
    except RuntimeError as exc:
        raise RuntimeError('Mẫu giọng đã thay đổi khi tính dấu vân tay.') from exc
    return result


def acceptable_raw_audio(path, *, cancel=None):
    """Shared admission rule for raw cache reads and writes, independent of UI QA."""
    from .pipeline import _valid_wav
    from .voice_reference_quality import inspect_reference
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã dừng kiểm tra audio cache')
    if not _valid_wav(path):
        return False
    try:
        metrics = inspect_reference(path, signal_only=True, cancel=cancel)
        return metrics['invalid_samples'] == 0 and metrics['peak_dbfs'] >= -80
    except InterruptedError:
        raise
    except (OSError, ValueError, RuntimeError):
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng kiểm tra audio cache')
        return False


def content_key(text, preset, reference_digest, profile):
    # Raw audio before output speed/format; exact prepared text, never fuzzy.
    return _digest([POLICY, profile, text, preset, reference_digest, 'onnx', {'denoise':True}])


from .cache_telemetry import observe


class ContentAudioCache:
    def __init__(self, root, *, max_bytes=MAX_BYTES, max_entries=MAX_ENTRIES, evict=False):
        self.root = Path(root)
        self.max_bytes = max_bytes
        self.max_entries = max_entries
        self.evict = evict

    def _paths(self, key):
        if not re.fullmatch('[0-9a-f]{64}', key): raise ValueError('Invalid cache key')
        return self.root/(key+'.wav'), self.root/(key+'.json')

    @contextmanager
    def _locked(self):
        from .production_runtime import ProjectLock
        self.root.mkdir(parents=True, exist_ok=True)
        if self.root.is_symlink() or getattr(self.root, "is_junction", lambda: False)():
            raise OSError("Không sử dụng thư mục cache liên kết")
        lock = ProjectLock(self.root/'.cache.lock')
        lock.acquire()
        try: yield
        finally: lock.release()

    @staticmethod
    def _check(cancel):
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng cache audio')

    @staticmethod
    def _temp(directory, suffix):
        fd, p = tempfile.mkstemp(prefix='.narration-staging-', suffix=suffix, dir=directory)
        os.close(fd)
        return Path(p)

    def _record(self, wav, meta, key):
        try:
            if wav.is_symlink() or meta.is_symlink() or meta.stat().st_size>4096: return None
            value = json.loads(meta.read_text(encoding='utf-8'))
            if (value.get('version') != POLICY or value.get('key') != key or
                value.get('size') != wav.stat().st_size or
                not re.fullmatch('[0-9a-f]{64}', str(value.get('sha256','')))):
                return None
            return value
        except (OSError, ValueError, TypeError, AttributeError, RecursionError):
            return None

    @observe('narration_audio', lambda result, args, kwargs: 'hit' if result else 'miss')
    def fetch(self, key, dest, acceptable, *, cancel=None):
        """Copy exact verified bytes atomically; busy/corrupt/unavailable -> miss."""
        wav, meta = self._paths(key)
        staged = None
        try:
            self._check(cancel)
            with self._locked():
                value = self._record(wav, meta, key)
                if not value: return False
                staged = self._temp(Path(dest).parent, '.wav')
                copied_hash = copy_digest(wav, staged, cancel)
                if copied_hash != value['sha256'] or not acceptable(staged):
                    return False
                self._check(cancel)
                os.replace(staged, dest)
                if self.evict:
                    try: os.utime(meta, None)
                    except OSError: pass
                return True
        except InterruptedError: raise
        except (OSError, ValueError, RuntimeError):
            self._check(cancel)
            return False
        finally:
            if staged is not None:
                try: staged.unlink(missing_ok=True)
                except OSError: pass

    def _make_room(self, wav, size, cancel):
        """Under the cache lock, reclaim only recognized cache pairs, oldest first.

        Never delete unknown files, symlinks, project outputs or active staging.
        """
        files = [p for p in self.root.glob('*.wav') if p.is_file()]
        occupied = sum(p.stat().st_size for p in files)
        count = len(files)
        def fits():
            return occupied + size <= self.max_bytes and count + (wav not in files) <= self.max_entries
        if fits(): return True
        # The caller has already rejected the old pair for this same key.
        # Prefer replacing it over evicting unrelated valid entries.
        own_meta = wav.with_suffix('.json')
        if wav in files and self._record(wav, own_meta, wav.stem):
            old_size = wav.stat().st_size
            if occupied - old_size + size <= self.max_bytes and count <= self.max_entries:
                self._check(cancel)
                own_meta.unlink()
                wav.unlink()
                return True
        candidates = []
        for p in files:
            if p == wav or p.is_symlink() or not re.fullmatch('[0-9a-f]{64}', p.stem): continue
            meta = p.with_suffix('.json')
            if self._record(p, meta, p.stem):
                candidates.append((meta.stat().st_mtime_ns, p.name, p, meta, p.stat().st_size))
        # Do not discard useful entries if unrecognized files alone prevent fitting.
        potential = sum(row[4] for row in candidates)
        if occupied - potential + size > self.max_bytes or count - len(candidates) + (wav not in files) > self.max_entries:
            return False
        for _, _, p, meta, n in sorted(candidates):
            self._check(cancel)
            meta.unlink()
            p.unlink()
            occupied -= n
            count -= 1
            if fits(): return True
        return fits()

    @observe('narration_audio', lambda result, args, kwargs: 'store' if result else 'bypass')
    def publish(self, key, source, *, cancel=None, acceptable_existing=None):
        """Publish only caller-validated new audio; never overwrite a valid entry.

        Quota is for raw WAV files in the dedicated shared directory, including
        orphan staging WAVs. Existing checkpoint/output bytes are not counted.
        With eviction enabled, recognized pairs are reclaimed by last successful use.
        """
        wav, meta = self._paths(key)
        staged = staged_meta = None
        try:
            self._check(cancel)
            with self._locked():
                from .voice_reference_quality import reference_signature, reference_unchanged
                stamp = reference_signature(source)
                size = stamp[1]
                if Path(source).resolve().parent == self.root.resolve(): return False
                if size <= 44 or size > self.max_bytes: return False
                old = self._record(wav, meta, key)
                if old and digest_file(wav, cancel) == old['sha256']:
                    if acceptable_existing is None or acceptable_existing(wav): return False
                if self.evict and not self._make_room(wav, size, cancel):
                    return False
                # Count actual files, not manifest estimates.
                files = [p for p in self.root.glob('*.wav') if p.is_file()]
                if len(files) >= self.max_entries and wav not in files: return False
                occupied = sum(p.stat().st_size for p in files)
                # Include temporary copy in quota to avoid disk spikes.
                if occupied + size > self.max_bytes:
                    # The same key is known unusable (valid entries returned above).
                    # Reclaim only that cache pair, never project WAVs or other keys.
                    if wav not in files or wav.is_symlink() or meta.is_symlink(): return False
                    if occupied - wav.stat().st_size + size > self.max_bytes: return False
                    self._check(cancel)
                    meta.unlink(missing_ok=True)
                    wav.unlink()
                self._check(cancel)
                staged = self._temp(self.root, '.wav')
                copied_hash = copy_digest(source, staged, cancel)
                value = {'version':POLICY,'key':key,'size':staged.stat().st_size,'sha256':copied_hash}
                if value['size'] != size or not reference_unchanged(source, stamp): return False
                staged_meta = self._temp(self.root, '.json')
                staged_meta.write_text(json.dumps(value), encoding='utf-8')
                self._check(cancel)
                if not reference_unchanged(source, stamp): return False
                os.replace(staged, wav)
                os.replace(staged_meta, meta)
                return True
        except InterruptedError: raise
        except (OSError, ValueError, RuntimeError):
            self._check(cancel)
            return False
        finally:
            for p in (staged, staged_meta):
                if p is not None:
                    try: p.unlink(missing_ok=True)
                    except OSError: pass
