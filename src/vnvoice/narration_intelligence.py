"""Conservative, offline narration planning. No automatic semantic rewriting."""
import re
from datetime import date
import unicodedata

ADAPTIVE_POLICY = 'adaptive-text-v4'

POLICY = 'semantic-v3'
PRONUNCIATION_POLICY = 'semantic-v3-vi-datetime-v1'

def narration_policy(pronunciation=False):
    return PRONUNCIATION_POLICY if pronunciation else POLICY

# Only explicit number + space + unambiguous measurement symbol. Preserve
# decimals, identifiers, ranges and ambiguous abbreviations rather than guess.
_UNITS = {'km':'ki lô mét', 'cm':'xen ti mét', 'mm':'mi li mét', 'kg':'ki lô gam', '°C':'độ C'}
_UNIT_PATTERN = re.compile(r'(?<![\w.,+\-–—−/])([0-9]+)[ \t\u00a0\u202f]+(km|cm|mm|kg|°C)(?![\w/²³])')
# A spaced operator or another numeric token may be part of a range,
# fraction, identifier or compound unit. Leave it to the SDK unchanged.
_LEFT_COMPOUND = re.compile(r'(?:[0-9][ \t\u00a0\u202f]*[.,:–—−+\-/×*][ \t\u00a0\u202f]*|[0-9][ \t\u00a0\u202f]+|[+\-–—−/][ \t\u00a0\u202f]+)$')
_RIGHT_COMPOUND = re.compile(r'^[ \t\u00a0\u202f]*(?:[/·×*^²³−–—-]|\.[ \t]*[0-9]|\b(?:m|s|h|kg|km|cm|mm)\b)')


def _expand_unit(match):
    text = match.string
    if _LEFT_COMPOUND.search(text[max(0, match.start()-128):match.start()]) or _RIGHT_COMPOUND.match(text[match.end():match.end()+128]):
        return match.group(0)
    return match[1] + ' ' + _UNITS[match[2]]


# Only explicitly labelled Vietnamese dates/times. Do not infer bare numbers,
# invalid dates, ISO strings, offsets, ranges or ratios.
_DATE = re.compile(r'(?<![\w/.:@-])(ngày)[ \t\u00a0\u202f]+([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})(?![\w/:+−–—-]|[.,][0-9])', re.IGNORECASE)
_TIME = re.compile(r'(?<![\w/.:@-])(lúc)[ \t\u00a0\u202f]+([0-9]{1,2}):([0-9]{2})(?![\w/:+−–—-]|[.,][0-9])', re.IGNORECASE)
_FOLLOWING_EXPRESSION = re.compile(r'^[ \t\u00a0\u202f]*(?:[/+−–—-]|\b(?:UTC|GMT|AM|PM|đến|tới|giờ|phút)\b)', re.IGNORECASE)


def _safe_suffix(match):
    return not _FOLLOWING_EXPRESSION.match(match.string[match.end():match.end()+32])


def _expand_date(match):
    day, month, year = map(int, match.groups()[1:])
    if not _safe_suffix(match) or year < 1000:
        return match[0]
    try:
        date(year, month, day)
    except ValueError:
        return match[0]
    return f'{match[1]} {day} tháng {month} năm {year}'


def _expand_time(match):
    hour, minute = map(int, match.groups()[1:])
    if hour > 23 or minute > 59 or not _safe_suffix(match):
        return match[0]
    return f'{match[1]} {hour} giờ {minute} phút'


def prepare_narration(text, pronunciation=False):
    text = unicodedata.normalize('NFC', text)
    if pronunciation:
        text = _UNIT_PATTERN.sub(_expand_unit, text)
        text = _DATE.sub(_expand_date, text)
        text = _TIME.sub(_expand_time, text)
    return text


# Protect only recognizable, bounded expressions. Never guess personal names
# or rewrite the text. Horizontal whitespace must not cross paragraphs.
_H = r"[ \t\u00a0\u202f]+"
_NUM = r"[0-9]{1,12}(?:[.,][0-9]{1,8})?"
_PROTECTED = re.compile(
    r"(?<!\w)(?:ngày" + _H + r"[0-9]{1,2}(?:/[0-9]{1,2}/[0-9]{4}|" + _H + r"tháng" + _H + r"[0-9]{1,2}" + _H + r"năm" + _H + r"[0-9]{4})"
    r"|lúc" + _H + r"[0-9]{1,2}(?::[0-9]{2}|" + _H + r"giờ" + _H + r"[0-9]{1,2}" + _H + r"phút)"
    r"|" + _NUM + _H + r"(?:ki" + _H + r"lô" + _H + r"(?:mét|gam)|xen" + _H + r"ti" + _H + r"mét|mi" + _H + r"li" + _H + r"mét|độ" + _H + r"C|km(?:/h)?|cm|mm|kg|°C|m|g|%))(?!\w)", re.IGNORECASE)


def _protected_boundaries(window, limit):
    # Expressions longer than the budget cannot be kept intact. The hard
    # cap always wins. Return spans in local offsets, not modified text.
    return [(m.start(), m.end()) for m in _PROTECTED.finditer(window)
            if m.end()-m.start() <= limit]


def narration_chunks(text, max_chars, *, semantic=False, pronunciation=False, adaptive=False):
    from .text_tools import split_text
    if not adaptive and not semantic and not pronunciation:
        return split_text(text,max_chars)
    text = prepare_narration(text, pronunciation)
    if not semantic and not adaptive:
        return split_text(text,max_chars)
    if not isinstance(max_chars,int) or max_chars<1:
        raise ValueError('Kích thước đoạn không hợp lệ')
    # Preserve punctuation and non-whitespace characters exactly, including CJK.
    # Prefer paragraphs, then sentence, clause, whitespace; hard cap last resort.
    result=[]
    text=text.strip()
    pos=0
    while pos < len(text):
        limit = max_chars
        if adaptive:
            sample = text[pos:pos+max_chars]
            # Retain the conservative CJK cap. Punctuation density alone is
            # not evidence of a higher speaking load in Vietnamese prose.
            cjk = sum('\u3400' <= ch <= '\u9fff' for ch in sample)
            if cjk >= len(sample)*.35:
                limit = max(1, int(max_chars*.75))
        if len(text)-pos <= limit:
            result.append(text[pos:]); break
        window=text[pos:pos+limit+1]
        protected = _protected_boundaries(text[pos:pos+limit+128], limit)
        def allowed(offset):
            return not any(a < offset < b for a,b in protected)
        cut=0
        boundaries = [(r'\n\s*\n',.40),(r'[.!?…。！？][”’」』\"]*(?=\s|$)|[。！？]',.40),(r'[,;:，；、](?=\s|$)|[，；、]',.55),(r'\s+',.65)]
        if adaptive:
            # Prefer well-filled chunks; fall back to any word boundary.
            boundaries = [(boundaries[0][0],.70), (boundaries[1][0],.80),
                          (boundaries[2][0],.85), (boundaries[3][0],0)]
        def offsets(pattern):
            for match in re.finditer(pattern, window):
                # A whitespace run can start exactly at the cap. The start
                # is the actual spoken-text boundary; trailing spaces do not
                # consume model input. Keep legacy semantic-only behavior.
                yield match.start() if adaptive and pattern == r'\s+' else match.end()
        for pattern,minimum in boundaries:
            options=[offset for offset in offsets(pattern) if 0<offset<=limit and limit*minimum<=offset and allowed(offset)]
            if options:
                cut=options[-1];break
        # When only two chunks should be needed, avoid a greedy sentence
        # boundary that leaves a third tiny chunk. Never cross a selected
        # paragraph boundary, split a protected expression, or relax CJK caps.
        if (adaptive and limit == max_chars and cut and
                limit < len(text)-pos <= 2*limit+1 and
                len(text)-pos-cut > limit and
                not re.search(r'\n\s*\n', window[:cut])):
            # Compute the earliest feasible cut once, accounting for the
            # separator that will be stripped before the next chunk.
            needed = max(1, len(text)-pos-limit)
            while needed>1 and text[pos+needed-1].isspace():
                needed-=1
            for pattern, _ in boundaries[1:]:
                candidates = [offset for offset in offsets(pattern)
                              if needed<=offset<=limit and allowed(offset)]
                if candidates:
                    cut = candidates[-1]
                    break
        if not cut:
            # The window may end inside a whitespace run. Its start is also
            # a valid boundary, unlike a hard cut inside an ordinary word.
            cut=max((m.start() for m in re.finditer(r"\s+",window) if 0<m.start()<=limit and allowed(m.start())),default=0)
        if not cut:
            # A protected expression may start just before the hard limit.
            cut = max((a for a,b in protected if 0<a<limit<b), default=0) or limit
        while cut>1 and unicodedata.combining(text[pos+cut]):cut-=1
        part=text[pos:pos+cut].strip()
        if part:result.append(part)
        pos+=cut
        while pos<len(text) and text[pos].isspace():pos+=1
    return result


def parse_chapter_selection(value):
    """Return merged inclusive intervals without expanding arbitrary ranges."""
    if not value or not value.strip():return ()
    intervals=[]
    for token in value.split(','):
        match=re.fullmatch(r'\s*([0-9]{1,7})(?:\s*-\s*([0-9]{1,7}))?\s*',token)
        if not match:raise ValueError('Phạm vi chương không hợp lệ. Ví dụ: 1,3-5')
        a=int(match[1]);b=int(match[2] or a)
        if not 1<=a<=b:raise ValueError('Phạm vi chương phải tăng dần và bắt đầu từ 1.')
        intervals.append((a,b))
    merged=[]
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]+1:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else:merged.append((a,b))
    return tuple(merged)
