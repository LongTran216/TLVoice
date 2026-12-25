"""RC653: conservative acoustic triage and snapshot-bound timing evidence."""
from bisect import bisect_left
from .subtitle_evidence_store import digest


def gap_triage(gaps, cues, *, music=False, edge_ms=350):
    if gaps is None:
        return None
    from .dialogue_recovery import is_placeholder
    edges = sorted({t for c in cues if c.text.strip() and not is_placeholder(c) and 0 <= c.start_ms < c.end_ms
                    for t in (c.start_ms, c.end_ms)})
    groups = {'edge': 0, 'isolated': 0, 'audio_only': 0, 'edge_ms': 0, 'isolated_ms': 0, 'audio_only_ms': 0}
    for a, b in gaps:
        # A long region touching an edge remains a recovery candidate.
        i = bisect_left(edges, a - edge_ms)
        near = i < len(edges) and edges[i] <= b + edge_ms
        kind = 'audio_only' if music else 'edge' if near and b-a <= 2*edge_ms else 'isolated'
        groups[kind] += 1
        groups[kind+'_ms'] += b-a
    return groups


def timing_snapshot(scope, cues, locked, spans, sensitivity, link):
    # Never reuse timing evidence if model identity is not available.
    if not isinstance(scope, tuple) or len(scope) != 8 or not scope[5] or scope[6] is None:
        return None
    return digest([scope, [(c.start_ms,c.end_ms,c.text,c.speaker,c.karaoke) for c in cues],
                   sorted(locked), spans, sensitivity, repr(link)])


def timing_evidence(key, proposals, metrics, elapsed):
    if key is None:
        return None
    return dict(key=key, proposed=len(proposals), elapsed=max(0.,elapsed),
                **{k:int(metrics.get(k,0)) for k in ('unchanged','no_evidence','ambiguous','conflict','protected','exact','near')})


def acoustic_report(gaps, cues, music, timing, key):
    groups = gap_triage(gaps,cues,music=music)
    lines=[]
    if groups is not None:
        if music:
            lines.append(f"{groups['audio_only']} vùng âm thanh chưa phân biệt lời hát/nhạc/nhiễu.")
        else:
            lines.append(f"{groups['edge']} vùng ngắn sát biên câu ({groups['edge_ms']/1000:.2f}s) cần xem timecode; "
                         f"{groups['isolated']} vùng còn lại ({groups['isolated_ms']/1000:.2f}s) cần phục hồi/nghe.")
        lines.append('Phân nhóm gợi ý; không loại bỏ vùng nghi thiếu.')
    if key is None or not timing or timing.get('key') != key:
        lines.append('Timecode theo từ: chưa có kết quả phù hợp phiên bản hiện tại.')
    else:
        lines.append(f"Timecode theo từ: {timing['unchanged']} gần đúng · {timing['proposed']} đề xuất · "
                     f"{timing['no_evidence']} thiếu bằng chứng · {timing['ambiguous']} mơ hồ · "
                     f"{timing['conflict']} xung đột · {timing['protected']} bảo vệ.")
        from .boundary_sync import valid_boundary
        boundary=timing.get('boundary')
        if valid_boundary(boundary):
            lines.append(f"Đối chiếu biên theo từ khớp chữ: {boundary['full']} vùng phủ đủ · {boundary['partial']} vùng phủ một phần · {boundary['covered_ms']/1000:.2f}s. Chỉ là đề xuất timing, chưa sửa phụ đề.")
        if any(timing[k] for k in ('proposed','no_evidence','ambiguous','conflict')):
            lines.append('Timecode còn cần duyệt/đối chiếu; không xem là đã nghiệm thu.')
        lines.append(f"Thời gian tạo đề xuất: {timing['elapsed']:.2f}s (không gồm nhận dạng).")
    return '\n'.join(lines)
