"""Bounded diagnostic sampling; risk flags are heuristics, not confidence scores."""
from collections import defaultdict, deque
from .visual_speaker_workspace import _eligible_windows, balanced_intervals

MODES = {'quick': (12, 8, 32, 8), 'balanced': (30, 24, 64, 24), 'deep': (30, 48, 128, 30)}


def risk_flags(report):
    rows = sorted(report['rows'], key=lambda r: (r['start_ms'], r['end_ms']))
    flags = {}
    for i, r in enumerate(rows):
        if r['locked']: continue
        label = r['label'].strip().casefold()
        reasons = []
        if not label or 'chưa rõ' in label or 'chưa xác định' in label or label == 'unknown' or r.get('group') == 'unknown':
            reasons.append('unknown_label')
        if r.get('reason') and r['reason'] != 'not_measured':
            reasons.append('diagnostic_reason')
        if 0 < i < len(rows)-1:
            prev, nxt = rows[i-1], rows[i+1]
            other = prev['label'].strip().casefold()
            if (label and other and other != label and other == nxt['label'].strip().casefold()
                    and 0 <= r['start_ms']-prev['end_ms'] <= 1500
                    and 0 <= nxt['start_ms']-r['end_ms'] <= 1500):
                reasons.append('isolated_label_switch')
        if reasons: flags[(r['start_ms'], r['end_ms'])] = tuple(reasons)
    return flags


def make_plan(report, mode='balanced'):
    if mode not in MODES: raise ValueError('Invalid review mode')
    limit, asd, acoustic, face = MODES[mode]
    flags = risk_flags(report)
    # Retain at least half the budget for representative label coverage.
    baseline = balanced_intervals(report, limit)
    eligible = _eligible_windows(report)
    if len(eligible) <= limit:
        chosen = baseline
    else:
        candidates = defaultdict(list)
        for r in report['rows']:
            key = (r['start_ms'], r['end_ms'])
            if key not in flags or r['locked'] or key[1]-key[0]<1600: continue
            a = key[0]+(key[1]-key[0]-1600)//2
            candidates[r['label']].append((a,a+1600))
        valid = {(a,b) for a,b,_ in eligible}
        # Compute the smaller baseline separately, preserving round-robin fairness.
        chosen = balanced_intervals(report, (limit+1)//2)
        seen = set(chosen)
        queues = deque(deque(w for w in sorted(ws) if w in valid and w not in seen) for _,ws in sorted(candidates.items(), key=lambda x: (len(x[1]),x[0])))
        while queues and len(chosen)<limit:
            q=queues.popleft()
            if not q: continue
            w=q.popleft()
            if w not in seen: chosen.append(w); seen.add(w)
            if q: queues.append(q)
        for w in baseline:
            if len(chosen)>=limit: break
            if w not in seen: chosen.append(w); seen.add(w)
        chosen.sort()
    flagged = set()
    for a,b in flags:
        if b-a>=1600:
            lo=a+(b-a-1600)//2; flagged.add((lo,lo+1600))
    return dict(mode=mode, windows=chosen, asd=asd, acoustic=acoustic, face=face,
                priority_windows=[w for w in chosen if w in flagged],
                flagged_selected=sum(w in flagged for w in chosen), flagged_eligible=sum((a,b) in flagged for a,b,_ in eligible))
