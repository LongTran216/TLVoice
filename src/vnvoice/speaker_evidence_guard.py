"""Shared conservative identity evidence validation; no inference or label mutation."""
from collections import Counter


def valid_interval(row):
    a,b = row.get('start_ms'),row.get('end_ms')
    return type(a) is int and type(b) is int and 0 <= a < b


def valid_identity(name):
    from .speaker_acoustic_workspace import valid_anchor_identity
    return (isinstance(name,str) and bool(name.strip())
            and not any(x in name.casefold() for x in ('chưa rõ','chưa xác định'))
            and valid_anchor_identity(name))


def unique_rows(report):
    rows = {}
    for row in report['rows']:
        i = row['row']
        if type(i) is not int or i < 1 or i in rows:
            raise ValueError('Dòng phụ đề không hợp lệ hoặc trùng.')
        rows[i] = row
    return rows


def independent_rows(rows):
    """Exclude all overlapping cues, even with a third non-reference cue."""
    ordered = sorted((r['start_ms'],r['end_ms'],i) for i,r in rows.items() if valid_interval(r))
    clean = set(); end = -1
    for j,(a,b,i) in enumerate(ordered):
        if a >= end and (j+1 == len(ordered) or ordered[j+1][0] >= b):
            clean.add(i)
        end = max(end,b)
    return clean


def trusted_anchors(rows, anchors, meta):
    if not meta.get('reference_banks_complete') or not {'duplicate_pcm_groups','valid_reference_rows'} <= meta.keys():
        return {}
    duplicates = {i for group in meta['duplicate_pcm_groups'] for i in group}
    counts = Counter(a['row'] for a in anchors)
    valid = set(meta['valid_reference_rows']) & independent_rows(rows)
    return {a['row']:a['identity'] for a in anchors
            if type(a['row']) is int and a['row'] in valid and counts[a['row']] == 1
            and a['row'] not in duplicates and valid_identity(a.get('identity'))
            and all(k not in a or a[k] == rows[a['row']].get(k) for k in ('text','start_ms','end_ms'))}
