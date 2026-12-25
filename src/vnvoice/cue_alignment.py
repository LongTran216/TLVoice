"""Conservative alignment of existing original-language captions to ASR words."""
from dataclasses import dataclass
import unicodedata
from bisect import bisect_left, bisect_right

@dataclass(frozen=True)
class TimingProposal:
    row: int
    start_ms: int
    end_ms: int


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFKC', text).casefold()
                   if unicodedata.category(c)[0] in 'LNM')


class _ExactWordIndex:
    """One normalized, time-ordered index for local and global exact matches."""
    def __init__(self, words, cancel=None):
        entries = []
        for w in words:
            self.stop(cancel)
            if 0 <= w.start_ms < w.end_ms:
                token = normalized(w.text)
                if token:
                    entries.append((w, token))
        entries.sort(key=lambda entry: (entry[0].start_ms, entry[0].end_ms))
        self.words = [w for w, _ in entries]
        self.tokens = [t for _, t in entries]
        self.buckets = {}
        for j, (w, token) in enumerate(entries):
            self.stop(cancel)
            starts, indices = self.buckets.setdefault(token[0], ([], []))
            starts.append(w.start_ms)
            indices.append(j)

    @staticmethod
    def stop(cancel):
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy căn chỉnh')

    def matches(self, target, lo, hi, cancel=None, *, unique_only=False):
        self.stop(cancel)
        if not target or hi < lo:
            return set()
        starts, indices = self.buckets.get(target[0], ([], []))
        words, tokens = self.words, self.tokens
        matches = set()
        for n in range(bisect_left(starts, lo), bisect_right(starts, hi)):
            self.stop(cancel)
            j = indices[n]
            offset = 0
            for k in range(j, len(words)):
                self.stop(cancel)
                w = words[k]
                if w.end_ms > hi or (k > j and (w.start_ms-words[k-1].end_ms > 650 or w.start_ms < words[k-1].end_ms)):
                    break
                token = tokens[k]
                if not target.startswith(token, offset):
                    break
                offset += len(token)
                if offset == len(target):
                    matches.add((words[j].start_ms, w.end_ms))
                    break
            if unique_only and len(matches) > 1:
                break
        return matches


def propose(cues, words, locked=(), radius_ms=2500, cancel=None):
    """Exact full-cue match only, no crossing long gaps or ambiguous repeats."""
    return _propose_indexed(cues, _ExactWordIndex(words, cancel), locked, radius_ms, cancel)


def _propose_indexed(cues, index, locked=(), radius_ms=2500, cancel=None, targets=None):
    locked = set(locked)
    proposals = []
    for i, cue in enumerate(cues):
        index.stop(cancel)
        if i in locked or not 0 <= cue.start_ms < cue.end_ms:
            continue
        target = normalized(cue.text) if targets is None else targets[i]
        if len(target) < 2:
            continue
        lo = max(0, cue.start_ms-radius_ms, cues[i-1].end_ms if i else 0)
        hi = min(cue.end_ms+radius_ms, cues[i+1].start_ms if i+1 < len(cues) else cue.end_ms+radius_ms)
        matches = index.matches(target, lo, hi, cancel, unique_only=True)
        if len(matches) != 1: continue
        a,b = next(iter(matches))
        if abs(a-cue.start_ms)>radius_ms or abs(b-cue.end_ms)>radius_ms or b-a<80: continue
        if max(abs(a-cue.start_ms),abs(b-cue.end_ms)) < 120: continue
        proposals.append(TimingProposal(i,a,b))
    # Two individually valid proposals may expand into the same original gap.
    rejected = set()
    for a,b in zip(proposals, proposals[1:]):
        if a.row+1 == b.row and a.end_ms > b.start_ms:
            rejected.update((a.row,b.row))
    return [p for p in proposals if p.row not in rejected]


def linked_source_cues(current, translated, original):
    """Use source text only for an unchanged, one-to-one translation snapshot."""
    if len(current)!=len(translated) or len(current)!=len(original): return None
    if any((a.start_ms,a.end_ms,a.text) != (b.start_ms,b.end_ms,b.text) for a,b in zip(current,translated)): return None
    if any((a.start_ms,a.end_ms)!=(b.start_ms,b.end_ms) for a,b in zip(translated,original)): return None
    return original


def propose_small_overlap_repairs(cues, locked=(), max_overlap_ms=150, min_duration_ms=500):
    """Shorten only tiny overlaps, not start times or any locked row.

    This is a structural repair, not evidence of speech alignment.
    """
    locked=set(locked)
    if any(c.start_ms<0 or c.end_ms<=c.start_ms for c in cues): return []
    if any(b.start_ms<=a.start_ms for a,b in zip(cues,cues[1:])): return []
    result=[]
    for i,(a,b) in enumerate(zip(cues,cues[1:])):
        if i in locked or i+1 in locked: continue
        overlap=a.end_ms-b.start_ms
        if 0<overlap<=max_overlap_ms and b.start_ms-a.start_ms>=min_duration_ms:
            result.append(TimingProposal(i,a.start_ms,b.start_ms))
    return result


def make_source_link(source, current, original, source_lang='auto'):
    """Link only one-to-one, timestamp-identical subtitles to an unchanged video."""
    from pathlib import Path
    from copy import deepcopy
    from .media_integrity import source_signature
    if not 0 < len(current) <= 10000 or linked_source_cues(current,current,original) is None:
        raise ValueError('Phụ đề gốc và bản dịch phải có cùng số câu, thứ tự và timecode.')
    if any(not c.text.strip() for c in original): raise ValueError('Phụ đề gốc có câu trống.')
    return (str(Path(source).resolve()),source_signature(source),deepcopy(current),deepcopy(original),str(source_lang or 'auto'))


def valid_source_link(link, source, current):
    from pathlib import Path
    from .media_integrity import source_unchanged
    if not link or len(link)!=5 or not source: return None
    if str(Path(source).resolve())!=link[0] or not source_unchanged(source,link[1]): return None
    return linked_source_cues(current,link[2],link[3])


def update_source_link(link, source, before, after):
    from dataclasses import replace
    original=valid_source_link(link,source,before)
    if original is None or len(before)!=len(after) or any(a.text!=b.text for a,b in zip(before,after)):
        return None
    return make_source_link(source,after,[replace(a,start_ms=b.start_ms,end_ms=b.end_ms) for a,b in zip(original,after)],link[4])


def encode_source_link(link, source, current):
    original=valid_source_link(link,source,current)
    if original is None: return None
    return dict(signature=list(link[1]),source_lang=link[4],original=[dict(start_ms=c.start_ms,end_ms=c.end_ms,text=c.text) for c in original])


def decode_source_link(payload, source, current):
    from .video_tools import Cue
    from .media_integrity import source_signature
    try:
        if not isinstance(payload,dict) or not source or tuple(payload['signature'])!=source_signature(source): return None
        rows=payload['original']
        if not isinstance(rows,list) or not 0<len(rows)<=10000 or len(rows)!=len(current): return None
        if any(not isinstance(r,dict) or type(r.get('start_ms')) is not int or type(r.get('end_ms')) is not int or not isinstance(r.get('text'),str) or len(r['text'])>100000 for r in rows): return None
        return make_source_link(source,current,[Cue(r['start_ms'],r['end_ms'],r['text']) for r in rows],payload.get('source_lang','auto'))
    except (OSError,ValueError,TypeError,KeyError): return None


def validate_selection(cues, proposals, locked=(), duration_ms=0):
    """Reject new overlap, invalid intervals and edits to protected rows as a group."""
    locked = set(locked)
    changes = {}
    for p in proposals:
        if p.row in changes or p.row in locked or not 0 <= p.row < len(cues) or getattr(cues[p.row], 'karaoke', False):
            raise ValueError('Đề xuất trùng hoặc câu được bảo vệ.')
        if not 0 <= p.start_ms < p.end_ms or (duration_ms > 0 and p.end_ms > duration_ms):
            raise ValueError('Timecode vượt giới hạn video.')
        changes[p.row] = p
    for i in range(len(cues)-1):
        if i not in changes and i+1 not in changes:
            continue
        a, b = changes.get(i, cues[i]), changes.get(i+1, cues[i+1])
        if a.end_ms > b.start_ms:
            raise ValueError('Nhóm đề xuất còn chồng lấn. Chọn đủ các câu liên quan.')
    return list(changes.values())


def propose_adaptive(cues, words, locked=(), cancel=None, *, _index=None, _allow_pending=False):
    """Exact, independently unique anchors support a shared offset, never extrapolate.

    Keep the original local path when there is insufficient global evidence.
    Global candidates must have consistent start/end offsets, distinct text,
    and monotonically ordered nonoverlapping matches. No fuzzy text edits.
    """
    from statistics import median
    from collections import Counter
    locked = set(locked)
    # ASS karaoke timings cannot be changed without retiming the tags.
    protected = locked | {i for i,c in enumerate(cues) if getattr(c, 'karaoke', False) or '\\k' in c.text.lower()}
    index = _index if _index is not None else _ExactWordIndex(words, cancel)
    targets = [normalized(c.text) for c in cues]
    local = _propose_indexed(cues, index, protected, cancel=cancel, targets=targets)
    if len(cues) < 3 or any(a.end_ms > b.start_ms for a,b in zip(cues,cues[1:])):
        return local, {'mode':'local','anchors':0}
    counts = Counter(targets)
    anchors = []
    for i,c in enumerate(cues):
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy căn chỉnh')
        t=targets[i]
        if i in protected or len(t)<2 or counts[t]!=1 or not 0<=c.start_ms<c.end_ms: continue
        lo=max(0,c.start_ms-15000); hi=c.end_ms+15000
        matches = index.matches(t, lo, hi, cancel, unique_only=True)
        if len(matches)!=1: continue
        a,b=next(iter(matches)); da=a-c.start_ms; db=b-c.end_ms
        if b-a>=80 and abs(da)<=15000 and abs(db)<=15000 and abs(da-db)<=240:
            anchors.append((TimingProposal(i,a,b),(da+db)/2))
    if len(anchors)<3: return local, {'mode':'local','anchors':len(anchors)}
    shift=median(d for _,d in anchors)
    agreed=[p for p,d in anchors if abs(d-shift)<=180]
    metrics={'mode':'local','anchors':len(anchors),'consistent_anchors':len(agreed),'estimated_offset_ms':round(shift)}
    mode = 'global_offset'
    if abs(shift)<120 or len(agreed)<3 or len(agreed)/len(anchors)<0.8:
        # Bounded robust linear drift estimate, only from independent exact matches.
        # The estimate selects evidence; it never fabricates an interval.
        points = [(cues[p.row].start_ms, d, p) for p,d in anchors]
        span = points[-1][0]-points[0][0]
        if len(points)<4 or span<30000:
            return local, metrics
        step=max(1,(len(points)+63)//64)
        sample=points[::step]
        if sample[-1]!=points[-1]: sample.append(points[-1])
        slopes=[(y2-y1)/(x2-x1) for i,(x1,y1,_) in enumerate(sample)
                for x2,y2,_ in sample[i+1:] if x2-x1>=5000]
        if not slopes: return local,metrics
        slope=median(slopes)
        if not 0<abs(slope)<=0.05 or abs(slope)*span<360: return local,metrics
        origin=points[0][0]
        intercept=median(y-slope*(x-origin) for x,y,_ in points)
        inliers=[(x,p) for x,y,p in points if abs(y-intercept-slope*(x-origin))<=180]
        if len(inliers)<4 or len(inliers)/len(points)<0.8 or inliers[-1][0]-inliers[0][0]<0.8*span:
            return local,metrics
        agreed=[p for _,p in inliers]
        metrics.update(consistent_anchors=len(agreed), drift_ms_per_min=round(slope*60000), drift_origin_ms=origin, drift_intercept_ms=intercept, drift_slope=slope)
        mode='global_drift'
    if any(a.end_ms>b.start_ms for a,b in zip(agreed,agreed[1:])): return local,metrics
    # Keep only exact anchor edits. Never shift unmatched cues by estimation.
    global_edits={p.row:p for p in agreed if max(abs(p.start_ms-cues[p.row].start_ms),abs(p.end_ms-cues[p.row].end_ms))>=120}
    merged={p.row:p for p in local}; merged.update(global_edits)
    try: validate_selection(cues,list(merged.values()),protected)
    except ValueError:
        if not _allow_pending: return local,metrics
    metrics['mode']=mode
    metrics['anchor_first_row']=agreed[0].row
    metrics['anchor_last_row']=agreed[-1].row
    return sorted(merged.values(),key=lambda p:p.row),metrics


def propose_speech_alignment(cues, words, locked=(), cancel=None, duration_ms=0, *, speech_spans=()):
    """Bounded text alignment with atomic neighbor validation; never invent timings.

    Exact matches may cross old *unprotected* cue boundaries. Near matches need
    unique, anchored word spans and are always presented for manual review.
    The legacy API remains available for callers requiring exact-only behavior.
    """
    from difflib import SequenceMatcher
    words = list(words)
    index = _ExactWordIndex(words, cancel)
    protected = set(locked) | {i for i,c in enumerate(cues)
                                if getattr(c,'karaoke',False) or '\\k' in c.text.lower()}
    legacy, old_metrics = propose_adaptive(cues, words, protected, cancel, _index=index, _allow_pending=True)
    candidates = {p.row:p for p in legacy}
    kinds = {p.row:'exact' for p in legacy}
    starts = [w.start_ms for w in index.words]
    counts = {'protected':0, 'unchanged':0, 'ambiguous':0, 'no_evidence':0, 'conflict':0}
    guided_rows = []
    for i,c in enumerate(cues):
        index.stop(cancel)
        if i in protected:
            counts['protected'] += 1; continue
        if not 0 <= c.start_ms < c.end_ms:
            counts['no_evidence'] += 1; continue
        if i in candidates: continue
        target = normalized(c.text)
        if len(target)<2:
            counts['no_evidence'] += 1; continue
        # Only interpolate inside independently established exact anchors. Do
        # not extrapolate or manufacture timings from an offset estimate.
        shift = 0
        guided = (old_metrics.get('mode') in ('global_offset', 'global_drift')
                  and old_metrics.get('anchor_first_row', i) < i < old_metrics.get('anchor_last_row', i))
        if guided:
            if old_metrics['mode'] == 'global_drift':
                shift = round(old_metrics['drift_intercept_ms'] + old_metrics['drift_slope'] * (c.start_ms-old_metrics['drift_origin_ms']))
            else:
                shift = old_metrics['estimated_offset_ms']
            if abs(shift)>15000: shift=0
        expected_start, expected_end = c.start_ms+shift, c.end_ms+shift
        lo=max(0,expected_start-2500); hi=expected_end+2500
        if duration_ms>0: hi=min(hi,duration_ms)
        exact=index.matches(target,lo,hi,cancel,unique_only=True)
        kind='exact'
        if len(exact)>1:
            counts['ambiguous']+=1; continue
        if exact:
            a,b=next(iter(exact))
        elif len(target)>=8 and len(target)<=180 and c.end_ms-c.start_ms<=15000:
            # Do not guess short utterances or use arbitrary partial word boundaries.
            # Require matching edges and near-identical full spans. Cap search work.
            scored={}
            for j in range(bisect_left(starts,lo),bisect_right(starts,hi)):
                index.stop(cancel)
                if not index.tokens[j].startswith(target[:2]) and not target.startswith(index.tokens[j]): continue
                text=''
                for k in range(j,min(j+64,len(starts))):
                    w=index.words[k]
                    if w.end_ms>hi or (k>j and (w.start_ms-index.words[k-1].end_ms>1200 or w.start_ms<index.words[k-1].end_ms)): break
                    text+=index.tokens[k]
                    if len(text)>len(target)+2: break
                    if abs(len(text)-len(target))>2 or not text.startswith(target[:2]) or not text.endswith(target[-2:]): continue
                    if abs(starts[j]-expected_start)>2500 or abs(w.end_ms-expected_end)>2500: continue
                    score=SequenceMatcher(None,target,text,autojunk=False).ratio()
                    if score>=0.88:
                        scored[(starts[j],w.end_ms)]=score
            ranked=sorted(scored.items(),key=lambda x:-x[1])
            if not ranked:
                counts['no_evidence']+=1; continue
            if len(ranked)>1 and ranked[0][1]-ranked[1][1]<0.08:
                counts['ambiguous']+=1; continue
            (a,b),_=ranked[0]; kind='near'
        else:
            counts['no_evidence']+=1; continue
        if (b-a<80 or abs(a-expected_start)>2500 or abs(b-expected_end)>2500
                or max(abs(a-c.start_ms),abs(b-c.end_ms))>15000):
            counts['no_evidence']+=1; continue
        if max(abs(a-c.start_ms),abs(b-c.end_ms))<120:
            counts['unchanged']+=1; continue
        # Guided edits outside the original search window require review even
        # if text matches exactly. Existing exact anchor edits are unchanged.
        if shift and max(abs(a-c.start_ms),abs(b-c.end_ms))>2500:
            guided_rows.append(i)
            kind='near'
        candidates[i]=TimingProposal(i,a,b); kinds[i]=kind
    # Remove incompatible edits until all retained changes are safe together.
    # Queue only adjacent edges affected by a removal (linear work).
    from collections import deque
    edges=deque(range(max(0,len(cues)-1)))
    def remove(i):
        if i in candidates:
            del candidates[i]; kinds.pop(i,None); counts['conflict']+=1
            if i>0: edges.append(i-1)
            if i+1<len(cues): edges.append(i)
    for i,p in list(candidates.items()):
        if duration_ms>0 and p.end_ms>duration_ms: remove(i)
    while edges:
        index.stop(cancel)
        i=edges.popleft()
        if i not in candidates and i+1 not in candidates: continue
        a,b=candidates.get(i,cues[i]),candidates.get(i+1,cues[i+1])
        if a.end_ms>b.start_ms:
            # Never prefer one ambiguous span over another using timing alone.
            remove(i); remove(i+1)
    # VAD is not a transcript: only extend an already identified word span,
    # never snap to a remote speech region or shorten recognized speech.
    boundary_rows = []
    if speech_spans and candidates:
        spans = tuple(speech_spans)
        if all(0 <= a < b and (j == 0 or spans[j-1][1] <= a)
               for j,(a,b) in enumerate(spans)):
            vad_starts = [a for a,b in spans]
            word_ends = []
            for w in index.words:
                word_ends.append(max(w.end_ms, word_ends[-1] if word_ends else 0))
            for i in sorted(candidates):
                index.stop(cancel)
                p = candidates[i]
                j = bisect_right(vad_starts,p.start_ms)-1
                if j < 0: continue
                a,b = spans[j]
                if not (a <= p.start_ms < p.end_ms <= b): continue
                left,right = p.start_ms-a,b-p.end_ms
                # Both edges must be local; a long continuous speech island
                # may contain several utterances and is not a cue boundary.
                if max(left,right)>250: continue
                x = a if left>=60 else p.start_ms
                y = b if right>=60 else p.end_ms
                if (x,y)==(p.start_ms,p.end_ms): continue
                # No other timestamp may occupy either added wing.
                def occupied(lo,hi):
                    k=bisect_left(starts,hi)-1
                    return hi>lo and k>=0 and word_ends[k]>lo
                if occupied(x,p.start_ms) or occupied(p.end_ms,y): continue
                if (i and candidates.get(i-1,cues[i-1]).end_ms>x
                    or i+1<len(cues) and candidates.get(i+1,cues[i+1]).start_ms<y
                    or duration_ms>0 and y>duration_ms): continue
                if max(abs(x-cues[i].start_ms),abs(y-cues[i].end_ms))>15000: continue
                candidates[i]=TimingProposal(i,x,y)
                kinds[i]='near'  # VAD cannot prove which words occupy the wings.
                boundary_rows.append(i)
    result=sorted(candidates.values(),key=lambda p:p.row)
    validate_selection(cues,result,protected,duration_ms)
    return result, {**old_metrics,'algorithm':'bounded_near_group', 'boundary_rows':boundary_rows, 'guided_rows':[i for i in guided_rows if i in candidates],'exact':sum(v=='exact' for v in kinds.values()),
                    'near':sum(v=='near' for v in kinds.values()),'near_rows':sorted(i for i,v in kinds.items() if v=='near'),
                    **counts}
