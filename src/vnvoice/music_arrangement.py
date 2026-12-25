"""Offline section-aware lyric allocation; no claim of musical continuation."""
import re


def allocate(text, lengths):
    """Split at line/section boundaries where possible, preserving sung words."""
    if not lengths or any(n <= 0 for n in lengths):
        raise ValueError('Phân đoạn không hợp lệ')
    if len(lengths) == 1:
        return [text]
    # A line is indivisible unless it alone exceeds the target substantially.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    units = []
    for line in lines:
        if re.fullmatch(r'\[[^\]]+\]', line):
            units.append((line, 0))
        else:
            words = line.split()
            weight = lambda s: max(1, len(re.findall(r'[\u3400-\u9fff\u3040-\u30ff]', s)) + len(re.findall(r'[^\W_]+', re.sub(r'[\u3400-\u9fff\u3040-\u30ff]', ' ', s))))
            units.append((line, weight(line)))
    total = sum(w for _, w in units)
    target = max(1, total * max(lengths) / sum(lengths))
    expanded = []
    for line, w in units:
        if w > target * 1.5 and len(line.split()) > 1:
            words = line.split()
            group = max(1, int(target))
            expanded.extend((' '.join(words[j:j+group]), len(words[j:j+group])) for j in range(0,len(words),group))
        else:
            expanded.append((line, w))
    units = expanded
    total = sum(w for _, w in units)
    result = []; pos = used = elapsed = 0; duration = sum(lengths)
    for i, length in enumerate(lengths):
        elapsed += length
        goal = total * elapsed / duration
        start = pos
        while pos < len(units):
            line, weight = units[pos]
            if i < len(lengths)-1 and pos > start and used >= goal:
                break
            # Avoid leaving a section marker at the end of a segment.
            if i < len(lengths)-1 and weight == 0 and pos > start and used >= goal * .85:
                break
            used += weight; pos += 1
        while pos > start and units[pos-1][1] == 0 and i < len(lengths)-1:
            pos -= 1
        result.append('\n'.join(line for line, _ in units[start:pos]) or '[Instrumental]')
    return result


def arrangement_rows(lengths, overlap, lyrics, song):
    chunks = allocate(lyrics, lengths) if song else ['[Instrumental]'] * len(lengths)
    start = 0; rows = []
    for index, (seconds, chunk) in enumerate(zip(lengths, chunks, strict=True)):
        rows.append(dict(index=index, start=start, end=start+seconds, seconds=seconds, lyrics=chunk))
        start += seconds-overlap
    return rows
