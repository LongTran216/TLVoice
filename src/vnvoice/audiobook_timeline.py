"""Validated, read-only chapter playback plan for completed audiobook exports."""
from dataclasses import dataclass
from pathlib import Path
import json


@dataclass(frozen=True)
class Chapter:
    index: int
    title: str
    file: Path
    start_ms: int
    end_ms: int


def load_timeline(manifest):
    p = Path(manifest).resolve(strict=True)
    if p.stat().st_size > 32 * 1024 * 1024:
        raise ValueError('Manifest quá lớn.')
    data = json.loads(p.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('status') != 'completed':
        raise ValueError('Chỉ mở audiobook đã hoàn thành.')
    rows = data.get('chapter_timeline')
    if not isinstance(rows, list) or not rows:
        raise ValueError('Chưa có timeline; hãy xuất lại audiobook bằng RC178 trở lên.')
    result = []
    cursor = 0
    previous = 0
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('Mục chương không hợp lệ.')
        index, start, end = (row.get(k) for k in ('index','start_ms','end_ms'))
        name, title = row.get('file'), row.get('title')
        if (type(index) is not int or index <= previous or type(start) is not int or
                type(end) is not int or start != cursor or end <= start or
                not isinstance(title, str) or not isinstance(name, str) or not name or
                '/' in name or '\\' in name or ':' in name or name in ('.','..')):
            raise ValueError('Thứ tự, timecode hoặc đường dẫn chương không hợp lệ.')
        f = (p.parent / name).resolve(strict=True)
        if f.parent != p.parent or not f.is_file() or f.suffix.lower() not in ('.wav','.mp3') or not f.stat().st_size:
            raise ValueError('File audio không hợp lệ hoặc nằm ngoài thư mục audiobook.')
        result.append(Chapter(index,title,f,start,end))
        cursor, previous = end, index
    return tuple(result)


def locate(chapters, position_ms):
    """Return zero-based chapter and local position; exact boundaries select next chapter."""
    if not chapters:
        raise ValueError('Không có chương.')
    position = max(0, min(int(position_ms), chapters[-1].end_ms - 1))
    # Binary search without allocating a list of every chapter timestamp.
    lo, hi = 0, len(chapters)
    while lo < hi:
        mid = (lo + hi) // 2
        if chapters[mid].start_ms <= position:
            lo = mid + 1
        else:
            hi = mid
    i = lo - 1
    return i, position - chapters[i].start_ms


def clock(ms):
    sec = max(0,int(ms)) // 1000
    return f'{sec//3600:02d}:{sec//60%60:02d}:{sec%60:02d}'
