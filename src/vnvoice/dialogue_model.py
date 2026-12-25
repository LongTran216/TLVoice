"""Stable editor identities and immutable lookup snapshots (no Qt dependency).

The existing editor table remains the authoritative store in RC96. IDs are
metadata, not ASR speaker IDs or SRT sequence numbers.
"""
from bisect import bisect_right
from heapq import heappush, heappop
from uuid import uuid4, UUID
from dataclasses import dataclass


def new_id():
    return uuid4().hex


def valid_id(value):
    if not isinstance(value, str) or len(value) != 32:
        return False
    try:
        return UUID(hex=value).hex == value
    except ValueError:
        return False


def normalize_ids(values, count):
    """Repair absent, invalid or duplicate IDs from older/session data."""
    values = values if isinstance(values, (list, tuple)) else ()
    seen = set()
    out = []
    for i in range(count):
        value = values[i] if i < len(values) else None
        if not valid_id(value) or value in seen:
            value = new_id()
            while value in seen:
                value = new_id()
        seen.add(value)
        out.append(value)
    return tuple(out)


@dataclass(frozen=True)
class CaptionIndex:
    starts: tuple
    rows: tuple

    @classmethod
    def build(cls, intervals):
        """Half-open intervals; preserve first table row on overlaps."""
        events = {}
        for row, start, end in intervals:
            if 0 <= start < end:
                events.setdefault(start, []).append((row, end))
                events.setdefault(end, [])
        heap, starts, rows = [], [], []
        for t in sorted(events):
            for row, end in events[t]:
                heappush(heap, (row, end))
            while heap and heap[0][1] <= t:
                heappop(heap)
            active = heap[0][0] if heap else -1
            if not rows or rows[-1] != active:
                starts.append(t); rows.append(active)
        return cls(tuple(starts), tuple(rows))

    def at(self, position):
        i = bisect_right(self.starts, position) - 1
        return self.rows[i] if i >= 0 else -1


@dataclass(frozen=True)
class DialogueRecord:
    """Immutable projection shared by timeline, editor and legacy AI adapters."""
    uid: str
    start_ms: int
    end_ms: int
    text: str
    x: int
    y: int
    speaker: str

    def cue(self):
        from .video_tools import Cue
        return Cue(self.start_ms, self.end_ms, self.text, self.x, self.y, speaker=self.speaker)

    def dubbing_key(self):
        # Position/font changes do not invalidate spoken audio.
        return (self.uid, self.start_ms, self.end_ms, self.text, self.speaker)


def records_from_rows(rows, ids):
    from .video_tools import parse_time
    if len(rows) != len(ids) or len(set(ids)) != len(ids) or not all(map(valid_id, ids)):
        raise ValueError('Định danh câu không hợp lệ.')
    records = []
    for i, (row, uid) in enumerate(zip(rows, ids)):
        try:
            start, end = parse_time(row[0]), parse_time(row[1])
            x, y = map(int, row[3].split(','))
            if end <= start:
                raise ValueError('thời gian không hợp lệ')
            records.append(DialogueRecord(uid, start, end, row[2], x, y, (row[4] or '').strip()))
        except (ValueError, TypeError, AttributeError, IndexError) as exc:
            raise ValueError(f'Dòng {i+1}: dữ liệu câu không hợp lệ') from exc
    return tuple(records)


def preserve_translation_link(link, source, before, after):
    """Keep original text for existing IDs after an explicitly edited translation.

    Require an already valid source link and unchanged time windows. This is
    provenance preservation, not acoustic alignment. Never invent a link for a
    new cue or carry a link across source changes.
    """
    from .cue_alignment import valid_source_link, make_source_link
    from .media_integrity import source_unchanged
    try:
        original = valid_source_link(link, source, [r.cue() for r in before])
        if original is None or not after:
            return None
        known = {r.uid: (r, c) for r, c in zip(before, original)}
        if len(known) != len(before) or len({r.uid for r in after}) != len(after):
            return None
        kept = []
        for record in after:
            old, cue = known[record.uid]
            if (record.start_ms, record.end_ms) != (old.start_ms, old.end_ms):
                return None
            kept.append(cue)
        if not source_unchanged(source, link[1]):
            return None
        return make_source_link(source, [r.cue() for r in after], kept, link[4])
    except (OSError, ValueError, TypeError, KeyError):
        return None


def dubbing_fingerprint(records, voice_map, settings):
    """Detect changed dialogue/voice settings; not an engine cache key."""
    from hashlib import sha256
    import json
    payload = [tuple(r.dubbing_key() for r in records), sorted(voice_map.items()), settings]
    return sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, allow_nan=False).encode('utf-8')).hexdigest()
