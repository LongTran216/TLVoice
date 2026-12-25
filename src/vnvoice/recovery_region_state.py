"""Exact residual geometry with observed scheduling reasons, not speech truth."""
from collections import defaultdict, Counter


def summarize_residual(gaps, observations):
    """Partition disjoint final gaps at evidence boundaries, retaining all reasons.

    Reasons describe observations during this run, not a verdict on speech.
    Unknown intervals remain explicit. Durations never count twice.
    """
    events = defaultdict(Counter)
    for reason, intervals in observations.items():
        for a, b in intervals:
            if a < b:
                events[a][reason] += 1
                events[b][reason] -= 1
    for a, b in gaps:
        if a < b:
            events[a]['_gap'] += 1
            events[b]['_gap'] -= 1
    active = Counter(); rows = []; previous = None
    for point, changes in sorted(events.items()):
        if previous is not None and active['_gap'] > 0 and previous < point:
            reasons = tuple(sorted(k for k, v in active.items() if v > 0 and k != '_gap')) or ('unclassified',)
            if rows and rows[-1]['end_ms'] == previous and rows[-1]['reasons'] == list(reasons):
                rows[-1]['end_ms'] = point
            else:
                rows.append(dict(start_ms=previous, end_ms=point, reasons=list(reasons)))
        active.update(changes)
        previous = point
    totals = Counter()
    for row in rows:
        totals[' + '.join(row['reasons'])] += row['end_ms'] - row['start_ms']
    return dict(intervals=rows, duration_by_reason_set_ms=dict(totals), total_ms=sum(totals.values()))


def plan_residual(state):
    """Route each unresolved interval to one conservative next action.

    Observations are not proof of speech or successful transcription. This
    plan never grants additional decode budget or changes existing cues.
    """
    rows = []
    totals = Counter()
    for row in state['intervals']:
        a, b = row['start_ms'], row['end_ms']
        reasons = set(row['reasons'])
        if 'pcm_zero' in reasons:
            action = 'inspect_source'
        elif b-a < 100 or 'raw_below_minimum' in reasons:
            action = 'review_boundary'
        elif 'primary_budget_deferred' in reasons:
            action = 'resume_primary'
        elif 'raw_equivalent' in reasons:
            action = 'different_strategy'
        elif 'raw_budget_deferred' in reasons:
            action = 'resume_raw'
        elif reasons & {'decode_observed', 'cache_observed'}:
            action = 'review_alternative'
        else:
            action = 'inspect_unclassified'
        rows.append(dict(start_ms=a, end_ms=b, action=action, reasons=list(row['reasons'])))
        totals[action] += b-a
    return dict(intervals=rows, duration_by_action_ms=dict(totals), total_ms=sum(totals.values()),
                disposition='review_required' if rows else 'target_coverage_complete')
