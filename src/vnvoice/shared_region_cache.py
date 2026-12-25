"""RC655: exact regional inference contract and bounded disposable stage cache."""
import re
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError
from .asr_checkpoint import checkpoint_path
from .cache_eviction import linked, fingerprint, safe_evict


def folder_for(root, wav, model, language, opts, hints, cancel=None, *, strict_words=False):
    if root is None:
        return None
    try:
        backend = version('ctranslate2')
    except PackageNotFoundError:
        backend = 'unknown'
    root = Path(root) / 'shared_region_asr'
    if linked(root):
        return None
    folder = checkpoint_path(root, wav, model,
        ['exact-region-strict-words-v2' if strict_words else 'exact-region-v1', language, opts, hints, backend], cancel)
    return None if linked(folder) else folder


def prune(folder, *, max_bytes=128*1024**2, max_stages=4096):
    """Soft LRU across exact-region stages, including large active projects.

    Run once per completed task, not once per inferred window. Only disposable
    speech stage files are eligible; concurrent readers can safely recompute.
    """
    if folder is None:
        return 0
    root = Path(folder).parent
    entries = []
    try:
        if linked(root) or not root.is_dir():
            return 0
        for sub in root.iterdir():
            if not re.fullmatch(r'[0-9a-f]{64}', sub.name) or linked(sub) or not sub.is_dir():
                continue
            for path in sub.iterdir():
                if not re.fullmatch(r'speech-[0-9]+-[0-9]+\.json', path.name) or linked(path):
                    continue
                try:
                    stamp = fingerprint(path)
                except (OSError, ValueError):
                    continue
                entries.append((stamp[3], path, stamp))
    except (OSError, ValueError):
        return 0
    size = sum(x[2][2] for x in entries)
    count = len(entries)
    removed = 0
    for _, path, stamp in sorted(entries):
        if size <= max_bytes and count <= max_stages:
            break
        if safe_evict(root, path, stamp):
            size -= stamp[2]; count -= 1; removed += 1
    return removed
