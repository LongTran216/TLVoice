"""Persistent scheduling evidence for confirmed recovery batches.

Exact snapshot only. An attempted region is never classified as silence.
Incomplete workers, cancelled reviews and proposed edits do not add evidence.
"""
from .completion_checkpoint import _read, _write
from .recovery_stop import completed_attempt
from .speech_first import union

KIND = 'auto_recovery_rc1077'
MAX_INTERVALS = 4096


def _valid(windows, duration):
    return (isinstance(windows, (list, tuple)) and len(windows) <= MAX_INTERVALS
            and all(isinstance(p, (list, tuple)) and len(p) == 2
                    and all(type(x) is int for x in p)
                    and 0 <= p[0] < p[1] <= duration for p in windows))


def restore_empty(root, key, duration):
    data = _read(root, KIND, key)
    windows = (data or {}).get('windows', [])
    if not _valid(windows, duration):
        return []
    return union(windows)


def record_empty(root, key, duration, windows, result):
    from .recovery_attempt_evidence import validated_attempt_windows
    if result or not windows or not _valid(windows, duration):return False
    confirmed=validated_attempt_windows(result,windows)
    if not confirmed:return False
    merged = union(restore_empty(root, key, duration) + confirmed)
    if len(merged) > MAX_INTERVALS:
        return False
    return _write(root, KIND, key, {'windows': merged})


def clear_empty(root, key):
    return _write(root, KIND, key, {'windows': []})

def restore_history(root, key, duration):
    """Automatic entry points use the same strict snapshot key.

    Old reviewed checkpoints under a weaker key are deliberately not migrated.
    Empty batches and reviewed confirmations are scheduling evidence only.
    """
    from .completion_checkpoint import restore_run
    run = restore_run(root, key, duration)
    return union(restore_empty(root, key, duration) +
                 (run.prior_attempted + run.confirmed_attempted if run else []))


def record_confirmed(root, key, duration, run):
    """Persist only the confirmed subset; never the dispatched window list."""
    return record_confirmed_windows(root,key,duration,run.prior_attempted + run.confirmed_attempted)


def record_confirmed_windows(root,key,duration,windows):
    """Store already-validated evidence, not raw requested or proposed intervals."""
    if not windows or not _valid(windows,duration):return False
    merged=union(restore_empty(root,key,duration)+list(windows))
    return _valid(merged,duration) and _write(root,KIND,key,{'windows':merged})


def reset_history(root, key):
    from .recovery_stop import clear_stop
    from .completion_checkpoint import clear_reviewed_batch
    from .context_resume import clear as clear_context_resume
    if key is None:
        return True
    return clear_stop(root, key) and clear_empty(root, key) and clear_reviewed_batch(root, key) and clear_context_resume(root,key)
