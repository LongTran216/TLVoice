"""Bounded, conservative auto-cluster refinement. Similarity is not probability."""
from collections import defaultdict
from hashlib import sha256
from bisect import bisect_left
import numpy as np


def sample_regions(turns, rate, length, limit=4, reserve=0):
    """Return dispersed primary spans followed by bounded reserve spans."""
    groups = defaultdict(list)
    ordered = sorted(turns, key=lambda t: t[0])
    from .speaker_quality import clean_interval_indices
    clean = clean_interval_indices([tuple(t[:3]) for t in ordered])
    accepted = defaultdict(list)
    for i,(a,b,label,*_) in enumerate(ordered):
        if b-a < 1800 or i not in clean:
            continue
        start=max(0,round((a+100)*rate/1000)); end=min(length,round((b-100)*rate/1000))
        if end-start < 1.5*rate: continue
        size=min(3*rate,end-start)
        pos=(start+end-size)//2
        # Repeated or overlapping annotations are not independent voice evidence.
        spans = accepted[label]
        j = bisect_left(spans, (pos,))
        if (j and spans[j-1][1] > pos) or (j < len(spans) and spans[j][0] < pos+size):
            continue
        spans.insert(j, (pos,pos+size))
        groups[label].append((pos,pos+size))
    result = {}
    for label, spans in groups.items():
        if len(spans)<2: continue
        primary = list(np.linspace(0,len(spans)-1,min(limit,len(spans))).astype(int))
        selected = set(primary)
        remaining = [i for i in range(len(spans)) if i not in selected] if reserve else []
        extra = [remaining[i] for i in np.linspace(0,len(remaining)-1,min(reserve,len(remaining))).astype(int)] if reserve and remaining else []
        result[label] = [spans[i] for i in primary+extra]
    return result


def normalize_bank(bank, threshold=.88):
    valid={}
    for label, vectors in bank.items():
        try: x=np.asarray(vectors,dtype=float)
        except (TypeError, ValueError): continue
        if x.ndim!=2 or len(x)<2 or not np.isfinite(x).all(): continue
        norms=np.linalg.norm(x,axis=1)
        if not np.isfinite(norms).all() or np.any(norms<1e-8): continue
        x=x/norms[:,None]
        if (x@x.T).min()<threshold: continue
        valid[label]=x
    return valid

def conflicting_pairs(turns):
    # One sweep over start times, keeping the latest end per speaker.
    conflicts=set()
    active={}
    for a,b,label,*_ in sorted(turns,key=lambda t:t[0]):
        if b<=a: continue
        active={l:end for l,end in active.items() if end>a}
        conflicts.update(frozenset((label,l)) for l in active if l!=label)
        active[label]=max(b,active.get(label,b))
    return conflicts


def merge_similar(turns, embeddings, threshold=.88, secondary_embeddings=None):
    """Complete-link evidence: every sample pair must agree, never merge overlaps."""
    labels=list(dict.fromkeys(t[2] for t in turns))
    conflicts=conflicting_pairs(turns)
    valid=normalize_bank(embeddings, threshold)
    secondary=normalize_bank(secondary_embeddings, threshold) if secondary_embeddings is not None else None
    scores={}
    for i,l in enumerate(labels):
        for r in labels[i+1:]:
            if l in valid and r in valid and valid[l].shape[1]==valid[r].shape[1]:
                key=frozenset((l,r))
                if key in conflicts: continue
                score=float((valid[l]@valid[r].T).min())
                if secondary is not None:
                    if l not in secondary or r not in secondary or secondary[l].shape[1]!=secondary[r].shape[1]: continue
                    score=min(score,float((secondary[l]@secondary[r].T).min()))
                scores[key]=score
    groups=[[l] for l in labels]
    while True:
        best=None; score=threshold
        for i,g in enumerate(groups):
            for j,h in enumerate(groups[i+1:],i+1):
                s=min(scores.get(frozenset((l,r)),-1) for l in g for r in h)
                if s>=threshold and (best is None or s>score): best=(i,j); score=s
        if best is None: break
        i,j=best; groups[i].extend(groups.pop(j))
    mapping={l:g[0] for g in groups for l in g}
    # Renumber in original first-appearance order.
    names={}
    result=[]
    for a,b,l,*tail in turns:
        key=mapping[l]; name=names.setdefault(key,f'Speaker {len(names)+1}')
        result.append([a,b,name,*tail])
    return result,len(labels)-len(groups)


def refine(turns, mono, rate, extract, secondary_extract=None, *, regions=None, sample_limit=None):
    # Prevent an unbounded second inference pass on noisy long movies.
    if not 2<=len({t[2] for t in turns})<=24: return turns,0
    if regions is None:
        regions=sample_regions(turns,rate,len(mono),4,8)
        sample_limit=4
    if len(regions)<2: return turns,0
    # A pair with overlapping turns can never merge, regardless of embeddings.
    # Restrict this shortcut to canonical worker labels: legacy callers with
    # arbitrary labels retain the original renumbering behavior.
    labels = list(dict.fromkeys(t[2] for t in turns))
    eligible = set(regions)
    if labels == [f'Speaker {i+1}' for i in range(len(labels))]:
        candidates = [label for label, spans in regions.items() if len(spans) >= 2 and label in labels]
        conflicts = conflicting_pairs(turns)
        eligible = {l for l in candidates for r in candidates
                    if l != r and frozenset((l, r)) not in conflicts}
        if len(eligible) < 2: return turns,0
    # Exact copies of the same PCM are not independent speaker evidence.
    # Preflight across banks before any inference, including cross-label copies.
    prepared={}
    owners=defaultdict(set)
    for label,spans in regions.items():
        usable=[]
        entries=[]
        seen=set()
        # Validate in chronological order; rank valid evidence by primary/reserve order.
        order = {span: i for i, span in reversed(list(enumerate(map(tuple, spans))))}
        for a,b in sorted(spans):
            if not 0 <= a < b <= len(mono): continue
            if usable and a < usable[-1][1]: continue
            x=mono[a:b]
            if not x.size or not np.isfinite(x).all() or np.sqrt(np.mean(x*x))<.003 or np.mean(np.abs(x)>=.999)>.005: continue
            usable.append((a,b))
            fingerprint=sha256(np.ascontiguousarray(x).tobytes()).digest()
            owners[fingerprint].add(label)
            entries.append((a,b,fingerprint))
        if sample_limit is not None:
            entries.sort(key=lambda item: order[item[:2]])
        # Deduplicate only after primary priority is restored.
        unique=[]
        for entry in entries:
            if entry[2] not in seen:
                seen.add(entry[2]); unique.append(entry)
        prepared[label]=unique
    prepared={label:[(a,b) for a,b,fp in entries if len(owners[fp])==1]
              for label,entries in prepared.items() if label in eligible}
    if sample_limit is not None:
        prepared={label:sorted(spans[:sample_limit]) for label,spans in prepared.items()}
    vectors={}
    accepted_spans={}
    for label,usable in prepared.items():
        if len(usable)<2: continue
        samples=[]
        kept=[]
        for a,b in usable:
            value=extract(mono[a:b])
            if value is not None:
                samples.append(value)
                kept.append((a,b))
        if len(samples)>=2:
            vectors[label]=samples
            accepted_spans[label]=kept
    if len(vectors)<2: return turns,0
    if secondary_extract is None:
        return merge_similar(turns,vectors)
    # A secondary model can only veto a primary-eligible pair, never rescue it.
    # Include ALL eligible pairs, not just those selected by greedy merging.
    valid=normalize_bank(vectors)
    eligible=set()
    labels=list(valid)
    conflicts=conflicting_pairs(turns)
    for i,l in enumerate(labels):
        for r in labels[i+1:]:
            if frozenset((l,r)) not in conflicts and valid[l].shape[1]==valid[r].shape[1] and float((valid[l]@valid[r].T).min())>=.88:
                eligible.update((l,r))
    secondary={}
    for label in labels:
        if label not in eligible: continue
        samples=[]
        for a,b in accepted_spans[label]:
            other=secondary_extract(mono[a:b])
            if other is not None: samples.append(other)
        if len(samples)==len(accepted_spans[label]) and len(samples)>=2:
            secondary[label]=samples
    return merge_similar(turns,vectors,secondary_embeddings=secondary)


def split_mixed_clusters(turns, mono, rate, extract, *, budget=32,
                         within=.88, between=.45):
    """Experimental complete-link split of fully sampled clusters.

    No extrapolation to unsampled turns; never split overlaps or fixed-count
    diarization (caller). Thresholds are conservative hypotheses, not calibrated.
    """
    from .speaker_quality import clean_interval_indices
    if rate <= 0 or not 0 <= between < within <= 1 or budget < 4:
        return turns, 0
    groups = defaultdict(list)
    clean = clean_interval_indices([tuple(t[:3]) for t in turns])
    for i, t in enumerate(turns):
        groups[t[2]].append(i)
    changed = {}
    names = set(groups)
    spent = 0
    for label, ids in groups.items():
        if not 4 <= len(ids) <= 32 or spent + len(ids) > budget:
            continue
        ordered = sorted(ids, key=lambda i: turns[i][0])
        if any(i not in clean or not 1800 <= turns[i][1]-turns[i][0] <= 6000 for i in ordered):
            continue
        if any(turns[i][1] > turns[j][0] for i,j in zip(ordered,ordered[1:])):
            continue
        vectors = []
        fingerprints = set()
        spans = []
        for i in ordered:
            a,b = turns[i][:2]
            start = round((a+100)*rate/1000); end = round((b-100)*rate/1000)
            if start < 0 or end > len(mono) or end-start < 1.5*rate:
                break
            x = mono[start:end]
            if not np.isfinite(x).all() or np.sqrt(np.mean(x*x)) < .003 or np.mean(np.abs(x)>=.999) > .005:
                break
            fingerprint = sha256(np.ascontiguousarray(x).tobytes()).digest()
            if fingerprint in fingerprints:
                break
            fingerprints.add(fingerprint)
            spans.append((start,end))
        # A split requires every turn. Preflight all samples before spending
        # inference budget on a cluster that cannot possibly be split.
        if len(spans) != len(ordered):
            continue
        # Track complete-link components incrementally. A singleton needs
        # at least one future sample; an inconsistent component cannot be repaired.
        components_so_far = []
        for start,end in spans:
            spent += 1
            raw = extract(mono[start:end])
            try:
                v = np.asarray(raw,dtype=np.float64)
                norm = np.linalg.norm(v)
                if v.ndim != 1 or not v.size or not np.isfinite(v).all() or not np.isfinite(norm) or norm < 1e-8:
                    break
                if vectors and v.shape != vectors[0].shape:
                    break
                v = v/norm
                # An edge in the forbidden similarity band cannot belong
                # to either a within-group or cross-group pair.
                edges = [float(old @ v) for old in vectors]
                if any(between < edge < within for edge in edges):
                    break
                strong = [edge >= within for edge in edges]
                matches = [g for g in components_so_far if any(strong[j] for j in g)]
                if len(matches) > 1 or any(not all(strong[j] for j in g) for g in matches):
                    break
                if matches:
                    matches[0].append(len(vectors))
                else:
                    components_so_far.append([len(vectors)])
                vectors.append(v)
                left = len(spans) - len(vectors)
                if sum(len(g) == 1 for g in components_so_far) > left:
                    break
                if len(components_so_far) == 1 and left < 2:
                    break
            except (TypeError, ValueError, OverflowError):
                break
        if len(vectors) != len(ordered):
            continue
        v = np.stack(vectors); sim = v @ v.T
        # A valid partition must have all within-group edges >= within,
        # and all cross-group edges <= between. Connected components of
        # the strong-edge graph are therefore the only possible partition.
        remaining = set(range(len(ordered)))
        components = []
        while remaining:
            seed = min(remaining)
            remaining.remove(seed)
            component = [seed]
            for j in component:
                neighbors = sorted(k for k in remaining if sim[j,k] >= within)
                remaining.difference_update(neighbors)
                component.extend(neighbors)
            components.append(sorted(component))
        if len(components) < 2 or any(len(g) < 2 for g in components):
            continue
        if any(sim[np.ix_(g,g)].min() < within for g in components):
            continue
        if any(sim[np.ix_(g,h)].max() > between
               for i,g in enumerate(components) for h in components[i+1:]):
            continue
        for group in components[1:]:
            suffix = 2
            new = f'{label} · {suffix}'
            while new in names:
                suffix += 1
                new = f'{label} · {suffix}'
            names.add(new)
            for j in group:
                changed[ordered[j]] = new
    if not changed:
        return turns, 0
    output = [[*t[:2], changed.get(i,t[2]), *t[3:]] for i,t in enumerate(turns)]
    return output, len(set(changed.values()))
