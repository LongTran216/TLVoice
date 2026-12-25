"""RC144: bounded visual refinement and auditable multimodal evidence.

No visual timestamp is interpreted as speech timing; no text is synthesized.
"""
from collections import Counter, defaultdict
import re
import unicodedata


def boundary_plan(rows, duration, per_minute=12):
    """Select unique boundaries per minute, prioritizing uncertain and short cues.

    This is a refinement budget, not a claim to discover unsampled subtitles.
    """
    scores = {}
    for row in rows:
        start, end = row['start_ms'], row['end_ms']
        priority = (3 * bool(row.get('review', True)) +
                    2 * (end-start <= 750) +
                    int(row.get('confidence', 0) < .9))
        for t in (start, end):
            if 0 < t < round(duration*1000):
                scores[t] = max(scores.get(t, 0), priority)
    buckets = defaultdict(list)
    for t, score in scores.items():
        buckets[t//60000].append((t, score))
    selected = []
    for bucket in sorted(buckets):
        items = sorted(buckets[bucket], key=lambda x: (-x[1], x[0]))
        selected.extend(t for t, _ in items[:max(0, int(per_minute))])
    return sorted(selected)


def hybrid_evidence(report):
    """Classify evidence without changing cues; disagreement is not an error."""
    from .subtitle_reconstruction import visual_is_strong
    rows = report['visual_original']
    comparisons = report['comparisons']
    uses = Counter(i for c in comparisons for i in c['speech_indices'])
    regions = []
    for c in comparisons:
        r = rows[c['visual_index']]
        indices = c['speech_indices']
        weak = not visual_is_strong(r)
        numeric = bool(indices) and re.findall(r'\d+', unicodedata.normalize('NFKC', c['visual_text'])) != re.findall(r'\d+', unicodedata.normalize('NFKC', c['speech_text']))
        if not indices:
            status = 'visual_only'
        elif any(uses[i] > 1 for i in indices):
            status = 'ambiguous'
        elif numeric:
            status = 'numeric_conflict'
        elif weak:
            status = 'weak_visual'
        elif c['exact']:
            status = 'agreement'
        else:
            status = 'text_conflict'
        regions.append(dict(visual_index=c['visual_index'], speech_indices=indices,
                            start_ms=c['visual_start_ms'], end_ms=c['visual_end_ms'],
                            status=status, numeric_conflict=numeric,
                            visual_weak=weak, needs_review=status != 'agreement'))
    for i in report.get('unmatched_speech', []):
        cue = report['speech_original'][i]
        regions.append(dict(visual_index=None, speech_indices=[i], start_ms=cue['start_ms'],
                            end_ms=cue['end_ms'], status='speech_only', needs_review=True))
    regions.sort(key=lambda r: (r['start_ms'], r['end_ms']))
    return dict(regions=regions, counts=dict(Counter(r['status'] for r in regions)),
                scope='Evidence only; speech-only may be valid speech; visual-only may be non-speech text. No automatic correction.')
