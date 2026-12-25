"""RC656: deterministic, bounded recovery planning. Geometry is not speech truth."""
from bisect import bisect_left
from .dialogue_recovery import candidate_windows, is_placeholder


def recovery_rows(cues, gaps, duration, *, music=False):
    """Preserve RC655 padding and non-overlap; keep every eligible gap."""
    windows = candidate_windows(cues, gaps, duration, pad=200, minimum=100)
    edges = sorted({t for c in cues if c.text.strip() and not is_placeholder(c)
                    for t in (c.start_ms, c.end_ms) if 0 <= t <= duration})
    rows = []
    for a, b in windows:
        i = bisect_left(edges, a-350)
        near = i < len(edges) and edges[i] <= b+350
        rows.append((a, b, 'audio_only' if music else 'edge' if near and b-a <= 1100 else 'isolated'))
    return rows


def priority_indices(rows, max_windows=12, max_ms=45000):
    """Prefer independent gaps; reserve room for one short edge if possible.

    No interval is declared silent. Unselected rows remain visible for later work.
    The target budget is distinct from actual padded/packed decoder audio.
    """
    if max_windows <= 0 or max_ms <= 0:
        return set()
    ranked = sorted(range(len(rows)), key=lambda i: (rows[i][2]=='edge', -(rows[i][1]-rows[i][0]), rows[i][0]))
    chosen=set(); left=max_ms
    edge=next((i for i in ranked if rows[i][2]=='edge' and rows[i][1]-rows[i][0]<=left), None)
    independent=any(rows[i][2]!='edge' and rows[i][1]-rows[i][0]<=left for i in ranked)
    if edge is not None and independent and max_windows>1:
        chosen.add(edge); left-=rows[edge][1]-rows[edge][0]
    for i in ranked:
        if len(chosen)>=max_windows: break
        a,b,_=rows[i]
        if i not in chosen and 0<b-a<=left:
            chosen.add(i); left-=b-a
    return chosen




def boundary_review_indices(existing, proposals, edge_ms=350, short_ms=700):
    """Short proposed cues near real existing boundaries need audition; advisory only."""
    edges=sorted({t for c in existing if c.text.strip() and not is_placeholder(c)
                  for t in (c.start_ms,c.end_ms) if 0 <= c.start_ms < c.end_ms})
    flagged=set()
    for i,c in enumerate(proposals):
        if not 0<c.end_ms-c.start_ms<=short_ms: continue
        j=bisect_left(edges,c.start_ms-edge_ms)
        if j<len(edges) and edges[j]<=c.end_ms+edge_ms: flagged.add(i)
    return flagged


def recovery_schedule(rows, max_windows=12, max_ms=45000):
    """Partition all eligible windows into bounded batches, without calling ASR.
    Scheduling is not evidence of completion or silence.
    """
    if max_windows <= 0 or max_ms < 100:
        raise ValueError("Ngân sách phục hồi không hợp lệ.")
    from .dialogue_recovery import split_ranges
    # Split oversized windows before ranking. Do not lose a short tail.
    normalized = []
    for a,b,kind in rows:
        if not 0 <= a < b or b-a < 100:
            raise ValueError("Vùng phục hồi không hợp lệ.")
        if b-a <= max_ms:
            normalized.append((a,b,kind))
        else:
            if max_ms < 400:
                raise ValueError("Ngân sách quá nhỏ để chia vùng.")
            normalized.extend((x,y,kind) for x,y in split_ranges([(a,b)], limit=max_ms, minimum=100))
    remaining = normalized
    batches = []
    while remaining:
        selected = priority_indices(remaining, max_windows, max_ms)
        if not selected:
            raise ValueError("Không thể lập lịch vùng phục hồi.")
        batches.append(tuple(row for i,row in enumerate(remaining) if i in selected))
        remaining = [row for i,row in enumerate(remaining) if i not in selected]
    return tuple(batches)


def recovery_schedule_report(batches):
    total = sum(len(batch) for batch in batches)
    total_ms = sum(b-a for batch in batches for a,b,_ in batch)
    first = batches[0] if batches else ()
    first_ms = sum(b-a for a,b,_ in first)
    return (f"Kế hoạch phục hồi: {total} vùng / {total_ms/1000:.2f}s, "
            f"{len(batches)} lượt theo ngân sách đích. "
            f"Lượt đầu: {len(first)} vùng / {first_ms/1000:.2f}s; "
            f"chưa đưa vào lượt đầu: {total-len(first)} vùng / {(total_ms-first_ms)/1000:.2f}s. "
            "Lập lịch không phải bằng chứng đã nhận dạng; vùng hoãn không được coi là im lặng.")

def shared_recovery_schedule(cues, gaps, duration, attempted):
    """Automatic collection uses the same residual target geometry as auto."""
    from .adaptive_recovery_plan import pending_targets
    windows=pending_targets(gaps,cues,duration,attempted)
    return recovery_schedule([(a,b,'edge' if b-a<=700 else 'isolated') for a,b in windows])
