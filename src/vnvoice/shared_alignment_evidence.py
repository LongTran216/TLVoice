"""Bounded session and persistent ASR word evidence for subtitle alignment."""
from pathlib import Path
from .media_integrity import source_signature
from .model_manager import model_path
from .vietnamese_alignment import from_whisper_words

MAX_WORDS = 100_000
MAX_CACHE_BYTES = 32 * 1024 * 1024
MAX_CACHE_ENTRIES = 64


def evidence_key(source, language, model, beam, sensitivity):
    try:
        path = model_path(model)
        files = tuple((source_signature(p), p.stat().st_ctime_ns) for p in sorted(path.rglob('*')) if p.is_file())
        if not files or not all((path / name).is_file() for name in ('model.bin','config.json','tokenizer.json')):
            return None
        return (source_signature(source), Path(source).stat().st_ctime_ns, language, model, beam, sensitivity, files)
    except (OSError, ValueError, TypeError):
        return None


def capture_words(rows):
    result = []
    for row in rows:
        if getattr(row, 'avg_logprob', -2) >= -1 and getattr(row, 'no_speech_prob', 1) < .6:
            result.extend(from_whisper_words([row]))
            if len(result) > MAX_WORDS:
                return ()
    return tuple(result)


def reuse_words(evidence, key):
    if key is None or not isinstance(evidence, dict) or evidence.get('key') != key:
        return None
    words = evidence.get('words')
    return list(words) if isinstance(words, tuple) and 0 < len(words) <= MAX_WORDS else None


# RC682: persistent source-level evidence; not proof of current cue text.
def _disk_key(key):
    from importlib.metadata import version, PackageNotFoundError
    from .subtitle_evidence_store import digest
    if key is None:
        return None
    try:
        return digest(['rc682-words-v1', key, version('faster-whisper'), version('ctranslate2')])
    except (PackageNotFoundError, ValueError, TypeError):
        return None


def _decode_rows(rows):
    from .vietnamese_alignment import AlignedWord
    if not isinstance(rows, list) or not 0 < len(rows) <= MAX_WORDS:
        return None
    words = []
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            return None
        text, a, b = row
        if not isinstance(text, str) or len(text) > 4096 or type(a) is not int or type(b) is not int or not 0 <= a <= b <= 2**53:
            return None
        words.append(AlignedWord(text, a, b))
    return words


def save_words(root, key, words):
    from .completion_checkpoint import _write, _path
    from .cache_eviction import linked
    stamp = _disk_key(key)
    if stamp is None or not words or len(words) > MAX_WORDS:
        return False
    rows = [[w.text, w.start_ms, w.end_ms] for w in words]
    if _decode_rows(rows) is None:
        return False
    path = _path(root, 'word_evidence', stamp)
    try:
        if path is None or linked(path):
            return False
        if not _write(root, 'word_evidence', stamp, {'rows': rows}):
            return False
        prune_words(path.parent, path)
        return True
    except OSError:
        return False


def restore_words(root, key, current=None):
    from .completion_checkpoint import _read, _path
    from .cache_eviction import linked
    import os
    hit = reuse_words(current, key)
    if hit is not None:
        return hit
    stamp = _disk_key(key)
    if stamp is None:
        return None
    path = _path(root, 'word_evidence', stamp)
    try:
        if path is None or linked(path):
            return None
        data = _read(root, 'word_evidence', stamp)
        words = _decode_rows(data.get('rows')) if data else None
        if words is not None:
            try:
                os.utime(path, None)
            except OSError:
                pass
        return words
    except (OSError, AttributeError, IndexError):
        return None


def prune_words(directory, active):
    """Best-effort LRU by mtime; only evict unchanged regular cache entries."""
    import re
    from .cache_eviction import linked, fingerprint, safe_evict
    directory = Path(directory)
    try:
        if linked(directory):
            return
        entries = []
        for path in directory.glob('*.json'):
            if not re.fullmatch(r'[0-9a-f]{64}\.json', path.name):
                continue
            try:
                if not linked(path):
                    stamp = fingerprint(path)
                    entries.append((stamp[3], stamp[2], path, stamp))
            except (OSError, ValueError):
                continue
        total = sum(e[1] for e in entries)
        count = len(entries)
        for _, size, path, stamp in sorted(entries):
            if total <= MAX_CACHE_BYTES and count <= MAX_CACHE_ENTRIES:
                break
            if path != active and safe_evict(directory, path, stamp):
                total -= size
                count -= 1
    except OSError:
        pass


def evidence_for_cues(words, cues, *, by_row=None):
    """Return words whose complete time span and normalized text match an existing cue.
    Conservative: no fuzzy matching, no claim of acoustic correctness.
    """
    import re
    import unicodedata
    from bisect import bisect_left, bisect_right
    def norm(text):
        return re.sub(r'[^\w]+', '', unicodedata.normalize('NFC', text).casefold())
    pool = sorted((w for w in words if w.start_ms < w.end_ms and norm(w.text)), key=lambda w: (w.start_ms,w.end_ms))
    starts = [w.start_ms for w in pool]
    max_ends = []
    for w in pool:
        max_ends.append(max(w.end_ms, max_ends[-1] if max_ends else 0))
    result = set()
    matched = 0
    for row,cue in enumerate(cues):
        a,b = cue.start_ms,cue.end_ms
        lo, hi = bisect_left(starts,a), bisect_left(starts,b)
        if lo and max_ends[lo-1] > a:
            continue
        if any(pool[i].end_ms > b or (i > lo and pool[i].start_ms < pool[i-1].end_ms)
               for i in range(lo,hi)):
            continue
        selected = list(range(lo,hi))
        if selected and norm(cue.text) == ''.join(norm(pool[i].text) for i in selected):
            if by_row is not None: by_row[row]=tuple(pool[lo:hi])
            matched += 1
            result.update(selected)
    return [pool[i] for i in sorted(result)], matched
