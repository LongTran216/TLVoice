"""Publication gate for bounded optional gap recovery (RC1010).

A completed scan is not proof of transcript completeness. Pass checkpoints
remain usable independently of a partial aggregate result.
"""

def can_publish_gap_checkpoint(gap, retry, verifier=None):
    if not isinstance(gap, dict) or gap.get('status') != 'checked':
        return False
    if any(type(gap.get(k)) is not int or gap[k] != 0
           for k in ('deferred', 'unresolved', 'budget_denied')):
        return False
    if gap.get('digital_silent_rows_rejected'): return False
    if retry.get('budget_denied') or retry.get('deferred'):
        return False
    if verifier is not None:
        if verifier.get('status') == 'unavailable':
            return False
        if any(type(verifier.get(k)) is not int or verifier[k] != 0
               for k in ('budget_denied','unresolved')):
            return False
    return True


def gap_aggregate_scope(policy, speech_spans, gap_scan):
    """Bind aggregate conclusion to post-rescan evidence; keep raw pass cache."""
    import hashlib,json
    if gap_scan is not None and (not isinstance(gap_scan,dict) or gap_scan.get('status')=='failed'
                                 or gap_scan.get('local_quiet_deferred')):
        return None
    scope=json.dumps(['rc1080-gap-aggregate-v4',policy,speech_spans],separators=(',',':'))
    return hashlib.sha256(scope.encode()).hexdigest()
