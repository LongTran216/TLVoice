"""RC1075: explicit outcome for story workers, distinct from worker return/AI accuracy."""
from urllib.error import HTTPError, URLError

SCHEMA = 'vnvoice.story-outcome.v1'
LABELS = {'completed':'Hoàn thành', 'needs_review':'Cần duyệt',
          'incomplete':'Chưa hoàn thành', 'paused':'Tạm dừng · có thể chạy tiếp',
          'failed':'Lỗi · kiểm tra trước khi chạy lại', 'cancelled':'Đã dừng'}


def transient_transport(exc):
    if isinstance(exc, HTTPError):
        return exc.code in (408, 429, 500, 502, 503, 504)
    return isinstance(exc, (URLError, TimeoutError, ConnectionError, ResourceDeferred))


class ModelIntegrityError(RuntimeError):
    """Identity changed; never publish mixed-model partial results."""


class ResourceDeferred(OSError):
    """Known temporary resource constraint, safe to resume after release."""


class ServiceDeferred(Exception):
    """Stop new service calls in this run; completed/cached phases remain useful."""


def finish_story(stats, original, rows, scope, *, progress=None):
    from .story_dynamic_identity import is_provisional
    from .story_memory import UNKNOWN
    scope = set(scope)
    processed = set(stats.get('completed_target_ids', ()))
    if not processed <= scope or len(processed)!=stats.get('completed_targets',0):
        raise ValueError('Invalid story target accounting')
    completed = len(processed)
    remaining = len(scope)-completed
    def unresolved(row):
        return not row.speaker or row.speaker == UNKNOWN or is_provisional(row.speaker)
    pending = sum(unresolved(rows[i]) for i in scope)
    # Even a named automatic proposal is not a human confirmation.
    review = sum(rows[i].review != 'confirmed' for i in processed)
    if stats.get('cancelled'): state='cancelled'
    elif stats.get('terminal_error'): state='failed'
    elif remaining and (stats.get('budget_exhausted') or stats.get('service_deferred_targets')): state='paused'
    elif remaining: state='incomplete'
    elif stats.get('failed'): state='failed'
    elif review: state='needs_review'
    else: state='completed'
    stats.update(outcome_schema=SCHEMA, outcome=state, outcome_label=LABELS[state],
                 scope_targets=len(scope), completed_targets=completed, remaining_targets=remaining,
                 remaining_target_ids=sorted(scope-processed), completed_target_ids=sorted(processed),
                 needs_review_targets=review, unresolved_targets=pending,
                 unknown_before=sum(original[i].speaker==UNKNOWN for i in scope),
                 unknown_after=sum(rows[i].speaker==UNKNOWN for i in scope))
    stats['quality_control']=dict(scope=len(scope),
        unresolved_before=sum(unresolved(original[i]) for i in scope),
        unresolved_after=pending,
        resolved_to_named=sum(unresolved(original[i]) and not unresolved(rows[i]) for i in scope),
        named_to_unresolved=sum(not unresolved(original[i]) and unresolved(rows[i]) for i in scope),
        agreement_rate=stats.get('verified_agreements',0)/stats['submitted'] if stats.get('submitted') else None,
        completed_coverage=completed/len(scope) if scope else None)
    if progress:
        progress(completed, max(1,len(scope)), LABELS[state])
    return rows,stats


def story_outcome(result):
    """Only explicitly versioned engine results alter generic worker completion."""
    if isinstance(result, tuple) and len(result)==2 and isinstance(result[1],dict):
        s=result[1]
        if s.get('outcome_schema')==SCHEMA and s.get('outcome') in LABELS:
            return s
    return None
