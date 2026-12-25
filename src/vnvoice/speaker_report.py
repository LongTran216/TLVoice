"""Read-only speaker review; coverage is not accuracy."""
from collections import Counter
from .speaker_director_pro import cue_keys, voice_group
from .speech_timing import retry_rows


def snapshot(cues, rows, reasons):
    keys = cue_keys(cues)
    return (tuple(keys), tuple(c.speaker for c in cues), dict(zip(rows, reasons)))


# Only local diagnostic observations may survive a changed cue list. Identity,
# competition and contextual decisions need the original complete snapshot.
_LOCAL_REASONS = frozenset({'missing_vad', 'unusable_voice_sample'})


def reconcile_evidence(cues, evidence):
    """Remap unique unchanged cues; never transfer a contextual diagnosis."""
    keys, labels, _ = snapshot(cues, [], [])
    if not evidence:
        return None
    old_keys, old_labels, old_reasons = evidence
    if (keys, labels) == (old_keys, old_labels):
        return evidence
    old_counts = Counter(old_keys)
    new_counts = Counter(keys)
    new_index = {key: i for i, key in enumerate(keys) if new_counts[key] == 1}
    reasons = {}
    for i, reason in old_reasons.items():
        if reason not in _LOCAL_REASONS or not 0 <= i < len(old_keys):
            continue
        key = old_keys[i]
        j = new_index.get(key)
        if j is not None and old_counts[key] == 1 and old_labels[i] == labels[j]:
            reasons[j] = reason
    return (keys, labels, reasons) if reasons else None


def build_report(cues, locked=(), evidence=None):
    labels = tuple(c.speaker for c in cues)
    evidence = reconcile_evidence(cues, evidence)
    reasons = evidence[2] if evidence else {}
    unknown = set(retry_rows(labels)); locked = set(locked)
    counts = Counter(); rejected = Counter(); entries = []
    for i, cue in enumerate(cues):
        group = 'unknown' if i in unknown else voice_group(cue.speaker) or 'other'
        counts[group] += 1
        reason = reasons.get(i)
        if i in unknown:
            rejected[reason or 'not_measured'] += 1
        entries.append(dict(row=i+1, start_ms=cue.start_ms, end_ms=cue.end_ms,
                            text=cue.text, label=cue.speaker, group=group,
                            locked=i in locked, reason=reason))
    return dict(total=len(cues), counts=dict(counts), unknown_reasons=dict(rejected),
                reviewable=sum(i not in locked for i in unknown), rows=entries,
                note='Label coverage, not measured accuracy')


def filter_report_rows(report, group='all', reason='', query=''):
    """Filter presentation only; row identities remain one-based in reports."""
    query = query.strip().casefold()
    return [r for r in report['rows']
            if (group == 'all' or (group == 'locked' and r['locked']) or r['group'] == group)
            and (not reason or (r['group'] == 'unknown' and (r['reason'] or 'not_measured') == reason))
            and (not query or query in f"#{r['row']} {r['text']} {r['label'] or ''}".casefold())]


def eligible_retry_rows(cues, requested, locked=()):
    """Explicit zero-based scope, never an assigned or protected cue."""
    unknown = set(retry_rows([c.speaker for c in cues]))
    return sorted(unknown.intersection(i for i in requested if type(i) is int).difference(locked))


def merge_retry_evidence(before, after, rows, reasons, locked=(), previous=None):
    """Preserve untouched diagnostics only for the exact preceding snapshot."""
    old = snapshot(before, [], [])
    new = snapshot(after, [], [])
    kept = {}
    previous = reconcile_evidence(before, previous)
    if old[0] == new[0] and previous and previous[:2] == old[:2]:
        touched = set(rows)
        kept = {i: r for i, r in previous[2].items()
                if 0 <= i < len(before) and i not in touched and old[1][i] == new[1][i]}
    kept.update((i, r) for i, r in zip(rows, reasons) if i not in locked)
    return snapshot(after, kept.keys(), kept.values())


def review_guidance(entry, binary_mode):
    """Conservative next steps; a diagnostic is not a gender prediction."""
    if entry['locked']:
        return 'Nhãn đã khóa. Nghe để kiểm tra; không đưa vào phân tích lại tự động.'
    if entry['group'] != 'unknown':
        return 'Đã có nhãn, chưa đồng nghĩa với đúng. Có thể nghe và duyệt lại.'
    reason = entry.get('reason')
    if reason in {'competing_speakers', 'conflicting_voice', 'identity_overlap', 'identity_rival', 'identity_mismatch'}:
        return 'Nghe đối chiếu người nói; kiểm tra câu chồng thoại hoặc gán vai thủ công. Không tự chọn theo giới tính.'
    if reason in {'missing_vad', 'insufficient_speech', 'unusable_voice_sample', 'identity_missing_target'}:
        return 'Nghe nguồn và kiểm tra ranh giới câu, khoảng lặng hoặc chất lượng âm thanh trước khi thử lại.'
    if reason in {'identity_missing_anchors', 'identity_missing_rival', 'identity_unavailable', 'identity_invalid', 'identity_budget'}:
        return 'Kiểm tra hồ sơ mẫu giọng hoặc dùng công cụ đối chứng âm học hiện có; không suy đoán khi thiếu mẫu.'
    if binary_mode:
        return 'Chọn câu để phân tích lại Nam/Nữ, hoặc nghe và gán vai thủ công.'
    return 'Nghe và gán vai thủ công. Kiểm tra lại theo nhóm Nam/Nữ chỉ khả dụng trong chế độ tương ứng.'


# Optional session metadata: diagnostic evidence only, never a casting command.
def encode_session_evidence(source, cues, saved):
    from pathlib import Path
    from .media_integrity import source_signature
    if not saved or not source:
        return None
    identity = source_signature(source)
    if saved[:2] != (str(Path(source).resolve()), identity):
        return None
    evidence = reconcile_evidence(cues, saved[2])
    if evidence is None:
        return None
    return {'schema': 1, 'identity': list(identity), 'keys': list(evidence[0]),
            'labels': list(evidence[1]), 'reasons': [[i, r] for i, r in evidence[2].items()
                if type(i) is int and 0 <= i < len(cues) and isinstance(r, str) and 0 < len(r) <= 128]}


def decode_session_evidence(source, cues, data):
    from pathlib import Path
    from .media_integrity import source_signature
    if not source or not isinstance(data, dict) or type(data.get('schema')) is not int or data['schema'] != 1:
        return None
    try:
        identity = source_signature(source)
    except (OSError, ValueError):
        return None
    stored = data.get('identity')
    if not isinstance(stored, list) or len(stored) != len(identity) or any(type(a) is not type(b) or a != b for a,b in zip(stored, identity)):
        return None
    keys, labels = data.get('keys'), data.get('labels')
    if (not isinstance(keys, list) or not isinstance(labels, list) or len(keys) != len(labels)
            or any(not isinstance(k, str) or len(k) != 64 or any(c not in '0123456789abcdef' for c in k) for k in keys)
            or any(not isinstance(label, str) and label is not None for label in labels)):
        return None
    entries = data.get('reasons')
    if not isinstance(entries, list) or len(entries) > len(keys):
        return None
    reasons = {}
    for entry in entries:
        if not isinstance(entry, list) or len(entry) != 2:
            return None
        i, reason = entry
        if type(i) is not int or not 0 <= i < len(keys) or i in reasons or not isinstance(reason, str) or not 0 < len(reason) <= 128:
            return None
        reasons[i] = reason
    evidence = reconcile_evidence(cues, (tuple(keys), tuple(labels), reasons))
    return (str(Path(source).resolve()), identity, evidence) if evidence is not None else None


def plan_manual_roles(cues, requested, role, protect, locks, *, allow_locked=False):
    """Validate the complete manual transaction before any persistent writes."""
    from .speech_timing import edit_locks, locked_rows
    keys = cue_keys(cues)
    labels = [c.speaker for c in cues]
    requested = list(requested)
    if not isinstance(role, str) or not role.strip() or retry_rows([role]) or not requested or any(type(i) is not int or not 0 <= i < len(cues) for i in requested):
        raise ValueError('Vai hoặc phạm vi không hợp lệ.')
    rows = sorted(set(requested))
    if not allow_locked and set(rows) & locked_rows(keys, labels, locks):
        raise ValueError('Có câu đã khóa; hãy duyệt riêng để thay đổi.')
    for i in rows: labels[i] = role
    updated = edit_locks(keys, labels, locks, rows, protect)
    if protect and not set(rows) <= locked_rows(keys, labels, updated):
        raise ValueError('Có câu trùng nội dung và timecode; không thể khóa.')
    return labels, updated, rows
