"""RC676: auditable proposal coverage; never infer speech truth from geometry."""
from dataclasses import dataclass
from bisect import bisect_right

@dataclass(frozen=True)
class RegionEvidence:
    batch: int
    start_ms: int
    end_ms: int
    kind: str
    status: str
    uncovered: tuple
    batch_partial: bool | None

def region_ledger(batches, cursor, outcomes, proposals):
    # Union intervals so duplicates and overlaps cannot inflate coverage.
    intervals = []
    for a,b in sorted((p.start_ms,p.end_ms) for p in proposals
                      if p.text.strip() and 0 <= p.start_ms < p.end_ms):
        if intervals and a <= intervals[-1][1]:
            intervals[-1] = (intervals[-1][0], max(b, intervals[-1][1]))
        else:
            intervals.append((a,b))
    ends = [b for a,b in intervals]
    result = []
    for index,batch in enumerate(batches):
        for a,b,kind in batch:
            gaps = []
            pos = a
            j = bisect_right(ends,a)
            while j < len(intervals) and intervals[j][0] < b:
                x,y = intervals[j]
                if x > pos:
                    gaps.append((pos,min(x,b)))
                pos = max(pos,min(y,b))
                j += 1
            if pos < b:
                gaps.append((pos,b))
            if index >= cursor:
                status = 'pending'
            elif gaps == [(a,b)]:
                status = 'no_proposal'
            elif gaps:
                status = 'partial_proposal'
            else:
                status = 'covered_proposal'
            result.append(RegionEvidence(index,a,b,kind,status,tuple(gaps),
                           outcomes[index] if index < cursor and index < len(outcomes) else None))
    return tuple(result)


def retry_rows(ledger):
    """Merge uncovered targets; tiny gaps remain reported but are not decoded."""
    gaps = sorted((a,b) for row in ledger if row.status in ('no_proposal','partial_proposal')
                  for a,b in row.uncovered)
    merged = []
    for a,b in gaps:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b,merged[-1][1]))
        else:
            merged.append((a,b))
    return [(a,b,'edge' if b-a <= 1100 else 'isolated') for a,b in merged if b-a >= 100]
