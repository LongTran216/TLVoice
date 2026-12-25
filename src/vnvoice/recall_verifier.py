"""Sequential independent confirmation of unresolved recall candidates."""
from .asr_recovery import _norm
from .recognition_agreement import row_text_agrees
import wave
import math
from time import perf_counter

class SubtitleOverlapIndex:
    """Exact overlap queries for a fixed snapshot of existing subtitle rows.

    Prefix maximum end times handle nested and overlapping rows as well as
    unsorted input. Nonfinite existing boundaries use the original predicate.
    """
    def __init__(self, rows):
        self.rows = list(rows)
        self.pending = []
        self._build()

    def _build(self):
        self.starts = []
        self.max_ends = []
        self.fallback = not all(math.isfinite(t.start) and math.isfinite(t.end) for t in self.rows)
        if not self.fallback:
            maximum = -math.inf
            for t in sorted(self.rows, key=lambda t: t.start):
                self.starts.append(t.start)
                maximum = max(maximum, t.end)
                self.max_ends.append(maximum)

    def extend(self, rows):
        self.pending.extend(rows)
        # Batch rebuilding rather than sorting the full subtitle list after
        # each accepted cue. Keep newly accepted rows visible immediately.
        if len(self.pending) >= max(32, math.isqrt(len(self.rows))):
            self.rows.extend(self.pending)
            self.pending.clear()
            self._build()

    def overlaps(self, start, end):
        if any(start < t.end and t.start < end for t in self.pending):
            return True
        if self.fallback or not (math.isfinite(start) and math.isfinite(end)):
            return any(start < t.end and t.start < end for t in self.rows)
        from bisect import bisect_left
        i = bisect_left(self.starts, end)
        return i > 0 and self.max_ends[i-1] > start


def viable_views(lo, hi, views, rows):
    """Only candidates that could legally be inserted after text confirmation."""
    index = rows if isinstance(rows, SubtitleOverlapIndex) else SubtitleOverlapIndex(rows)
    return [v for v in views if v and all(
        lo <= s.start < s.end <= hi and not index.overlaps(s.start,s.end)
        for s in v) and all(a.end <= b.start for a,b in zip(v,v[1:]))
        and ''.join(_norm(s.text) for s in v)]


def _speech_priority(spans, check):
    """Index existing speech evidence; no PCM read or extra model call.

    Use union coverage, not VAD confidence or transcript correctness.
    Unknown windows keep source order and are never excluded.
    """
    from bisect import bisect_right
    from numbers import Integral
    from .speech_first import union, RATE
    clean = []
    for a, b in spans or ():
        check()
        if (isinstance(a, Integral) and isinstance(b, Integral)
                and not isinstance(a, bool) and not isinstance(b, bool) and 0 <= a < b):
            clean.append((int(a), int(b)))
    merged = union(clean)
    ends = [b for _, b in merged]
    starts = [a for a, _ in merged]
    prefix = [0]
    for a, b in merged:
        prefix.append(prefix[-1] + b - a)

    def covered_at(x):
        i = bisect_right(ends, x)
        return prefix[i] + (max(0, x - starts[i]) if i < len(starts) else 0)

    def rank(p):
        check()
        lo, hi, _ = p
        if not (math.isfinite(lo) and math.isfinite(hi) and 0 <= lo < hi):
            return (0, 0, 0)
        a, b = round(lo * RATE), round(hi * RATE)
        covered = covered_at(b) - covered_at(a)
        if covered <= 0 or b <= a:
            return (0, 0, 0)
        # Prefer dense speech evidence; among equally dense windows prefer
        # lower estimated audio cost. A 300ms denominator floor limits tiny
        # fragments dominating solely because their coverage is complete.
        return (1, covered / max(b - a, RATE * .3), -(b - a))
    return rank


def select_pending(pending, rows, verification, report, *, speech_spans=None):
    """Balance actionable Whisper confirmation and independent discovery.

    Empty Whisper windows remain eligible for independent discovery and CTC.
    Nonempty but impossible views cannot be inserted by this stage.
    """
    eligible=[]
    index = SubtitleOverlapIndex(rows)
    skipped=0
    convergence=isinstance(report.get('acoustic_view_routing'),dict)
    if convergence:
        from .recovery_convergence import merge_pending,covered_window,intervals,sample_bounds
        from .interval_geometry import OccupiedIndex
        groups,duplicates=merge_pending(pending,verification.check)
        report['independent_duplicate_windows']=duplicates
        occupied=OccupiedIndex(intervals(rows))
    else:
        groups=[(lo,hi,views,not views) for lo,hi,views in pending]
    for lo,hi,views,discovery in groups:
        verification.check()
        if views:
            candidates=viable_views(lo,hi,views,index)
            if not candidates:
                if convergence and sample_bounds(lo,hi):
                    report.setdefault('independent_review_windows',[]).append(dict(start=lo,end=hi,confirmation=True))
                if not (convergence and discovery):
                    skipped+=1
                    continue
            views=candidates
        if convergence and not views and covered_window(occupied,lo,hi):
            skipped+=1
            report['independent_covered_windows']=report.get('independent_covered_windows',0)+1
            continue
        eligible.append((lo,hi,views))
    report['independent_ineligible']=skipped
    source_order=eligible.copy()
    # Interleave one discovery opportunity after two confirmations. Keep the
    # first slot for actionable evidence (important for a one-call budget).
    # The director remains the sole owner of region/seconds reservations.
    if verification.selective:
        from collections import deque
        ready=deque(p for p in eligible if p[2])
        discovery = [p for p in eligible if not p[2]]
        if speech_spans is not None:
            rank = _speech_priority(speech_spans, verification.check)
            ranked = [(rank(p), p) for p in discovery]
            report['independent_discovery_with_speech_evidence'] = sum(bool(score[0]) for score, _ in ranked)
            discovery = [p for _, p in sorted(ranked, key=lambda item: item[0], reverse=True)]
        empty=deque(discovery)
        ordered=[]
        while ready or empty:
            verification.check()
            for _ in range(2):
                if ready: ordered.append(ready.popleft())
            if empty: ordered.append(empty.popleft())
        eligible=ordered
    selected,deferred=verification.select('independent',eligible,lambda p:(p[0],p[1]))
    deferred_ids={id(p) for p in deferred}
    deferred=[p for p in source_order if id(p) in deferred_ids]
    report['independent_selected_discovery']=sum(not p[2] for p in selected)
    report['independent_selected_confirmation']=sum(bool(p[2]) for p in selected)
    return selected,deferred


class AdaptiveRecallOrder:
    """Reorder reserved windows only; retain every candidate and bounded exploration.

    Confirmation success means a legal insertion; discovery success means new
    text evidence, not a recovered subtitle. Neither is ground-truth accuracy.
    """
    def __init__(self, pending, report):
        from collections import deque
        self._queues = {k: deque() for k in ('confirmation', 'discovery')}
        self._sequence = 0
        for item in pending:
            self.append(item)
        self.report = report
        self.stats = {k: dict(checked=0, useful=0) for k in ('confirmation', 'discovery')}
        self.cost = {k: dict(calls=0, useful=0, seconds=0.) for k in self.stats}
        report['independent_adaptive_cost'] = self.cost
        self.last = None
        self.streak = 0
        report['independent_adaptive_outcomes'] = self.stats
        report['independent_adaptive_reorders'] = 0

    @staticmethod
    def group(item):
        return 'confirmation' if item[2] else 'discovery'

    def append(self, item):
        self._queues[self.group(item)].append((self._sequence, item))
        self._sequence += 1

    def __iter__(self):
        while any(self._queues.values()):
            available = [k for k, q in self._queues.items() if q]
            first = min(available, key=lambda k: self._queues[k][0][0])
            group = first
            if len(available) == 2 and all(v['checked'] for v in self.stats.values()):
                # Laplace smoothing avoids treating a single success as certainty.
                rates = {k:(v['useful']+1)/(v['checked']+2) for k,v in self.stats.items()}
                # Use measured cost only after two actual calls per group. Cache
                # hits are evidence, not timing samples. Preserve exploration.
                if all(v['calls'] >= 2 for v in self.cost.values()):
                    rates = {k: (v['useful']+1)/(v['calls']+2) / max(.05, v['seconds']/v['calls'])
                             for k,v in self.cost.items()}
                if rates['confirmation'] != rates['discovery']:
                    group = max(rates, key=rates.get)
                if group == self.last and self.streak >= 3:
                    group = 'discovery' if group == 'confirmation' else 'confirmation'
            _, item = self._queues[group].popleft()
            if group != first:
                self.report['independent_adaptive_reorders'] += 1
            self.streak = self.streak+1 if self.last == group else 1
            self.last = group
            yield item

    def observe(self, group, useful, seconds=None):
        self.stats[group]['checked'] += 1
        self.stats[group]['useful'] += int(bool(useful))
        if seconds is not None and math.isfinite(seconds) and seconds >= 0:
            sample = self.cost[group]
            sample['calls'] += 1
            sample['useful'] += int(bool(useful))
            sample['seconds'] += seconds


def confirm_pending(rows, pending, wav, recognizer, report, *, cancel=None, progress=None, checkpoint=None, inference=None, adaptive=False, verification=None, deferred=(), speech_spans=None):
    from contextlib import nullcontext
    from .inference_director import BudgetExhausted
    import numpy as np
    from .recognition_performance import EvidenceCache, LazyEngine
    cache=EvidenceCache(checkpoint,"independent",report)
    guard_pcm=isinstance(report.get('acoustic_view_routing'),dict)
    from .acoustic_recovery_views import row_pcm_conflicts
    out=list(rows)
    index = None
    def current_index():
        nonlocal index
        if index is None:
            index = SubtitleOverlapIndex(out)
        return index
    accepted=set()
    convergence=guard_pcm
    accepted_rows={}
    if convergence:
        from .recovery_convergence import covered_window,intervals,remaining_records,sample_bounds,pending_windows,reconcile_independent
        from .interval_geometry import OccupiedIndex
        occupied=OccupiedIndex(intervals(out))
        denied=[]
    report.setdefault('independent_only', 0)
    report.setdefault('independent_empty_checked', 0)
    report.setdefault('independent_engine_load_seconds', 0.)
    report.setdefault('independent_engine_loads', 0)
    report.setdefault('independent_decode_seconds', 0.)
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy đối chứng')
    unresolved_by_window = {(r['start'], r['end']): r for r in report['unresolved']}
    protected={'candidate_pcm_zero','vad_pcm_zero_conflict','context_boundary_conflict','independent_pcm_zero','independent_candidate_pcm_zero'}
    def evidence_entry(lo,hi):
        entry=unresolved_by_window.get((lo,hi))
        if entry is None or entry.get('reason') in protected | {'inference_budget'}:
            entry=dict(start=lo,end=hi,reason='independent_discovery')
            report['unresolved'].append(entry)
            unresolved_by_window[(lo,hi)]=entry
        return entry
    def outcome(label):
        stats=report.setdefault('independent_route_outcomes',{})
        stats[label]=stats.get(label,0)+1
    # Only recycle reservations for windows never checked. Actual inference
    # budget remains authoritative, including for replacements.
    pending = list(pending)
    spare = list(deferred) if verification is not None and verification.selective else []
    # Rank deferred windows once, using the existing speech map. Never discard
    # unknown evidence; stable source order breaks equal scores. The cost
    # proxy is audio duration, not measured wall-clock inference time.
    if spare and speech_spans is not None:
        rank = _speech_priority(speech_spans, check)
        spare.sort(key=rank, reverse=True)
        report['independent_replacement_acoustic_ranked'] = True
    def replenish(lo, hi, *, audio_limit=None):
        if verification is None or not verification.selective:
            return
        verification.release_independent(lo, hi)
        report['independent_unused_reservations'] = report.get('independent_unused_reservations', 0) + 1
        if not spare or (audio_limit is not None and audio_limit <= 0):
            return
        # Try highest ranked affordable replacement; initial reservations retain priority.
        for j, (a, b, v) in enumerate(spare):
            check()
            if not (math.isfinite(a) and math.isfinite(b) and 0 <= a < b <= f.getnframes()/16000+.001):
                continue
            if audio_limit is not None and (min(f.getnframes(),round(b*16000))-max(0,round(a*16000)))/16000 > audio_limit:
                continue
            if v and not viable_views(a,b,v,current_index()):
                continue
            if convergence and not v and covered_window(occupied,a,b):
                continue
            if verification.reserve_independent_replacement(a,b):
                item = spare.pop(j)
                pending.append(item)
                if order is not None:
                    order.append(item)
                report['independent_replacements'] = report.get('independent_replacements',0)+1
                report['independent_budget_deferred'] = len(spare)
                break
    order = AdaptiveRecallOrder(pending, report) if adaptive else None
    total = len(pending) + len(spare)
    with wave.open(str(wav),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(16000,1,2): raise ValueError('PCM không hợp lệ')
        for i,(lo,hi,views) in enumerate(order if order is not None else pending):
            check()
            if not (math.isfinite(lo) and math.isfinite(hi) and 0<=lo<hi<=f.getnframes()/16000+.001):
                if math.isfinite(lo) and math.isfinite(hi) and hi > lo:
                    replenish(lo, hi)
                continue
            if convergence and not views and covered_window(occupied,lo,hi):
                report['independent_covered_windows']=report.get('independent_covered_windows',0)+1
                replenish(lo,hi)
                continue
            if views:
                views=viable_views(lo,hi,views,current_index())
                if not views:
                    report['independent_stale_skipped']=report.get('independent_stale_skipped',0)+1
                    if convergence:report.setdefault('independent_review_windows',[]).append(dict(start=lo,end=hi,confirmation=True))
                    replenish(lo,hi)
                    continue
            a=max(0,round(lo*16000)); b=min(f.getnframes(),round(hi*16000))
            if progress: progress(i,total,f'Đối chứng độc lập · vùng {i+1}/{len(pending)} · {lo:.2f}–{hi:.2f}s')
            if b<=a:
                replenish(lo, hi)
                if progress: progress(i+1,total,'Đối chứng độc lập · bỏ qua vùng không hợp lệ')
                continue
            guarded_audio=None
            if guard_pcm:
                # Validate even if independent text is available in cache.
                check();f.setpos(a);data=f.readframes(b-a)
                if len(data)!=2*(b-a):raise ValueError('PCM bị cắt cụt')
                guarded_audio=np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
                if not np.any(guarded_audio):
                    report['independent_pcm_zero_skipped']=report.get('independent_pcm_zero_skipped',0)+1
                    report['unresolved'].append(dict(start=lo,end=hi,reason='independent_pcm_zero'))
                    outcome('inspect_source')
                    replenish(lo,hi)
                    continue
                if views:
                    checked=[]; pcm_conflict=False
                    from .asr_word_evidence import valid_word_evidence
                    for v in views:
                        if any(not valid_word_evidence(s) or any(not s.start<=w.start<w.end<=s.end for w in (getattr(s,'words',None) or ())) for s in v):
                            report['independent_invalid_word_views']=report.get('independent_invalid_word_views',0)+1
                            report['unresolved'].append(dict(start=lo,end=hi,reason='independent_content_conflict'))
                            continue
                        conflicts=[p for s in v for p in row_pcm_conflicts(guarded_audio,s,a/16000)]
                        if not conflicts:checked.append(v)
                        else:
                            pcm_conflict=True
                            for x,y in conflicts:
                                report['unresolved'].append(dict(start=x,end=y,reason='independent_candidate_pcm_zero'))
                    views=checked
                    if not views:
                        if pcm_conflict:
                            report['independent_silent_views_rejected']=report.get('independent_silent_views_rejected',0)+1
                            outcome('inspect_source')
                        else:outcome('content_review')
                        replenish(lo,hi)
                        continue
            measured = None
            def compute():
                nonlocal measured
                with inference.attempt("sherpa",(b-a)/16000) if inference is not None else nullcontext():
                    # Cancellation may occur while waiting for the inference lease.
                    check()
                    if guarded_audio is not None:audio=guarded_audio
                    else:
                        f.setpos(a)
                        data=f.readframes(b-a)
                        if len(data)!=2*(b-a): raise ValueError("PCM bị cắt cụt")
                        audio=np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
                    # Resolve our explicit lazy wrapper inside the inference lease,
                    # on a cache miss only. Do not charge model construction to
                    # the first candidate group or probe arbitrary SDK methods.
                    engine = recognizer
                    if isinstance(recognizer, LazyEngine):
                        cold = recognizer.instance is None
                        if cold:
                            started = perf_counter()
                            try:
                                engine = recognizer.get()
                            finally:
                                report['independent_engine_load_seconds'] += perf_counter() - started
                            report['independent_engine_loads'] += 1
                        else:
                            engine = recognizer.get()
                    check()
                    started = perf_counter()
                    stream=engine.create_stream(); stream.accept_waveform(16000,audio); engine.decode_stream(stream); check()
                    text = str(stream.result.text or "").strip()
                    measured = perf_counter() - started
                    report['independent_decode_seconds'] += measured
                    return text
            try:
                raw_text=cache.run([a,b],compute,cancel)
            except BudgetExhausted:
                report["independent_inference_deferred"]=report.get("independent_inference_deferred",0)+1
                if convergence:
                    denied.append((lo,hi,views))
                    outcome('budget_deferred')
                # A denied call consumed no actual inference. Refund the region
                # reservation and seek a shorter affordable deferred candidate.
                # Previously selected windows still get a chance to hit cache.
                if inference is not None and hasattr(inference, 'remaining_audio'):
                    replenish(lo, hi, audio_limit=inference.remaining_audio())
                if progress: progress(i+1,total,'Đối chứng độc lập · hoãn do ngân sách')
                continue
            text=_norm(raw_text)
            if not views: report['independent_empty_checked']+=1
            entry = unresolved_by_window.get((lo, hi))
            if convergence:
                entry=evidence_entry(lo,hi)
            if entry is not None:
                entry['independent']=raw_text
                entry['independent_checked']=True
                if text and not views:
                    entry['reason']='independent_only_no_verified_timecode'
                    report['independent_only']+=1
                elif convergence and not text:
                    entry['reason']='independent_empty_no_gain'
            matches=[v for v in views if text and row_text_agrees(v,raw_text)]
            report['independent_checked']+=1
            if convergence and len(matches)>1:
                from .asr_recovery import _timing_agreement
                # Independent text cannot adjudicate incompatible timecodes.
                # Keep the text as an alignment candidate, never pick a time
                # only because one beam has a higher log probability.
                if any(not _timing_agreement(u,v) for j,u in enumerate(matches) for v in matches[j+1:]):
                    if entry is None:
                        entry=dict(start=lo,end=hi)
                        report['unresolved'].append(entry)
                        unresolved_by_window[(lo,hi)]=entry
                    entry.update(reason='independent_only_no_verified_timecode',independent=raw_text,
                                 independent_checked=True,timing_conflict=True)
                    report['independent_only']+=1
                    report['independent_timing_conflicts']=report.get('independent_timing_conflicts',0)+1
                    matches=[]
            if matches:
                # Keep Whisper timecodes; independent engine only confirms text.
                best=max(matches,key=lambda v: min(s.avg_logprob for s in v))
                if (all(lo<=s.start<s.end<=hi and not current_index().overlaps(s.start,s.end) for s in best)
                        and all(a.end<=b.start for a,b in zip(best,best[1:]))):
                    out.extend(best)
                    if index is not None: index.extend(best)
                    accepted.add((lo,hi)); report['independent_recovered']+=len(best); report['recovered']+=len(best)
                    if convergence:
                        accepted_rows[(lo,hi)]=list(best)
                        accepted_geometry=intervals(best)
                        report['independent_accepted_geometry_samples']=report.get('independent_accepted_geometry_samples',0)+sum(b0-a0 for a0,b0 in accepted_geometry)
                        for a0,b0 in accepted_geometry:occupied.add(a0,b0)
            if convergence:
                if (lo,hi) in accepted:outcome('accepted')
                elif entry.get('reason')=='independent_only_no_verified_timecode':outcome('alignment_review')
                elif not text:outcome('empty_no_gain')
                else:
                    entry['reason']='independent_content_conflict'
                    outcome('content_review')
            if order is not None:
                order.observe('confirmation' if views else 'discovery', (lo,hi) in accepted if views else bool(text), measured)
            if progress: progress(i+1,total,f'Đối chứng độc lập · đã kiểm tra {i+1}/{len(pending)}')
    if progress and total: progress(total,total,"Đối chứng độc lập · hoàn tất")
    if convergence:
        # Exact parent records are replaced once. Other overlapping reports,
        # including lexical/timing conflicts, remain untouched.
        remaining=[r for r in report['unresolved'] if (r['start'],r['end']) not in accepted or r.get('reason') in protected]
        partial=0
        for (lo,hi),items in accepted_rows.items():
            tails=remaining_records(lo,hi,items,reason='independent_partial_coverage',spans=speech_spans,occupied_samples=occupied.visible(*sample_bounds(lo,hi)))
            remaining.extend(tails);partial+=len(tails)
        report['independent_partial_regions']=partial
        report['unresolved']=remaining
        report['independent_pending_windows']=pending_windows(denied+spare)
        reconcile_independent(report,out)
    else:
        report['unresolved']=[r for r in report['unresolved'] if (r['start'],r['end']) not in accepted]
    return sorted(out,key=lambda s:s.start)

def select_verifier(language, preferred='none', *, inspect=None):
    from .chinese_asr import resolve_gap_verifier
    names=[preferred] if preferred!='none' else (['paraformer-zh','sensevoice'] if language=='zh' else ['sensevoice'])
    for name in names:
        effective, info, warning=resolve_gap_verifier(name,language,inspect=inspect)
        if effective!='none': return effective,info
    return 'none',None
