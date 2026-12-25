"""Conservative reference-lyrics alignment to existing ASR cues, not forced audio alignment."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
import unicodedata
from pathlib import Path

MAX_LINES = 10000
MAX_LINE = 1000
MAX_BYTES = 2_000_000


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFC', text).casefold()
                   if not c.isspace() and not unicodedata.category(c).startswith('P'))


def read_reference(path):
    with Path(path).open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('File lời bài hát quá lớn.')
    return reference_lines(raw.decode('utf-8-sig'))


def reference_lines(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines or len(lines) > MAX_LINES or any(len(line)>MAX_LINE or not normalized(line) or '\x00' in line for line in lines):
        raise ValueError('Cần lời bài hát TXT UTF-8, mỗi câu một dòng, không chứa dòng bất hợp lệ.')
    return lines


@dataclass(frozen=True)
class Match:
    cue_index: int
    reference_index: int
    kind: str
    similarity: float


def align_reference(cues, lines):
    """Only unambiguous ordered exact matches, plus isolated anchored fuzzy suggestions.
    No timestamps inferred for unmatched reference lines. Exact lookup is indexed.
    """
    if not lines or len(lines)>MAX_LINES or any(not isinstance(line,str) or not line.strip() or len(line)>MAX_LINE or not normalized(line) or '\x00' in line or '\n' in line or '\r' in line for line in lines):
        raise ValueError('Dòng lời tham chiếu không hợp lệ.')
    if not cues or len(cues)>MAX_LINES:
        raise ValueError('Cần phụ đề đã nhận dạng (tối đa 10.000 dòng).')
    previous = 0
    for cue in cues:
        if not (type(cue.start_ms) is int and type(cue.end_ms) is int and previous<=cue.start_ms<cue.end_ms) or not isinstance(cue.text,str) or len(cue.text)>MAX_LINE:
            raise ValueError('Phụ đề cần đúng thứ tự, không chồng lấn và có timecode hợp lệ.')
        previous = cue.end_ms
    index = defaultdict(list)
    for j,line in enumerate(lines): index[normalized(line)].append(j)
    keys = [normalized(c.text) for c in cues]
    candidates = [(i,index[k]) for i,k in enumerate(keys) if k and k in index]
    earliest = {}; latest = {}; last = -1
    for i,positions in candidates:
        p=bisect_right(positions,last)
        if p==len(positions):
            return [], {'unmatched_reference':list(range(len(lines))), 'unmatched_cues':list(range(len(cues))), 'order_conflict':True}
        last=positions[p]; earliest[i]=last
    last=len(lines)
    for i,positions in reversed(candidates):
        p=bisect_left(positions,last)-1
        if p<0: raise RuntimeError('Inconsistent alignment')
        last=positions[p]; latest[i]=last
    exact=[Match(i,j,'exact',1.) for i,j in earliest.items() if j==latest[i]]
    matches=list(exact)
    # An isolated unmatched line between adjacent verified anchors may be a typo.
    # Never infer timestamps for a missing entire line or guess among repeated choruses.
    for a,b in zip(exact,exact[1:]):
        if b.cue_index-a.cue_index!=2 or b.reference_index-a.reference_index!=2: continue
        i=a.cue_index+1; j=a.reference_index+1
        x,y=keys[i],normalized(lines[j])
        if i in earliest or min(len(x),len(y))<4 or max(len(x),len(y))>128: continue
        ratio=SequenceMatcher(None,x,y,autojunk=False).ratio()
        if ratio>=.8: matches.append(Match(i,j,'review',ratio))
    matches.sort(key=lambda m:m.cue_index)
    used_c={m.cue_index for m in matches}; used_r={m.reference_index for m in matches}
    return matches, {'unmatched_reference':[j for j in range(len(lines)) if j not in used_r], 'unmatched_cues':[i for i in range(len(cues)) if i not in used_c], 'order_conflict':False}


def apply_reference(cues, lines, matches, selected):
    """Return independent copies, retain original timecodes and all unselected cues."""
    chosen=set(selected)
    valid={m.cue_index:m for m in matches}
    if not chosen<=valid.keys(): raise ValueError('Đề xuất không hợp lệ.')
    return [replace(c,text=lines[valid[i].reference_index]) if i in chosen else replace(c) for i,c in enumerate(cues)]
