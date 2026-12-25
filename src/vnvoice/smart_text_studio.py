"""Smart Vietnamese text, glossary, subtitle segmentation & dubbing fit helpers.

Inspired by VideoLingo (Netflix-style segmentation & glossary injection) and
pyVideoTrans (multi-role dubbing fit timing).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
import json
from pathlib import Path
import re

_VN_CLAUSE_BREAKS = (
    'tuy nhiên', 'vì vậy', 'do đó', 'cho nên', 'bởi vì', 'nhưng mà',
    'nhưng', 'hoặc', 'trong khi', 'nếu như', 'mặc dù', 'đồng thời',
    'sau đó', 'tiếp theo', 'khi mà', 'để mà', 'mà', 'khi', 'nếu', 'vì',
)


@dataclass(frozen=True)
class GlossaryEntry:
    term: str
    reading: str
    whole_word: bool = True
    case_sensitive: bool = False
    note: str = ''


def load_glossary(path: str | Path) -> list[GlossaryEntry]:
    """Load a per-project pronunciation glossary from JSON or CSV."""
    p = Path(path)
    if not p.is_file():
        return []
    entries: list[GlossaryEntry] = []
    if p.suffix.lower() == '.csv':
        with p.open('r', encoding='utf-8-sig', newline='') as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                term = (row.get('term') or '').strip()
                reading = (row.get('reading') or '').strip()
                if term and reading:
                    entries.append(GlossaryEntry(
                        term=term,
                        reading=reading,
                        whole_word=str(row.get('whole_word', '1')).strip().lower() not in ('0', 'false', 'no'),
                        case_sensitive=str(row.get('case_sensitive', '0')).strip().lower() in ('1', 'true', 'yes'),
                        note=(row.get('note') or '').strip(),
                    ))
        return entries
    data = json.loads(p.read_text(encoding='utf-8-sig'))
    raw_items = data.get('entries', []) if isinstance(data, dict) else data
    if isinstance(data, dict) and 'entries' not in data:
        raw_items = [{'term': k, 'reading': v} for k, v in data.items() if isinstance(v, str)]
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        term = str(item.get('term') or '').strip()
        reading = str(item.get('reading') or '').strip()
        if term and reading:
            entries.append(GlossaryEntry(
                term=term,
                reading=reading,
                whole_word=bool(item.get('whole_word', True)),
                case_sensitive=bool(item.get('case_sensitive', False)),
                note=str(item.get('note') or '').strip(),
            ))
    return entries


def save_glossary(path: str | Path, entries: list[GlossaryEntry]) -> Path:
    """Save a per-project pronunciation glossary atomically as UTF-8 JSON."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'schema': 1,
        'entries': [
            {
                'term': e.term,
                'reading': e.reading,
                'whole_word': e.whole_word,
                'case_sensitive': e.case_sensitive,
                'note': e.note,
            }
            for e in entries
            if e.term.strip() and e.reading.strip()
        ],
    }
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(p)
    return p


def apply_glossary(text: str, entries: list[GlossaryEntry]) -> tuple[str, int]:
    """Apply pronunciation glossary replacements in a single longest-first pass.

    Single-pass matching prevents a shorter term from rewriting an already
    substituted reading (e.g. 'AI' matching inside the reading for 'AI Studio').
    Returns ``(transformed_text, replacement_count)``.
    """
    if not text or not entries:
        return text, 0
    ordered = sorted(
        (e for e in entries if e.term.strip()),
        key=lambda e: len(e.term),
        reverse=True,
    )
    parts: list[str] = []
    lookup: dict[str, GlossaryEntry] = {}
    for idx, entry in enumerate(ordered):
        group_name = f'g{idx}'
        escaped = re.escape(entry.term)
        sub = rf'(?<!\w){escaped}(?!\w)' if entry.whole_word else escaped
        parts.append(f'(?P<{group_name}>{sub})')
        lookup[group_name] = entry
    combined = re.compile('|'.join(parts), flags=re.IGNORECASE)

    def _repl(match: re.Match) -> str:
        gname = match.lastgroup
        entry = lookup[gname] if gname else None
        if entry is None:
            return match.group(0)
        if entry.case_sensitive and match.group(0) != entry.term:
            return match.group(0)
        return entry.reading

    replaced_count = 0

    def _counting_repl(match: re.Match) -> str:
        nonlocal replaced_count
        out = _repl(match)
        if out != match.group(0):
            replaced_count += 1
        return out

    return combined.sub(_counting_repl, text), replaced_count


def _natural_split_point(words: list[str], target_chars: int) -> int:
    """Pick the best word index near target_chars favoring punctuation & Vietnamese conjunctions."""
    if len(words) <= 2:
        return 1
    best_idx = 1
    best_score = -1e9
    for i in range(1, len(words)):
        left = ' '.join(words[:i])
        right = ' '.join(words[i:])
        if not left or not right:
            continue
        score = -abs(len(left) - target_chars) * 1.2
        if left.endswith((',', ';', ':', '—', '–')):
            score += 18
        elif left.endswith(('.', '!', '?', '…')):
            score += 24
        right_low = right.lower()
        if any(right_low.startswith(kw + ' ') for kw in _VN_CLAUSE_BREAKS):
            score += 12
        # Avoid single short orphaned word on either side.
        if i == 1 or i == len(words) - 1:
            score -= 10
        if score > best_score:
            best_score = score
            best_idx = i
    return best_idx


def balance_subtitle_lines(text: str, max_chars_per_line: int = 42, max_lines: int = 2) -> list[str]:
    """Balance a short Vietnamese subtitle cue into 1–2 readable Netflix-style lines."""
    clean = re.sub(r'\s+', ' ', (text or '').strip())
    if not clean:
        return []
    if len(clean) <= max_chars_per_line or max_lines <= 1:
        return [clean]
    words = clean.split()
    if len(words) <= 1:
        return [clean]
    idx = _natural_split_point(words, len(clean) // 2)
    left = ' '.join(words[:idx])
    right = ' '.join(words[idx:])
    return [left, right]


def segment_vietnamese_subtitles(
    text: str,
    *,
    max_chars_per_line: int = 42,
    max_lines: int = 2,
) -> list[str]:
    """Split Vietnamese text into natural, Netflix-style subtitle cues."""
    max_cue = max_chars_per_line * max_lines
    clean = re.sub(r'\s+', ' ', (text or '').replace('\r\n', '\n')).strip()
    if not clean:
        return []
    sentences = [s.strip() for s in re.split(r'(?<=[.!?…])\s+', clean) if s.strip()]
    raw_cues: list[str] = []

    def _split_long(segment: str) -> None:
        segment = segment.strip()
        if not segment:
            return
        if len(segment) <= max_cue:
            raw_cues.append(segment)
            return
        words = segment.split()
        if len(words) <= 1:
            raw_cues.append(segment)
            return
        idx = _natural_split_point(words, min(max_cue, len(segment) // 2))
        _split_long(' '.join(words[:idx]))
        _split_long(' '.join(words[idx:]))

    for sentence in sentences:
        # First prefer splitting very long sentences on commas/semicolons.
        if len(sentence) > max_cue and any(sep in sentence for sep in ('; ', ': ', ', ')):
            parts = [p.strip() for p in re.split(r'(?<=[;:,])\s+', sentence) if p.strip()]
            buf = ''
            for part in parts:
                cand = f'{buf} {part}'.strip() if buf else part
                if len(cand) <= max_cue:
                    buf = cand
                else:
                    if buf:
                        _split_long(buf)
                    buf = part
            if buf:
                _split_long(buf)
        else:
            _split_long(sentence)

    return ['\n'.join(balance_subtitle_lines(c, max_chars_per_line, max_lines)) for c in raw_cues]


def assign_cue_timings(
    cues: list[str],
    start_seconds: float,
    end_seconds: float,
) -> list[dict]:
    """Distribute proportional start/end timestamps across segmented cues."""
    if not cues:
        return []
    total_dur = max(0.2, float(end_seconds) - float(start_seconds))
    weights = [max(1, len(re.sub(r'\s+', '', c))) for c in cues]
    total_w = sum(weights)
    out: list[dict] = []
    cursor = float(start_seconds)
    for i, (cue, w) in enumerate(zip(cues, weights)):
        end = float(end_seconds) if i == len(cues) - 1 else cursor + total_dur * (w / total_w)
        out.append({'index': i + 1, 'start': round(cursor, 3), 'end': round(end, 3), 'text': cue})
        cursor = end
    return out


def plan_smart_fit_timing(
    spoken_seconds: float,
    slot_seconds: float,
    *,
    leading_silence: float = 0.0,
    trailing_silence: float = 0.0,
    max_speedup: float = 1.18,
    min_slowdown: float = 0.92,
) -> dict:
    """Choose the least-distortive strategy to fit dubbed speech into a video slot."""
    if slot_seconds <= 0 or spoken_seconds <= 0:
        raise ValueError('Thời lượng phải lớn hơn 0.')
    trim_lead = max(0.0, min(leading_silence, spoken_seconds * 0.25))
    trim_trail = max(0.0, min(trailing_silence, spoken_seconds * 0.25))
    trimmed = max(0.05, spoken_seconds - trim_lead - trim_trail)
    ratio = trimmed / slot_seconds

    if abs(ratio - 1.0) <= 0.03:
        return {
            'strategy': 'exact_fit',
            'tempo': 1.0,
            'trim_leading': round(trim_lead, 3),
            'trim_trailing': round(trim_trail, 3),
            'estimated_seconds': round(trimmed, 3),
            'atempo_filter': '',
            'note': 'Vừa khít khung thoại; giữ nguyên tốc độ.',
        }
    if ratio <= max_speedup and ratio >= min_slowdown:
        return {
            'strategy': 'gentle_tempo',
            'tempo': round(ratio, 3),
            'trim_leading': round(trim_lead, 3),
            'trim_trailing': round(trim_trail, 3),
            'estimated_seconds': round(slot_seconds, 3),
            'atempo_filter': build_atempo_filter(ratio),
            'note': f'Chỉnh tốc độ nhẹ {ratio:.2f}× để khớp tự nhiên.',
        }
    if ratio > max_speedup:
        keep_pct = round((slot_seconds * max_speedup / trimmed) * 100)
        return {
            'strategy': 'needs_shorten',
            'tempo': round(max_speedup, 3),
            'trim_leading': round(trim_lead, 3),
            'trim_trailing': round(trim_trail, 3),
            'estimated_seconds': round(trimmed / max_speedup, 3),
            'atempo_filter': build_atempo_filter(max_speedup),
            'note': f'Thoại quá dài (cần {ratio:.2f}×). Nên rút gọn lời khoảng còn ~{keep_pct}% để tránh méo tiếng.',
        }
    return {
        'strategy': 'pad_silence',
        'tempo': 1.0,
        'trim_leading': round(trim_lead, 3),
        'trim_trailing': round(trim_trail, 3),
        'estimated_seconds': round(slot_seconds, 3),
        'atempo_filter': '',
        'note': f'Thoại ngắn hơn khung {slot_seconds - trimmed:.2f}s; giữ nguyên tốc độ và đệm im lặng.',
    }


def build_atempo_filter(tempo: float) -> str:
    """Build a valid FFmpeg atempo filter chain (supports values outside [0.5, 2.0])."""
    t = max(0.25, min(float(tempo), 4.0))
    parts: list[str] = []
    while t > 2.0:
        parts.append('atempo=2.0')
        t /= 2.0
    while t < 0.5:
        parts.append('atempo=0.5')
        t *= 2.0
    parts.append(f'atempo={t:.4f}')
    return ','.join(parts)
