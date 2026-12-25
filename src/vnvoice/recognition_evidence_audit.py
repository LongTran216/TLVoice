"""Conservative review hints, not language identification or speech proof."""
import re
import unicodedata

def review_hints(text, start_ms, end_ms, language="auto"):
    text = unicodedata.normalize("NFKC", text)
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return ("Không có ký tự lời thoại",)
    hints = []
    duration = end_ms - start_ms
    if duration < 350 and len(letters) >= 4:
        hints.append("Câu rất ngắn · kiểm tra timecode")
    # Only flag clearly incompatible dominant scripts; names/loanwords are allowed.
    def script(c):
        n = unicodedata.name(c, "")
        if "HANGUL" in n: return "ko"
        if "HIRAGANA" in n or "KATAKANA" in n: return "ja"
        if "CJK" in n: return "han"
        if "CYRILLIC" in n: return "cyrl"
        if "LATIN" in n: return "latin"
        return "other"
    expected = {"zh":{"han"}, "ja":{"han","ja"}, "ko":{"han","ko"},
                "vi":{"latin"}, "en":{"latin"}, "ru":{"cyrl"}}.get(language.lower().split("-")[0])
    if expected and len(letters) >= 4:
        counts = [script(c) for c in letters]
        if sum(s in expected for s in counts) == 0 and max(counts.count(s) for s in set(counts)) >= .8*len(counts):
            hints.append("Chữ viết khác ngôn ngữ nguồn · cần nghe")
    tokens = re.findall(r"[^\W_]+", text.casefold(), flags=re.UNICODE)
    from .recognition_loop_guard import loop_risk
    if loop_risk(text):
        hints.append("Lặp nhận dạng kéo dài · cần kiểm chứng")
    elif len(tokens) >= 4 and len(set(tokens)) == 1:
        hints.append("Lặp từ bất thường · cần nghe")
    elif re.search(r"(.{2,12})\1{3,}", re.sub(r"\s+", "", text)):
        hints.append("Lặp cụm bất thường · cần nghe")
    return tuple(hints)

def overlap_hints(cues):
    """Flag every overlapping candidate, not merely the later one. O(n log n).
    Touching endpoints are not overlaps; original row order is preserved.
    """
    ordered = sorted((c.start_ms,c.end_ms,i) for i,c in enumerate(cues)
                     if c.end_ms > c.start_ms)
    flagged = set()
    far_end, far_index = -1, None
    for start,end,i in ordered:
        if start < far_end:
            flagged.update((i,far_index))
        if end > far_end:
            far_end,far_index = end,i
    return flagged

def audit_existing(cues, language="auto"):
    """Read-only hints for existing subtitles, retaining original row numbers."""
    cues = list(cues)
    return [(i+1,h) for i,c in enumerate(cues)
            for h in review_hints(c.text,c.start_ms,c.end_ms,language)]


def conflict_groups(cues):
    """Connected overlap components in original row indices; touching is allowed."""
    ordered = sorted((c.start_ms,c.end_ms,i) for i,c in enumerate(cues)
                     if c.end_ms > c.start_ms)
    groups = []
    current = []
    edge = None
    for start,end,i in ordered:
        if edge is not None and start >= edge:
            if len(current)>1:
                groups.append(tuple(current))
            current = []
            edge = None
        current.append(i)
        edge = end if edge is None else max(edge,end)
    if len(current)>1:
        groups.append(tuple(current))
    return tuple(groups)


def conflict_review_labels(cues, rows):
    """Explain review priority, not probability of transcription correctness.
    Never choose a winner: fewer existing warnings is only a review heuristic.
    """
    if len(cues)!=len(rows):
        raise ValueError("Danh sách bằng chứng không khớp")
    labels = {}
    for number,group in enumerate(conflict_groups(cues),1):
        for i in group:
            warning = rows[i].warning
            # Exclude overlap warnings already attached by the earlier batch.
            other = [v.strip() for v in warning.split(" · ")
                     if v.strip() and "Chồng timecode" not in v and v.strip()!="cần nghe"]
            priority = "Có cảnh báo khác" if other else "Ít cảnh báo khác"
            labels[i] = f"Nhóm xung đột {number} ({len(group)} câu) · {priority} · nghe đối chiếu"
    return labels


def acoustic_priorities(cues, spans, duration_ms):
    """Rank by speech overlap only; missing maps give no priority.
    VAD overlap is not a calibrated confidence score.
    """
    from .word_acoustic_audit import audit_words
    from bisect import bisect_right
    if spans is None or duration_ms <= 0:
        return {}
    spans = list(spans)
    if audit_words([], spans, duration_ms) is None or not spans:
        return {}
    ends = [b for a,b in spans]
    starts = [a for a,b in spans]
    sums = [0]
    for a,b in spans:
        sums.append(sums[-1]+b-a)
    def integral(t):
        i=bisect_right(ends,t)
        return sums[i]+(max(0,min(t,ends[i])-starts[i]) if i<len(starts) else 0)
    return {i:(integral(c.end_ms)-integral(c.start_ms))/(c.end_ms-c.start_ms)
            for i,c in enumerate(cues)
            if 0<=c.start_ms<c.end_ms<=duration_ms}
