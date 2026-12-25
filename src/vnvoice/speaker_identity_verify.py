"""Bounded independent acoustic verification of contextual voice votes.

Cosine scores are similarity, not calibrated probabilities. No new labels are
created here; verification can only veto a contextual inheritance.
"""
from collections import defaultdict
from dataclasses import replace
from math import isfinite
import logging
import hashlib
import numpy as np



class _ContextAnchorIndex:
    """Bounded-time queries with the legacy stable nearest-first ordering."""
    def __init__(self, regions, timing, anchors, rivals):
        from .interval_index import IntervalIndex
        self.own = {}
        for speaker, rows in anchors.items():
            # Ascending end, reverse original order within ties: reversing the
            # slice preserves legacy descending-end stable order.
            ends = sorted(rows, key=lambda j: (regions[j][1], -j))
            starts = sorted(rows, key=lambda j: (regions[j][0], j))
            self.own[speaker] = (ends, [regions[j][1] for j in ends],
                                 starts, [regions[j][0] for j in starts])
        self.rivals = [(s, j) for s, rows in rivals.items() for j in rows]
        self.rival_index = IntervalIndex(self.rivals, lambda item:
            (timing[item[1]].start_ms, timing[item[1]].end_ms))

    def nearby(self, speaker, a, b):
        from bisect import bisect_left, bisect_right
        ends, ev, starts, sv = self.own.get(speaker, ((), (), (), ()))
        before = ends[bisect_left(ev, a-30000):bisect_right(ev, a)]
        after = starts[bisect_left(sv, b):bisect_right(sv, b+30000)]
        return list(reversed(before)), list(after)

    def nearby_rivals(self, speaker, ev):
        # Closed boundaries matter: exactly 30 seconds is eligible. Distance
        # uses actual speech endpoints, including long turns crossing the horizon.
        return [self.rivals[k][1] for k in self.rival_index.hits(
            ev.start_ms-30000, ev.end_ms+30000, touching=True)
            if self.rivals[k][0] != speaker]

def verify_context(regions, assessments, results, timing, audio, extract, *, budget=32,
                   cancel=None, rate=16000, threshold=.88, margin=.08):
    from .speaker_identity import binary_context_decisions, supported_timing
    from .speaker_quality import clean_interval_indices
    decisions, _ = binary_context_decisions(regions, assessments, results, timing)
    pending = [i for i, (_, reason) in enumerate(decisions) if reason == 'context_corroborated']
    verdicts = {i: 'identity_budget' for i in pending}
    if not pending:
        return verdicts
    clean = clean_interval_indices([(a,b,x.speaker) for (a,b),x in zip(regions,assessments)])
    def valid_span(i, ev, minimum):
        return (ev is not None and ev.span_count == 1
                and not (set(ev.flags) - {'leading_gap', 'trailing_gap'})
                and supported_timing(regions[i], replace(ev, flags=()), minimum))

    anchors = defaultdict(list)
    rival_anchors = defaultdict(list)
    for i, ((_, reason), a, ev, raw) in enumerate(zip(decisions,assessments,timing,results)):
        # Identity competition is independent of gender classification. A clean
        # rival with an uncertain gender vote still supplies speaker evidence.
        if (i in clean and a.speaker not in ('', 'Chưa rõ', 'Chưa xác định')
                and valid_span(i, ev, 800)
                and not a.ambiguous and not a.overlap and not a.alternatives
                and a.score is not None and isfinite(a.score) and .85 <= a.score <= 1):
            rival_anchors[a.speaker].append(i)
        if (i in clean and reason == 'direct' and .95 <= raw[1] <= 1
                and valid_span(i, ev, 1000) and not a.ambiguous
                and not a.overlap and not a.alternatives and a.score is not None
                and isfinite(a.score) and .85 <= a.score <= 1):
            anchors[a.speaker].append(i)
    index = _ContextAnchorIndex(regions, timing, anchors, rival_anchors)
    cache = {}; content_cache = {}; samples = {}; spent = 0
    def sample(i):
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy xác minh người nói')
        if i in samples: return samples[i]
        samples[i] = None
        ev = timing[i]
        if ev is None or i not in clean: return None
        a = round(ev.start_ms*rate/1000); b = round(ev.end_ms*rate/1000)
        if not 0 <= a < b <= len(audio): return None
        if b-a > 3*rate:
            a += (b-a-3*rate)//2; b = a+3*rate
        raw = np.ascontiguousarray(audio[a:b])
        x = raw.astype(np.float32)/32768 if raw.dtype.kind == 'i' else raw.astype(np.float32)
        if len(x)<.55*rate or not np.isfinite(x).all() or np.sqrt(np.mean(x*x))<.003 or np.mean(np.abs(x)>=.999)>.005: return None
        samples[i] = (a, b, hashlib.sha256(raw.tobytes()).digest())
        return samples[i]
    def vector(i):
        nonlocal spent
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy xác minh người nói')
        if i in cache: return cache[i]
        cache[i] = None
        prepared = sample(i)
        if prepared is None: return None
        a,b,fingerprint = prepared
        # Identical PCM is not independent evidence, even at another timecode.
        # Reuse its vector (including failed inference) without spending budget.
        if fingerprint in content_cache:
            cache[i] = content_cache[fingerprint]
            return cache[i]
        if spent >= budget: return None
        raw = np.ascontiguousarray(audio[a:b])
        x = raw.astype(np.float32)/32768 if raw.dtype.kind == 'i' else raw.astype(np.float32)
        spent += 1
        content_cache[fingerprint] = None
        try:
            v = extract(x)
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy xác minh người nói')
        except InterruptedError:
            raise
        except Exception:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy xác minh người nói')
            logging.exception("Không trích xuất được embedding câu %s", i)
            return None
        try: v = np.asarray(v,dtype=np.float64); n = np.linalg.norm(v)
        except (TypeError,ValueError): return None
        if v.ndim != 1 or not 0<v.size<=4096 or not np.isfinite(v).all() or not np.isfinite(n) or n<1e-8: return None
        cache[i] = content_cache[fingerprint] = (v/n, fingerprint)
        return cache[i]
    for i in pending:
        if i not in clean:
            verdicts[i]='identity_overlap'; continue
        a,b=regions[i]; speaker=assessments[i].speaker
        # Cheap PCM feasibility check before consuming the shared inference budget.
        prepared = sample(i)
        if prepared is None:
            verdicts[i]='identity_missing_target'; continue
        before, after = index.nearby(speaker, a, b)
        # Stop scanning as soon as three distinct samples across both sides exist.
        # Keep only small metadata in memory, not additional PCM buffers.
        left=set(); right=set()
        for pool, fingerprints in ((before,left),(after,right)):
            for j in pool:
                item=sample(j)
                if item is not None and item[2]!=prepared[2]:
                    fingerprints.add(item[2])
                if len(fingerprints)>=3: break
        if not left or not right or len(left | right)<3:
            verdicts[i]='identity_missing_anchors'; continue
        target=vector(i)
        if target is None:
            verdicts[i]='identity_missing_target'; continue
        chosen=[]; fingerprints={target[1]}; bank=[]
        # Require distinct anchors on both sides, then a third independent sample.
        for pool in (before,after,before+after):
            found=False
            for j in pool:
                if j in chosen or any(regions[j][0]<regions[k][1] and regions[k][0]<regions[j][1] for k in chosen): continue
                entry=vector(j)
                if entry is None or entry[1] in fingerprints: continue
                chosen.append(j); bank.append(entry[0]); fingerprints.add(entry[1]); found=True; break
            if not found: break
        if len(bank)!=3:
            verdicts[i]='identity_missing_anchors'; continue
        if any(v.shape!=target[0].shape for v in bank):
            verdicts[i]='identity_invalid'; continue
        mat=np.stack(bank); own=float(np.min(mat@target[0])); coherence=float(np.min(mat@mat.T))
        if coherence<threshold or own<threshold:
            verdicts[i]='identity_mismatch'; continue
        # Rival evidence is a veto, not a way to assign a different identity.
        # Measure proximity to the actual speech interval, not just cue start.
        # Long preceding turns can start outside the horizon yet end next to
        # the target. Missing that rival would permit unsafe inheritance.
        def rival_distance(j):
            ev = timing[j]
            target_ev = timing[i]
            return max(0, target_ev.start_ms - ev.end_ms,
                       ev.start_ms - target_ev.end_ms)
        rivals = index.nearby_rivals(speaker, timing[i])
        # A single atypical rival sample can hide a close competing voice.
        # Check up to two independent clean samples per rival, nearest first.
        # If the budget cannot complete the available checks, abstain.
        rival_banks=defaultdict(list)
        rival_fingerprints=defaultdict(set)
        rival_uncertain=set()
        for j in sorted(rivals,key=lambda j:(rival_distance(j), j)):
            s=assessments[j].speaker
            bank_rows=rival_banks[s]
            if len(bank_rows)>=2 or any(regions[j][0]<regions[k][1] and regions[k][0]<regions[j][1] for k in bank_rows): continue
            entry=vector(j)
            if entry is None or entry[0].shape!=target[0].shape:
                rival_uncertain.add(s); continue
            if float(entry[0]@target[0])>=own-margin:
                verdicts[i]='identity_rival'; break
            if entry[1] in rival_fingerprints[s]: continue
            rival_fingerprints[s].add(entry[1]); bank_rows.append(j)
        else:
            verdicts[i]='identity_missing_rival' if any(len(rival_banks[s])<2 for s in rival_uncertain) else 'identity_verified'
    return verdicts


def verify_with_local_model(regions, assessments, results, timing, audio, *, cancel=None):
    from .speaker_identity import binary_context_decisions, supported_timing
    decisions,_=binary_context_decisions(regions,assessments,results,timing)
    pending={i:'identity_unavailable' for i,(_,reason) in enumerate(decisions) if reason=='context_corroborated'}
    if not pending: return {}
    import logging
    try:
        from .sherpa_models import model_root
        from .speaker_embedding_cache import EmbeddingCache, refinement_cache_root
        from .resource_runtime import cpu_budget
        model=model_root()/'embedding.onnx'
        if not model.is_file(): return pending
        import sherpa_onnx as s
        threads=cpu_budget(4)
        def factory(path):
            engine=s.SpeakerEmbeddingExtractor(s.SpeakerEmbeddingExtractorConfig(model=str(path),num_threads=threads,provider='cpu'))
            def extract(x):
                stream=engine.create_stream(); stream.accept_waveform(sample_rate=16000,waveform=x); stream.input_finished()
                return engine.compute(stream) if engine.is_ready(stream) else None
            return extract
        root=refinement_cache_root()
        cache=EmbeddingCache(root,model,16000,threads,factory)
        try: return verify_context(regions,assessments,results,timing,audio,cache,cancel=cancel)
        finally: cache.close()
    except InterruptedError: raise
    except Exception:
        logging.exception('Không xác minh được embedding RC250; giữ câu cần kiểm tra')
        return pending
