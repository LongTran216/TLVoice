"""Stage-level offline ASR checkpoint, keyed by decoded PCM and model metadata."""
import hashlib
import json
import math
import re
import os
from pathlib import Path
from types import SimpleNamespace
from collections import OrderedDict

from .source_digest_memo import change_token, memoized_digest

FINGERPRINT_LIMIT = 64


class AudioFingerprintSession:
    """Bounded task-local fingerprints, with opt-in validated process reuse.

    Shared mode uses the raw-file digest namespace, not canonical PCM. External
    paths always hash anew. No metadata-only identity is persisted.
    """
    def __init__(self, private_root, report=None, *, shared=False):
        self.root = Path(private_root).resolve()
        self.report = report if report is not None else {}
        self.shared = shared
        self._cache = OrderedDict()

    @staticmethod
    def _signature(path):
        s = path.stat()
        return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

    def _record_read(self, size):
        self.report['pcm_hash_reads'] = self.report.get('pcm_hash_reads', 0) + 1
        self.report['pcm_hash_bytes'] = self.report.get('pcm_hash_bytes', 0) + size

    def _record_hit(self):
        self.report['pcm_hash_hits'] = self.report.get('pcm_hash_hits', 0) + 1

    def digest(self, wav, cancel=None):
        def check(token=cancel):
            if token is not None and token.is_set():
                raise InterruptedError('Đã hủy ASR')
        check()
        path = Path(wav).resolve(strict=True)
        private = path.is_relative_to(self.root)
        if private and self.shared:
            # Same raw-file namespace as decoded PCM preparation and other
            # consumers. The memo checks signature and change token on hits.
            from .decoded_audio_cache import source_signature, digest as raw_digest
            def read(p, token):
                size = p.stat().st_size
                result = raw_digest(p, token)
                self._record_read(size)
                return result
            try:
                result, hit = memoized_digest(path, source_signature, read, check, cancel)
            except RuntimeError as exc:
                raise ValueError('PCM đã thay đổi trong lúc xác minh') from exc
            if hit:
                self._record_hit()
            return result
        before = self._signature(path)
        # POSIX ctime is already in the signature. Windows ctime is creation
        # time: require an actual change token to reuse even a private file.
        token = change_token(path) if os.name == 'nt' else before[-1]
        cached = self._cache.get(path) if private and token is not None else None
        if cached is not None and cached[0] == (before, token):
            check()
            if self._signature(path) != before or (os.name == 'nt' and change_token(path) != token):
                self._cache.pop(path, None)
                raise ValueError('PCM đã thay đổi trong lúc xác minh')
            self._cache.move_to_end(path)
            self._record_hit()
            return cached[1]
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024*1024), b''):
                check()
                digest.update(block)
        check()
        if self._signature(path) != before or (os.name == 'nt' and change_token(path) != token):
            self._cache.pop(path, None)
            raise ValueError('PCM đã thay đổi trong lúc xác minh')
        result = digest.hexdigest()
        self._record_read(before[2])
        if private and token is not None:
            self._cache[path] = ((before, token), result)
            self._cache.move_to_end(path)
            while len(self._cache) > FINGERPRINT_LIMIT:
                self._cache.popitem(last=False)
        return result


# Explicit compatibility contract: bump the family epoch whenever inference,
# preprocessing, mapping, or result validation semantics change. RC368 keys are
# retained only for the unchanged recovery and lyrics families below.
RECOVERY_EPOCHS = {name: '18.0.6rc368' for name in (
    'gap-packed-v2', 'gap-independent-v2', 'lyrics-gap-v2',
    'lyrics-v1', 'lyrics-original-review-v2')}
# Alternate recovery preprocessing changed; retain only unchanged lyrics epochs.
RECOVERY_EPOCHS.update({'gap-packed-v2': '18.0.48rc848',
                        'gap-independent-v2': '18.0.48rc848',
                        'lyrics-gap-v2': '18.0.48rc848'})


def checkpoint_path(root, wav, model_path, options, cancel=None, *, engine="faster-whisper", fingerprints=None):
    from importlib.metadata import version, PackageNotFoundError
    from . import __version__
    # Independent checkpoint lookups can share validated raw-file digests.
    if fingerprints is None:
        fingerprints = AudioFingerprintSession(Path(wav).parent, shared=True)
    audio_digest = fingerprints.digest(wav, cancel)
    model = Path(model_path).resolve()
    # One stat per file; include identity to reject same-size/mtime replacements.
    files = []
    paths = sorted(model.rglob('*')) if model.is_dir() else [model]
    import stat
    for p in paths:
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy ASR')
        info = p.stat()
        if stat.S_ISREG(info.st_mode):
            name = p.name if p == model else str(p.relative_to(model))
            files.append((name, info.st_size, info.st_mtime_ns,
                          info.st_dev, info.st_ino, info.st_ctime_ns))
    try: engine_version = version(engine)
    except PackageNotFoundError: engine_version = 'unknown'
    family = options[0] if isinstance(options, (list, tuple)) and options and isinstance(options[0], str) else None
    epoch = RECOVERY_EPOCHS.get(family, __version__)
    # Unknown engine versions cannot establish cross-release compatibility.
    if engine_version == 'unknown':
        epoch = __version__
    key = hashlib.sha256(json.dumps([audio_digest, str(model), files, options,
                                     epoch, engine, engine_version], sort_keys=True).encode()).hexdigest()
    return Path(root)/key


def _row(s, duration):
    start, end = float(s.start), float(s.end)
    if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end <= duration+.25):
        raise ValueError('invalid segment interval')
    row = dict(start=start, end=end, text=str(s.text), words=[])
    for key in ('avg_logprob','no_speech_prob','compression_ratio'):
        val = float(getattr(s,key,0))
        if not math.isfinite(val): raise ValueError('invalid score')
        row[key] = val
    # ASR can emit zero-duration tokens (e.g. punctuation). Preserve them
    # exactly rather than dropping lexical evidence or inventing timestamps.
    for w in getattr(s,'words',None) or []:
        a,b = float(w.start),float(w.end)
        prob = float(getattr(w,'probability',0))
        if not (math.isfinite(a) and math.isfinite(b) and math.isfinite(prob) and 0 <= a <= b <= duration+.25):
            raise ValueError(f'invalid word timestamp or score: start={a!r}, end={b!r}, duration={duration!r}, probability={prob!r}')
        row['words'].append(dict(start=a,end=b,word=str(w.word),probability=prob))
    return row


def rows_digest(rows, duration):
    """Fingerprint upstream evidence; unusable rows must not enable cache reuse."""
    try:
        payload=json.dumps([_row(s,duration) for s in rows],sort_keys=True,ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()
    except (ValueError,TypeError,AttributeError):
        return None


def save_stage(folder, stage, rows, language, duration, *, upstream=None, route=None):
    from .autonomous import atomic_json
    if folder is None: return
    try:
        data = {'schema':2,'language':language,'upstream':upstream,'rows':[_row(s,duration) for s in rows]}
        if route is not None: data['route'] = route
        data['checksum'] = _checksum(data)
        folder.mkdir(parents=True, exist_ok=True)
        atomic_json(folder/(stage+'.json'),data)
    except (OSError, ValueError, TypeError, AttributeError):
        import logging
        logging.getLogger(__name__).warning('Không lưu được checkpoint ASR',exc_info=True)


def load_stage(folder, stage, duration, *, upstream=None, include_route=False):
    if folder is None: return None
    try:
        path = folder/(stage+'.json')
        if path.stat().st_size > 64*1024*1024: return None
        data=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('checksum') != _checksum({k:v for k,v in data.items() if k!='checksum'}): return None
        if data['schema']!=2 or not isinstance(data['language'],str) or data.get('upstream')!=upstream: return None
        rows=[]
        for row in data['rows']:
            s=SimpleNamespace(**row)
            s.words=[SimpleNamespace(**w) for w in row['words']]
            _row(s,duration)
            rows.append(s)
        try: os.utime(path, None)
        except OSError: pass
        if include_route:
            route=data.get('route')
            return rows,data['language'],route if isinstance(route,str) and len(route)<=80 else None
        return rows,data['language']
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        return None


def _checksum(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',', ':')).encode('utf-8')).hexdigest()

def prune_cache(root, active, *, max_bytes=512*1024**2, max_entries=128):
    """Best effort LRU by stage access time. Only known cache files; never active entry.

    Concurrent readers may miss an evicted stage and recompute it safely.
    No symlink traversal, no deletion of directories or unrelated files.
    Budget is soft because active entries and OS-locked files are retained.
    """
    if root is None: return 0
    root, active = Path(root), Path(active)
    from .cache_eviction import fingerprint, safe_evict, linked
    entries=[]
    try:
        if linked(root): return 0
        for folder in root.iterdir():
            if linked(folder) or not folder.is_dir() or not re.fullmatch(r'[a-f0-9]{64}',folder.name): continue
            files=[]
            for base in [folder, *[p for p in folder.iterdir() if not linked(p) and p.is_dir() and re.fullmatch(r'gap-[a-f0-9]{32}',p.name)]]:
                for p in base.iterdir():
                    if p.is_symlink() or not p.is_file() or not re.fullmatch(r'(strategy-reviewed-rc902|conflict-review-[a-f0-9]{64}|primary|retry|retry-rc727|verified|evidence|coverage|point-retry-[0-9]+-[0-9]+-[a-f0-9]{16}|rc149-[0-9]+-[0-9]+-(?:band-gain|gain|omission-confirm-raw|omission-confirm-band|rc553-context-raw|rc1067-short-context-raw|rc1067-short-context-gain|rc1070-context-gain|recall-empty-raw|raw|band)-[0-9]+|speech-[0-9]+-[0-9]+|gap-pass-[a-f0-9]{64}|gap-pack-[a-f0-9]{64}|gap-context-[a-f0-9]{64}(?:-raw-v1|-trimmed-v1|-trimmed-partial-v1|-raw-trimmed-v1)?|gap-region-[0-9]+-[0-9]+|gap-(?:deep(?:-(?:balanced|deep|fast))?|independent)-[0-9]+-[0-9]+|lyrics-(?:primary|alt)-[0-9]+-[0-9]+|sherpa-[0-9]+|recall-[0-9]+-[0-9]+-(?:original|filtered|bandpass|channel[01]|context-original|context-filtered)|evidence-(?:independent|ctc)-[a-f0-9]{64})\.json',p.name): continue
                    stamp=fingerprint(p); files.append((p,stamp[2],stamp[3],stamp))
            if files: entries.append((folder,files,sum(x[1] for x in files),max(x[2] for x in files)))
    except (OSError, ValueError): return 0
    total=sum(e[2] for e in entries); count=len(entries); removed=0
    for folder,files,size,stamp in sorted(entries,key=lambda e:e[3]):
        if total<=max_bytes and count<=max_entries: break
        if folder==active: continue
        success=True
        for p,n,_,stamp in files:
            if safe_evict(root,p,stamp): total-=n; removed+=1
            else: success=False
        if success: count-=1
    return removed
