"""Validated independent Speech-First evidence for the video workspace.

Speech modes accept actual VAD/Sherpa evidence. Music mode accepts nonzero
PCM candidates, not proven vocal regions. A stat signature ties data to the source.
"""
import math
from .media_integrity import source_unchanged
from .speech_first import RATE, union

MAX_REGIONS = 200_000


def build_speech_map(coverage, source, signature):
    if not signature or not source_unchanged(source, signature) or not isinstance(coverage, dict):
        return None
    if type(coverage.get('schema')) is not int or coverage['schema'] != 1 or type(coverage.get('sample_rate')) is not int or coverage['sample_rate'] != RATE or coverage.get('recovered_audio'):
        return None
    mode=coverage.get('mode')
    if mode not in ('speech_first', 'speech_first_speaker', 'gap_scan', 'music_gap_scan', 'adaptive', 'batch', 'balanced', 'precise'):
        if mode!='manual' or not isinstance(coverage.get('director'),dict) or not coverage['director'].get('speech_first'): return None
    duration = coverage.get('duration_seconds')
    if type(duration) not in (int,float) or not 0<duration<=2**53/RATE or not math.isfinite(duration):
        return None
    spans = coverage.get('speech_spans')
    if not isinstance(spans, (list, tuple)) or len(spans) > MAX_REGIONS:
        return None
    total = round(duration * RATE)
    result = []
    for pair in spans:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            return None
        a, b = pair
        if type(a) is not int or type(b) is not int or not 0 <= a < b <= total:
            return None
        result.append((a * 1000 // RATE, (b * 1000 + RATE - 1) // RATE))
    return {'schema': 1, 'signature': list(signature), 'mode': 'speech_first' if mode=='manual' else mode,
            'duration_ms': math.ceil(duration * 1000), 'spans_ms': union(result),
            'evidence_scope':'partial' if mode in ('gap_scan','music_gap_scan') else 'full'}


def speech_map_scope(stamp):
    """Gap-only scan is not a valid negative audit of existing subtitle cues."""
    if not isinstance(stamp,dict):return 'unknown'
    mode=stamp.get('mode')
    if 'evidence_scope' in stamp and stamp['evidence_scope'] not in ('full','partial'):return 'unknown'
    if mode=='music_gap_scan':return 'partial'
    if mode=='gap_scan':return 'full' if stamp.get('evidence_scope')=='full' else 'partial'
    if mode in ('speech_first','speech_first_speaker','adaptive','batch','balanced','precise'):
        return 'partial' if stamp.get('evidence_scope')=='partial' else 'full'
    return 'unknown'


def full_scan_scope(coverage):
    """Full scan requested with no cue exclusions or known prior spans."""
    d=coverage.get('duration_seconds')
    if type(d) not in (int,float) or not 0<d<=2**53/RATE or not math.isfinite(d):return 'partial'
    gap,scanned,avoided,deferred=(coverage.get(k) for k in ('gap_samples','scanned_samples','avoided_pcm_samples','local_quiet_deferred'))
    if any(type(x) is not int or x<0 for x in (gap,scanned,avoided,deferred)):return 'partial'
    total=(round(d*RATE)//16)*16
    return 'full' if coverage.get('mode')=='gap_scan' and total>=1600 and gap==total and scanned+avoided>=gap and deferred==0 and coverage.get('reused_evidence_samples',0)==0 else 'partial'


def validated_speech_spans(stamp, source, duration_ms=0):
    """Return None for invalid evidence and a tuple (possibly empty) for valid evidence."""
    if not isinstance(stamp, dict) or stamp.get('schema') != 1 or not source:
        return None
    signature = stamp.get('signature')
    if not isinstance(signature, (tuple, list)) or len(signature) != 5 or not source_unchanged(source, tuple(signature)):
        return None
    duration = stamp.get('duration_ms')
    spans = stamp.get('spans_ms')
    if (type(duration) is not int or duration <= 0 or not isinstance(spans, (list, tuple))
            or len(spans) > MAX_REGIONS or stamp.get('mode') not in ('speech_first','speech_first_speaker','gap_scan','music_gap_scan','adaptive','batch','balanced','precise')):
        return None
    # The map is relative to decoded audio; a material mismatch needs review.
    if duration_ms > 0 and abs(duration_ms-duration) > 1000:
        return None
    result = []
    previous = 0
    for pair in spans:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            return None
        a, b = pair
        if type(a) is not int or type(b) is not int or not previous <= a < b <= duration:
            return None
        previous = b
        if duration_ms > 0:
            b = min(b, duration_ms)
        if b > a:
            result.append((a,b))
    return tuple(result)


def validated_timing_spans(stamp, source, duration_ms=0):
    return validated_speech_spans(stamp,source,duration_ms) if speech_map_scope(stamp)=='full' else None


def validated_spans(stamp, source, duration_ms=0):
    return validated_speech_spans(stamp, source, duration_ms) or ()


def coverage_rows(cues):
    """Canonical cue projection for coverage; preserve speaker and karaoke."""
    return [(i,c.start_ms,c.end_ms,c.text,getattr(c,'speaker',''),getattr(c,'karaoke',False))
            for i,c in enumerate(cues)]


def coverage_snapshot(spans, cue_rows, minimum=100):
    """One normalized sweep. Sub-threshold gaps remain explicit evidence."""
    from .interval_geometry import residual_groups
    normalized = union(spans)
    covered = union((a,b) for _,a,b,text,*metadata in cue_rows if 0 <= a < b and text.strip() and (text.strip() != 'Phụ đề mới' or any(metadata)))
    gaps=[]; short=[]; short_ms=0; missing=0
    for _, residual in residual_groups(normalized, covered, 1):
        for a,b in residual:
            if b-a >= minimum:
                gaps.append((a,b)); missing+=b-a
            else: short.append((a,b)); short_ms+=b-a
    return dict(gaps=tuple(gaps), total_ms=sum(b-a for a,b in normalized),
                missing_ms=missing, short_missing_ms=short_ms, short_gaps=tuple(short),
                raw_missing_ms=missing+short_ms)


def uncovered_ms(spans, cue_rows, minimum=200):
    return coverage_snapshot(spans,cue_rows,minimum)['gaps']



class SpeechIntervalIndex:
    """Index normalized, disjoint speech intervals for viewport and click queries."""
    def __init__(self, spans=()):
        self.spans = tuple(union(spans))
        self.starts = tuple(a for a, _ in self.spans)
        self.ends = tuple(b for _, b in self.spans)
        # Viewport-only indexes need no prefix allocation. Build on the first
        # coverage query; repeated cue queries then cost two bisections.
        self._cumulative = None

    def covered_ms(self, left, right):
        """Exact union overlap with [left, right), without materializing spans."""
        from bisect import bisect_right
        if right <= left or not self.spans:
            return 0
        if self._cumulative is None:
            cumulative = [0]
            for a, b in self.spans:
                cumulative.append(cumulative[-1] + b - a)
            self._cumulative = tuple(cumulative)
        prefix = self._cumulative
        def integral(t):
            i = bisect_right(self.ends, t)
            return prefix[i] + (max(0, t-self.starts[i]) if i < len(self.starts) else 0)
        return integral(right) - integral(left)

    def visible(self, left, right):
        from bisect import bisect_right, bisect_left
        if right <= left:
            return ()
        return self.spans[bisect_right(self.ends, left):bisect_left(self.starts, right)]

    def at(self, point):
        from bisect import bisect_right
        i = bisect_right(self.starts, point) - 1
        return self.spans[i] if i >= 0 and point < self.ends[i] else None


def speech_summary(spans, gaps):
    """Duration of evidence, not accuracy or speech recall."""
    total = sum(b-a for a,b in union(spans))
    missing = sum(b-a for a,b in union(gaps))
    return total, missing


def navigate_gap(spans, point, direction, selected=None):
    """Choose next/previous gap, wrapping at ends. A selected gap is skipped."""
    from bisect import bisect_left, bisect_right
    index = SpeechIntervalIndex(spans)
    if not index.spans:
        return None
    if direction not in (-1, 1):
        raise ValueError('direction must be -1 or 1')
    if selected in index.spans:
        point = selected[0]
        i = bisect_right(index.starts, point) if direction == 1 else bisect_left(index.starts, point)-1
    else:
        current = index.at(point)
        if current is not None:
            return current
        i = bisect_left(index.starts, point) if direction == 1 else bisect_left(index.starts, point)-1
    return index.spans[i % len(index.spans)]


def evidence_coverage(spans, gaps):
    """Coverage of detected speech only, not recognition accuracy."""
    total, missing = speech_summary(spans, gaps)
    return None if not total else max(0, min(100, 100*(total-missing)/total))


def inspector_summary(spans, gaps, selected=None):
    """Presentation snapshot; compute duration union only once per refresh."""
    total, missing = speech_summary(spans, gaps)
    coverage = None if not total else max(0, min(100, 100*(total-missing)/total))
    gap_index = gaps.index(selected) + 1 if selected is not None and selected in gaps else None
    return {'speech_count': len(spans), 'gap_count': len(gaps),
            'speech_ms': total, 'missing_ms': missing, 'coverage': coverage,
            'gap_index': gap_index, 'selected': selected}
