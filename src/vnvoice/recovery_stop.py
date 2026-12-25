"""Snapshot-bound stopping evidence, not a declaration of silence."""
from .completion_checkpoint import _read, _write

REASONS = ('empty', 'unchanged')

def completed_attempt(result):
    return getattr(result, 'recovery_attempt_complete', False) is True

def save_stop(root, key, result, reason):
    if reason not in REASONS or not completed_attempt(result):
        return False
    return _write(root, 'recovery_stop_rc1086_loop_v1', key, {'reason': reason})

def restore_stop(root, key):
    data = _read(root, 'recovery_stop_rc1086_loop_v1', key)
    return data['reason'] if data and data.get('reason') in REASONS else None

def clear_stop(root, key):
    return _write(root, 'recovery_stop_rc1086_loop_v1', key, {'reason': None})


def covers_current_gaps(windows, gaps):
    """Only a fully attempted current gap set may suppress another session."""
    from .speech_first import union
    from .speech_workspace import SpeechIntervalIndex
    if not gaps or not windows:
        return False
    # Invalid intervals must not disappear through union() and yield a vacuous pass.
    def valid(items):
        return isinstance(items, (list, tuple)) and all(
            isinstance(p, (list, tuple)) and len(p) == 2
            and all(type(x) is int for x in p) and 0 <= p[0] < p[1]
            for p in items)
    if not valid(windows) or not valid(gaps):
        return False
    index = SpeechIntervalIndex(union(windows))
    return all(any(x <= a and y >= b for x, y in index.visible(a,b))
               for a,b in union(gaps))


def report_incomplete(report, *, required=False):
    """Detect explicit incomplete execution independently of remaining gaps."""
    if not isinstance(report,dict):
        return True
    if report.get('warning') or (required and 'deferred' not in report):
        return True
    for key in ('deferred','raw_retry_deferred','alternate_deferred','budget_denied','unresolved','decode_errors','loop_candidates_deferred','untrusted_candidates'):
        if key in report and (type(report[key]) is not int or report[key] != 0):
            return True
    conflict=report.get('conflict_verification')
    if conflict is not None:
        if not isinstance(conflict,dict) or type(conflict.get('deferred')) is not int or conflict['deferred'] != 0 or conflict.get('warning'):
            return True
        examples=conflict.get('examples',())
        if not isinstance(examples,(list,tuple)) or any(not isinstance(x,dict) or x.get('status')=='decode_error' for x in examples):
            return True
    return False


def balanced_attempt_complete(mode, clipped, regions, packed, deep, independent=None, *, verifier='none'):
    """Only explicit successful stage reports suppress future recovery.

    Remaining gaps are not proof of failure or silence.
    """
    if mode != 'balanced' or list(clipped) != list(regions) or not regions:
        return False
    reports=[packed,deep]+([independent] if verifier!='none' else [])
    return not any(report_incomplete(report,required=True) for report in reports)
