"""Exact adaptive regional evidence; separate from fixed-beam cue review."""
import hashlib


def folder_for(root, wav, model, language, opts, cancel=None):
    from .asr_checkpoint import checkpoint_path
    from .cache_eviction import linked
    if root is None:
        return None
    try:
        folder = checkpoint_path(root, wav, model, ['adaptive-region-v1', language, opts], cancel)
        return None if linked(folder) else folder
    except (OSError, ValueError, TypeError):
        return None


def retry_region(folder, model, audio, a, b, language, opts, duration, cancel=None, report=None, *, retry=None):
    from .asr_checkpoint import load_stage, save_stage
    from .speech_first import check
    if retry is None:
        from .dialogue_recovery import retry_empty_region as retry
    check(cancel)
    lang_key = hashlib.sha256(language.encode()).hexdigest()[:16]
    stage = f'point-retry-{a}-{b}-{lang_key}'
    cached = load_stage(folder, stage, duration)
    if cached and cached[1] == language and cached[0] and all(a/1000 <= r.start < r.end <= b/1000 for r in cached[0]):
        if report is not None: report['cache_hits'] = report.get('cache_hits', 0) + 1
        return cached[0]
    if report is not None: report['calls'] = report.get('calls', 0) + 1
    rows = retry(model, audio, a, b, language, opts, cancel)
    check(cancel)
    if rows: save_stage(folder, stage, rows, language, duration)
    return rows
