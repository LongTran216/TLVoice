"""Persist snapshot-bound proposals with atomic bounded storage; never apply on load."""
from dataclasses import asdict
from .completion_checkpoint import _read, _write, _path
from .subtitle_evidence_store import digest, cache_path
from .mixed_review import MixedReview
from .review_workspace import ReviewRow
from .video_tools import Cue
from .cue_alignment import TimingProposal

KINDS = ('addition', 'content', 'timing')


def storage_key(root, key):
    try:
        if cache_path(root, key[3][0]) is None:
            return None
        return digest(['rc668-mixed-v1', key])
    except (ValueError, TypeError, IndexError, KeyError, OSError):
        return None


def save_mixed(root, review):
    key = storage_key(root, review.key)
    groups = []
    for kind, entries in review.groups.items():
        groups.append([kind, [[list(p.value) if kind == 'content' else asdict(p.value), asdict(p.view)] for p in entries]])
    return _write(root, 'mixed_review', key, {'groups': groups, 'recovery_schedule_report': getattr(review,'recovery_schedule_report',''), 'recovery_batches': review.recovery_batches, 'recovery_cursor': review.recovery_cursor, 'recovery_partial': review.recovery_partial, 'recovery_outcomes': review.recovery_outcomes, 'recovery_retry_start': review.recovery_retry_start, 'recovery_basis': review.recovery_basis, 'recovery_map_key': review.recovery_map_key, 'recovery_completed': review.recovery_completed, 'recovery_attempt_windows': review.recovery_attempt_windows})


def restore_mixed(root, key, cues, duration):
    payload = _read(root, 'mixed_review', storage_key(root, key))
    if payload is None:
        return None
    try:
        review = MixedReview(key)
        groups = payload['groups']
        report = payload.get('recovery_schedule_report','')
        if not isinstance(report,str) or len(report)>2048:
            return None
        review.recovery_schedule_report = report
        if not isinstance(groups, list) or len(groups) > 3:
            return None
        for kind, entries in groups:
            if kind not in KINDS or kind in review.groups or not isinstance(entries, list) or len(entries) > 10000:
                return None
            values, views = [], []
            for value, view in entries:
                row = ReviewRow(**view)
                if (type(row.start_ms) is not int or type(row.end_ms) is not int or not 0 <= row.start_ms < row.end_ms <= duration
                    or any(not isinstance(t,str) for t in (row.before,row.after,row.warning,row.kind,row.alternative)) or row.kind != kind):
                    return None
                if row.alternative and (kind != 'addition' or not row.alternative.strip() or len(row.alternative)>10000):
                    return None
                if kind == 'addition':
                    value = Cue(**value)
                    if (type(value.start_ms) is not int or type(value.end_ms) is not int or not 0 <= value.start_ms < value.end_ms <= duration
                        or not isinstance(value.text,str) or not value.text.strip() or type(value.x) is not int or type(value.y) is not int
                        or type(value.karaoke) is not bool or not isinstance(value.speaker,str)
                        or (row.start_ms,row.end_ms,row.after)!=(value.start_ms,value.end_ms,value.text)):
                        return None
                elif kind == 'content':
                    i,text = value
                    if (type(i) is not int or not 0<=i<len(cues) or not isinstance(text,str) or not text.strip()
                        or (row.start_ms,row.end_ms,row.before,row.after)!=(cues[i].start_ms,cues[i].end_ms,cues[i].text,text)):
                        return None
                    value = (i,text)
                else:
                    value = TimingProposal(**value)
                    if (type(value.row) is not int or not 0<=value.row<len(cues) or type(value.start_ms) is not int or type(value.end_ms) is not int
                        or not 0<=value.start_ms<value.end_ms<=duration):
                        return None
                    from .mixed_review import timing_views
                    from dataclasses import replace
                    if row != replace(timing_views(cues,[value])[0],kind=kind):
                        return None
                values.append(value); views.append(row)
            review.stage(key,kind,values,views)
        batches=payload.get('recovery_batches',[])
        cursor=payload.get('recovery_cursor',0)
        partial=payload.get('recovery_partial',0)
        if not isinstance(batches,list) or len(batches)>10000 or type(cursor) is not int or not 0<=cursor<=len(batches) or type(partial) is not int or not 0<=partial<=cursor:
            return None
        for batch in batches:
            if not isinstance(batch,list) or not 1<=len(batch)<=12:
                return None
            for a,b,kind in batch:
                if type(a) is not int or type(b) is not int or not 0<=a<b<=duration or b-a<100 or kind not in ('edge','isolated','audio_only'):
                    return None
            if sum(b-a for a,b,_ in batch)>45000:
                return None
        if cursor and 'addition' not in review.groups:
            return None
        review.prepare_recovery(batches)
        retry_start=payload.get('recovery_retry_start')
        if retry_start is not None and (type(retry_start) is not int or not 1<=retry_start<=cursor):
            return None
        review.recovery_retry_start=retry_start
        review.recovery_cursor=cursor
        review.recovery_partial=partial
        outcomes=payload.get('recovery_outcomes',[None]*cursor)
        if (not isinstance(outcomes,list) or len(outcomes)!=cursor
            or any(x is not None and type(x) is not bool for x in outcomes)
            or not sum(x is True for x in outcomes)<=partial<=sum(x is not False for x in outcomes)):
            return None
        review.recovery_outcomes=outcomes
        completed=payload.get('recovery_completed',[False]*cursor)
        if (not isinstance(completed,list) or len(completed)!=cursor
            or any(type(x) is not bool for x in completed)
            or (retry_start is not None and any(completed[retry_start:]))):
            return None
        review.recovery_completed=completed
        from .recovery_attempt_evidence import windows
        attempted=payload.get('recovery_attempt_windows',[[] for _ in range(cursor)])
        if not isinstance(attempted,list) or len(attempted)!=cursor:return None
        for i,items in enumerate(attempted):
            proof=windows(items)
            allowed={(a,b) for a,b,_ in batches[i]}
            if (proof is None or len(proof)!=len(set(proof)) or not set(proof)<=allowed
                or (proof and (completed[i] or (retry_start is not None and i>=retry_start)))):return None
            review.recovery_attempt_windows.append(tuple(proof))
        basis=payload.get('recovery_basis')
        map_key=payload.get('recovery_map_key')
        if basis is not None:
            from .auto_recovery_ledger import _valid
            from .speech_first import union
            if (not _valid(basis,duration) or not isinstance(map_key,str) or len(map_key)!=64
                or any(ch not in '0123456789abcdef' for ch in map_key)
                or [list(p) for p in union(basis)]!=basis):
                return None
            review.recovery_basis=tuple(tuple(p) for p in basis)
            review.recovery_map_key=map_key
        elif map_key is not None:
            return None
        return review
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
        return None


def discard_mixed(root, review):
    path = _path(root, 'mixed_review', storage_key(root, review.key))
    if path is None:
        return True
    try:
        path.unlink(missing_ok=True)
        return True
    except OSError:
        return False
