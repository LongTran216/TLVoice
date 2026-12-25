"""Conservative speech evidence inside a cue; never assert text alignment."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SpeechTiming:
    start_ms: int | None
    end_ms: int | None
    speech_ms: int
    span_count: int
    flags: tuple[str, ...]
    spans_ms: tuple[tuple[int, int], ...] = ()
    silent_rival_clear: bool = False


def normalize_spans(spans, length):
    merged = []
    for a, b in sorted(spans):
        a, b = max(0, int(a)), min(length, int(b))
        if b <= a:
            continue
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    return merged


def cue_evidence(spans, length, origin_ms, rate=16000, tolerance_ms=250):
    spans = normalize_spans(spans, length)
    if not spans:
        return SpeechTiming(None, None, 0, 0, ('no_speech',))
    ms = lambda samples: round(samples * 1000 / rate)
    flags = []
    if ms(spans[0][0]) > tolerance_ms:
        flags.append('leading_gap')
    if ms(length-spans[-1][1]) > tolerance_ms:
        flags.append('trailing_gap')
    if any(ms(b[0]-a[1]) > 700 for a,b in zip(spans,spans[1:])):
        flags.append('multiple_regions')
    total = ms(sum(b-a for a,b in spans))
    if total < 350:
        flags.append('short_speech')
    return SpeechTiming(origin_ms+ms(spans[0][0]), origin_ms+ms(spans[-1][1]), total, len(spans), tuple(flags),
                        tuple((origin_ms+ms(a), origin_ms+ms(b)) for a,b in spans))


def evidence_text(evidence):
    labels = {'no_speech':'Không phát hiện lời thoại', 'leading_gap':'Có khoảng lặng đầu câu',
              'trailing_gap':'Có khoảng lặng cuối câu', 'multiple_regions':'Nhiều vùng lời thoại tách biệt',
              'short_speech':'Mẫu lời thoại ngắn', 'too_long':'Câu quá dài; chưa đo toàn vùng',
              'outside_audio':'Timecode ngoài âm thanh', 'strong_window_consensus':'Các cửa sổ giọng đồng thuận mạnh', 'unusable_voice_sample':'Mẫu giọng quá yếu, clipping hoặc không hợp lệ', 'voice_conflict':'Các mẫu giọng cho kết quả Nam/Nữ mâu thuẫn'}
    details = '; '.join(labels.get(f,f) for f in evidence.flags) or 'Không phát hiện khoảng lặng lớn'
    if evidence.start_ms is not None:
        details += f' | Vùng VAD: {evidence.start_ms}–{evidence.end_ms} ms; lời thoại {evidence.speech_ms} ms'
    return details + ' (chỉ tham khảo; không xác nhận nội dung khớp timecode)'


def retry_rows(labels):
    return [i for i, label in enumerate(labels) if not label.strip() or 'Chưa xác định' in label or 'Chưa rõ' in label]


def locked_rows(keys, labels, locks):
    """A lock protects the exact cue and label, never another duplicate/edited cue."""
    from collections import Counter
    counts = Counter(keys)
    return {i for i, (key, label) in enumerate(zip(keys, labels))
            if counts[key] == 1 and label.strip() and locks.get(key) == label}


def edit_locks(keys, labels, locks, rows, enabled):
    from collections import Counter
    counts = Counter(keys)
    result = dict(locks)
    for i in rows:
        if 0 <= i < len(keys) and counts[keys[i]] == 1:
            if enabled and labels[i].strip():
                result[keys[i]] = labels[i]
            elif not enabled:
                result.pop(keys[i], None)
    return result
