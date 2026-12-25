"""Speaker assignment diagnostics; scores are NOT calibrated probabilities."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class CueAssessment:
    speaker: str
    score: float | None
    ambiguous: bool
    overlap: bool
    alternatives: tuple[str, ...] = ()

def _union_duration(intervals):
    if not intervals: return 0
    ordered = intervals if len(intervals) == 1 else sorted(intervals)
    start, end = ordered[0]
    total = 0
    for a, b in ordered[1:]:
        if a <= end:
            end = max(end, b)
        else:
            total += end - start
            start, end = a, b
    return total + end - start


def _scored_strength(samples):
    """Time-weighted support, counting each millisecond at most once.

    Where explicit scores overlap, use the lowest active score. Unscored
    turns retain the existing coverage-only behavior. Scores are heuristic,
    not probabilities; duplicate annotations must not increase confidence.
    """
    from collections import Counter
    from heapq import heappush, heappop
    if not samples:
        return 1.0
    if len(samples) == 1:
        return samples[0][2]
    events = sorted((point, delta, score) for a,b,score in samples
                    for point,delta in ((a,1),(b,-1)))
    active = Counter()
    heap = []
    last = events[0][0]
    weighted = 0.0
    covered = 0
    for point,delta,score in events:
        while heap and not active[heap[0]]:
            heappop(heap)
        if point > last and heap:
            width = point - last
            weighted += width * heap[0]
            covered += width
        if delta == 1:
            if not active[score]:
                heappush(heap, score)
            active[score] += 1
        else:
            active[score] -= 1
        last = point
    return weighted / covered if covered else 0.0


def _speaker_label(value):
    if not isinstance(value, str):
        return 'Chưa rõ'
    label = value.strip()
    if label.casefold() in {'', 'unknown', 'chưa rõ', 'chưa xác định',
                            'chưa rõ · chưa xác định'}:
        return 'Chưa rõ'
    return label


def clean_interval_indices(rows):
    """Indices of valid intervals with no positive overlap by another speaker.

    Two sweeps, O(n log n), independent of the number of speakers. Preserve
    input indices and treat touching boundaries as non-overlapping.
    """
    ordered = sorted((i for i, (a,b,_) in enumerate(rows) if b > a), key=lambda i: rows[i][0])
    best = []
    clean = set()
    cursor = 0
    for i in sorted(ordered, key=lambda i: rows[i][1]):
        a,b,label = rows[i]
        while cursor < len(ordered) and rows[ordered[cursor]][0] < b:
            _,end,speaker = rows[ordered[cursor]]
            previous = next((e for e,k in best if k == speaker), end)
            best = [(e,k) for e,k in best if k != speaker]
            best.append((max(previous,end),speaker))
            best.sort(key=lambda pair: pair[0], reverse=True)
            best = best[:2]
            cursor += 1
        if not any(k != label and e > a for e,k in best):
            clean.add(i)
    return clean


class SpeakerTurnIndex:
    """Task-local immutable interval index shared across cue and word checks."""
    def __init__(self, turns):
        self.ordered = tuple(sorted((t for t in turns if t.end_ms > t.start_ms), key=lambda t: t.start_ms))
        self.starts = tuple(t.start_ms for t in self.ordered)
        ends = []
        for t in self.ordered:
            ends.append(max(t.end_ms, ends[-1] if ends else t.end_ms))
        self.ends = tuple(ends)
        from .interval_index import IntervalIndex
        self._index = IntervalIndex(self.ordered, lambda t: (t.start_ms, t.end_ms))

    def intersecting(self, a, b):
        return tuple(self.ordered[i] for i in self._index.hits(a,b))


def assess_cues(cues, turns, *, ambiguity_margin=0.18, conservative=False):
    """Flag low support, near-ties and conflicting annotated speaker intervals.

    Overlap here means conflicting annotated intervals, not acoustic proof of
    simultaneous speech. Multiple overlapping turns for the same speaker are
    unioned to prevent support scores exceeding the cue duration.
    """
    if not 0 <= ambiguity_margin <= 1:
        raise ValueError('ambiguity_margin must be between 0 and 1')
    from math import isfinite
    index = turns if isinstance(turns, SpeakerTurnIndex) else SpeakerTurnIndex(turns)
    result = []
    for cue in cues:
        a, b = int(cue.start_ms), int(cue.end_ms)
        duration = b - a
        if duration <= 0:
            result.append(CueAssessment('Chưa rõ', None, True, False)); continue
        intervals = {}
        spans = []
        evidence = {}
        for turn in index.intersecting(a, b):
            start, end = max(a, int(turn.start_ms)), min(b, int(turn.end_ms))
            if end <= start: continue
            speaker = _speaker_label(turn.speaker)
            intervals.setdefault(speaker, []).append((start, end))
            spans.append((start, end, speaker))
            score = getattr(turn, 'support_score', None)
            if score is not None:
                # Malformed explicit support must not be treated as unscored.
                try:
                    strength = float(score) if not isinstance(score, (str, bytes, bool)) else 0.0
                except (TypeError, ValueError, OverflowError):
                    strength = 0.0
                if not isfinite(strength) or not 0.0 <= strength <= 1.0:
                    strength = 0.0
                evidence.setdefault(speaker, []).append((start, end, strength))
        if not intervals:
            result.append(CueAssessment('Chưa rõ', None, True, False)); continue
        support = {speaker: _union_duration(ranges) for speaker, ranges in intervals.items()}
        ranked = list(support.items()) if len(support) == 1 else sorted(support.items(), key=lambda x: (-x[1], x[0]))
        best, best_ms = ranked[0]
        next_ms = ranked[1][1] if len(ranked) > 1 else 0
        coverage = min(1.0, best_ms / duration)
        margin = (best_ms - next_ms) / max(1, best_ms + next_ms)
        # Until the first conflicting overlap, all still-active intervals
        # must have the same speaker. Their maximum end is sufficient.
        overlap = False
        latest_end, latest_speaker = a, None
        for begin, finish, speaker in (sorted(spans) if len(intervals)>1 else ()):
            if begin < latest_end and speaker != latest_speaker:
                overlap = True
                break
            if finish > latest_end:
                latest_end, latest_speaker = finish, speaker
        ambiguous = best == 'Chưa rõ' or coverage < 0.45 or (len(ranked) > 1 and margin < ambiguity_margin)
        # Cosine similarity is only a heuristic, not a calibrated probability.
        samples = evidence.get(best, [])
        strength = _scored_strength(samples)
        # A substantial second voice inside the same cue must not be hidden by a
        # dominant speaker, even when the two intervals are sequential.
        ambiguous = ambiguous or strength < .45 or (conservative and next_ms >= 180 and next_ms / duration >= .20)
        result.append(CueAssessment(best, round(coverage * margin * strength, 3), ambiguous, overlap,
                                    tuple(k for k, _ in ranked[1:])))
    return result


def combined_label(assessment, label, score):
    """Do not infer a voice group from a cue with conflicting speaker evidence."""
    if assessment.ambiguous or assessment.overlap:
        return 'Chưa rõ · Chưa xác định', 0.0
    return f'{assessment.speaker} · {label}', score


def assessment_text(assessment):
    parts = [f'Điểm hỗ trợ: {assessment.score:.3f}' if assessment.score is not None else 'Không có bằng chứng']
    if assessment.ambiguous: parts.append('Thiếu bằng chứng hoặc nhiều người nói trong câu')
    if assessment.overlap: parts.append('Khoảng người nói chồng lấn')
    if assessment.alternatives: parts.append('Vai khác: ' + ', '.join(assessment.alternatives))
    return '; '.join(parts) + ' (không phải xác suất chính xác)'


def silent_rival_clear(region, assessment, evidence, index, guard_ms=80):
    """A competing diarization turn may occupy only silent subtitle padding.

    Require complete primary-turn coverage of every VAD interval, plus a
    conservative guard around the rival. Never clear overlapping speakers.
    The result is a binary acoustic-label aid, not an identity decision.
    """
    if (evidence is None or assessment.overlap or not assessment.alternatives
            or assessment.speaker in ('', 'Chưa rõ', 'Chưa xác định')):
        return False
    spans = evidence.spans_ms
    if not spans or len(spans) != evidence.span_count:
        return False
    a,b = region
    if any(not a <= lo < hi <= b for lo,hi in spans):
        return False
    if any(left[1] > right[0] for left,right in zip(spans,spans[1:])):
        return False
    if (spans[0][0] != evidence.start_ms or spans[-1][1] != evidence.end_ms
            or abs(sum(hi-lo for lo,hi in spans)-evidence.speech_ms) > len(spans)):
        return False
    turns = index.intersecting(a,b)
    if not any(t.speaker != assessment.speaker for t in turns):
        return False
    for lo,hi in spans:
        if any(t.speaker != assessment.speaker for t in index.intersecting(lo-guard_ms, hi+guard_ms)):
            return False
        if _union_duration([(max(lo,t.start_ms), min(hi,t.end_ms))
                            for t in index.intersecting(lo,hi) if t.speaker == assessment.speaker]) != hi-lo:
            return False
    return True
