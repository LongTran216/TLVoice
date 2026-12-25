"""Bounded second pass over OCR transitions; no speech timing mutation."""
import math


def refine_rows(rows, duration, coarse_fps, read_window, *, cancel=None, progress=None, rate=24, native_pts=False, checkpoint=None, force_rescan=False, selected_boundaries=None):
    """Refine only corroborated transitions on a local sampling grid or source PTS.

    read_window(start_seconds, length_seconds, rate) yields (index, text, confidence),
    or absolute media-relative milliseconds when native_pts is enabled.
    A clean sequence of the expected left/right states is required; otherwise retain
    the original boundary. No new cue is invented and no existing cue is removed.
    """
    from .video_ocr import normal, check_cancel, atomic_json
    import hashlib, json
    from functools import lru_cache
    normalize = lru_cache(maxsize=4096)(normal)
    from pathlib import Path
    out = [dict(row) for row in rows]
    for row in out:
        if 'timing_refined' in row:
            row['timing_refined'] = list(row['timing_refined'])
    limit = round(duration * 1000)
    # A dense coarse grid still needs at least two native observations on
    # each side of a transition. Keep a bounded minimum window for PTS.
    step = max(125., 1000 / coarse_fps) if native_pts else 1000 / coarse_fps
    boundaries = {}
    for i, row in enumerate(rows):
        for field in ('start_ms', 'end_ms'):
            t = row[field]
            if 0 < t < limit:
                boundaries.setdefault(t, []).append((i, field))
    all_count = len(boundaries)
    if selected_boundaries is not None:
        selected = set(selected_boundaries)
        boundaries = {t: entries for t, entries in boundaries.items() if t in selected}
    check_cancel(cancel)
    identity = (hashlib.sha256(json.dumps([rows,duration,coarse_fps,rate,native_pts,sorted(boundaries),'refinement-v5'],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                if checkpoint else None)
    decisions = {}
    if checkpoint and force_rescan:
        atomic_json(checkpoint,dict(identity=identity,decisions={}))
    if checkpoint and not force_rescan:
        try:
            saved=json.loads(Path(checkpoint).read_text(encoding='utf-8'))
            if saved.get('identity')==identity and isinstance(saved.get('decisions'),dict):
                decisions=saved['decisions']
        except (OSError,ValueError,TypeError,AttributeError,RecursionError):
            pass
    stats = dict(resumed=0, timebase='source_pts' if native_pts else 'sampling_grid', boundaries=len(boundaries), deferred=all_count-len(boundaries), refined=0, unresolved=0, calls=0, rate=None if native_pts else rate)
    for n, (t, entries) in enumerate(sorted(boundaries.items())):
        check_cancel(cancel)
        left = next((normalize(rows[i]['text']) for i, f in entries if f == 'end_ms'), '')
        right = next((normalize(rows[i]['text']) for i, f in entries if f == 'start_ms'), '')
        start = max(0., (t-step)/1000)
        end = min(duration, (t+step/2)/1000)
        saved=decisions.get(str(t), 'missing')
        valid_saved=saved is None or (type(saved) is int and round(start*1000)<=saved<=round(end*1000))
        if valid_saved:
            candidate=saved
            stats['resumed']+=1
        else:
            observations = []
            if left != right:
                for index, text, score in read_window(start, end-start, rate):
                    check_cancel(cancel)
                    stats['calls'] += 1
                    value = normalize(text)
                    if value and (not math.isfinite(score) or score < .80):
                        value = None
                    observations.append(((int(index) if native_pts else round((start+index/rate)*1000)), value))
            values = [v for _, v in observations]
            candidate = None
            ordered = all(a[0] < b[0] for a,b in zip(observations, observations[1:])) and all(round(start*1000) <= obs[0] <= round(end*1000) for obs in observations)
            if ordered and values and values[0] == left and values[-1] == right and left != right:
                j = values.index(right)
                if j > 0 and len(values)-j >= 2 and j >= 2 and all(v == left for v in values[:j]) and all(v == right for v in values[j:]):
                    candidate = observations[j][0]
            check_cancel(cancel)
            if checkpoint:
                decisions[str(t)]=candidate
                atomic_json(checkpoint,dict(identity=identity,decisions=decisions))
        if candidate is not None:
            # Respect other boundaries, including already refined neighbours.
            entry_set = set(entries)
            for i, field in entries:
                lo = out[i-1]['end_ms'] if i else 0
                hi = out[i+1]['start_ms'] if i+1 < len(out) else limit
                if field == 'start_ms':
                    if (i-1, 'end_ms') in entry_set: lo = 0
                    if not lo <= candidate < out[i]['end_ms']: candidate = None; break
                else:
                    if (i+1, 'start_ms') in entry_set: hi = limit
                    if not out[i]['start_ms'] < candidate <= hi: candidate = None; break
        if candidate is None:
            stats['unresolved'] += 1
        else:
            for i, field in entries:
                out[i][field] = candidate
                out[i].setdefault('timing_refined', []).append(field)
            stats['refined'] += 1
        if progress: progress(n+1, max(1,len(boundaries)), 'Tinh chỉnh timecode OCR')
    return out, stats
