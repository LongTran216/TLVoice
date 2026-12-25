"""Pure, dependency-free workspace utilities for the 12.5 architecture."""
import unicodedata
from functools import lru_cache

def normalize_query(value):
    value = unicodedata.normalize("NFD", str(value or "").casefold())
    return "".join(ch for ch in value if unicodedata.category(ch) != "Mn").replace("đ", "d").strip()

def rank_workspaces(entries, query):
    """Return (id, label) pairs in stable relevance order; blank means all."""
    needle = normalize_query(query)
    synonyms = {"tts": "sach", "clone": "clone", "audiobook": "sach",
                "subtitle": "phu de", "sub": "phu de", "jobs": "tac vu",
                "library": "thu vien", "settings": "cai dat", "video": "video"}
    needle = synonyms.get(needle, needle)
    results = []
    for position, (identifier, label) in enumerate(entries):
        normalized = normalize_query(label)
        if not needle or needle in normalized:
            score = 0 if normalized.startswith(needle) else 1
            results.append((score, position, identifier, label))
    return [(identifier, label) for _, _, identifier, label in sorted(results)]

def fit_rect_to_screen(rect, available, minimum=(760, 540)):
    """Clamp saved geometry to an available screen without exceeding its bounds."""
    x, y, w, h = map(int, rect)
    sx, sy, sw, sh = map(int, available)
    mw, mh = map(int, minimum)
    if sw <= 0 or sh <= 0:
        return (x, y, w, h)
    w = min(max(w, min(mw, sw)), sw)
    h = min(max(h, min(mh, sh)), sh)
    x = max(sx, min(x, sx + sw - w))
    y = max(sy, min(y, sy + sh - h))
    return (x, y, w, h)


def preview_height(width, aspect, available, minimum=180, maximum=680):
    """Bound preview height without allowing portrait media to dominate the page."""
    import math
    aspect = float(aspect)
    if not math.isfinite(aspect) or aspect <= 0:
        aspect = 16 / 9
    return max(minimum, min(maximum, max(minimum, int(available)), round(max(1, width) / aspect)))


def compact_navigation(width, preferred, currently_compact):
    """Preserve user preference; hysteresis avoids resize oscillation."""
    return bool(preferred or width < (1080 if currently_compact else 980))


def fit_client_to_screen(rect, available, margins, minimum=(760, 540)):
    """Clamp Qt client geometry while reserving native window decorations."""
    l, t, r, b = (max(0, int(v)) for v in margins)
    x, y, w, h = rect
    frame = (x-l, y-t, w+l+r, h+t+b)
    mw, mh = minimum
    x, y, w, h = fit_rect_to_screen(frame, available, (mw+l+r, mh+t+b))
    return x+l, y+t, max(1, w-l-r), max(1, h-t-b)


def find_dialogue_row(rows, query, current=-1):
    """Find next matching cue without filtering or reordering the authoritative table."""
    query = normalize_query(query)
    if not query or not rows:
        return None
    if query.startswith('#') and query[1:].isdigit():
        index = int(query[1:]) - 1
        return index if 0 <= index < len(rows) else None
    for step in range(1, len(rows)+1):
        index = (current + step) % len(rows)
        if query in normalize_query(rows[index]):
            return index
    return None


def vertical_video_workspace(width, currently_vertical=False):
    """Native splitter reflow with hysteresis to avoid orientation oscillation."""
    return width < (1180 if currently_vertical else 1080)


@lru_cache(maxsize=512)
def speaker_track_color(label):
    """Stable across processes, not a gender/identity prediction."""
    import hashlib
    label = str(label or '').strip()
    if not label or normalize_query(label) in ('chua ro', 'chua xac dinh', 'chua gan'):
        return '#525a68'
    palette = ('#365b91', '#67518e', '#286c61', '#87543c', '#805071', '#476b37', '#675f38', '#385f73')
    return palette[int.from_bytes(hashlib.sha256(label.encode('utf-8')).digest()[:2], 'big') % len(palette)]


def wide_video_workspace(width, currently_wide=False):
    """Hysteresis for three-column editing; no repeated widget reparenting."""
    return width >= (1240 if currently_wide else 1320)


def dialogue_browser_left(width, preference='left', previously_left=False):
    """Use available content width (logical pixels), not monitor resolution."""
    if preference == 'below':
        return False
    if preference == 'auto':
        return wide_video_workspace(width, previously_left)
    return width >= (870 if previously_left else 950)


def workspace_split_sizes(saved, defaults):
    """Reject incomplete/hidden-panel snapshots and corrupted settings."""
    from .composer_layout_state import valid_splitter_sizes
    if isinstance(saved, str) and len(saved) <= 100:
        parts = saved.split(',')
        if all(p.strip().isascii() and p.strip().isdigit() for p in parts):
            saved = [int(p) for p in parts]
    if valid_splitter_sizes(saved, len(defaults), 32768):
        return list(saved)
    return list(defaults)


def narration_inspector(source):
    """Describe a narration source without probing or decoding media."""
    from pathlib import Path
    if not source or not str(source).strip():
        return 'Chưa có file thuyết minh.\nChọn hoặc tạo audio trước khi nghe.', False
    path = Path(source)
    try:
        if not path.is_file():
            return f'{path.name}\nKhông tìm thấy tệp thuyết minh.', False
        size = path.stat().st_size
    except OSError:
        return f'{path.name}\nKhông thể truy cập tệp.', False
    if size <= 0:
        return f'{path.name}\nTệp rỗng.', False
    return f'{path.name}\n{size / 1048576:.2f} MiB · Có tệp để nghe thử', True


def active_dialogue_row(current, selected, count):
    """Qt current index can survive deselection; only selected rows are actionable."""
    valid = {row for row in selected if 0 <= row < count}
    if current in valid:
        return current
    return min(valid, default=-1)
