"""Conservative whole-video acoustic voice-group consensus (RC87)."""
from collections import defaultdict
from math import isfinite


def supported_timing(region, evidence, minimum):
    """Reject stale/out-of-cue VAD and impossible durations."""
    if evidence is None or evidence.flags: return False
    a,b=region
    x,y=evidence.start_ms,evidence.end_ms
    return (x is not None and y is not None and a<=x<y<=b
            and minimum<=evidence.speech_ms<=y-x)



def _pcm_evidence(results, assessments):
    """Optional exact cue PCM identities; never count a missing identity as new.

    Plain legacy lists retain their historical timing-only behavior. Production
    combined/gender workers request identities, including on cache hits.
    """
    digests = getattr(results, 'region_digests', None)
    if not digests:
        return None, set()
    if len(digests) != len(assessments):
        raise ValueError('Số dòng danh tính PCM không khớp')
    owners = defaultdict(set)
    for digest, assessment in zip(digests, assessments):
        if isinstance(digest, str) and digest:
            owners[digest].add(assessment.speaker)
    return digests, {digest for digest, labels in owners.items() if len(labels) > 1}


def _independent_rows(rows, digests, shared, *, index_at):
    """Greedy non-overlapping anchors; exact repeats cannot add a vote."""
    selected = []
    seen = set()
    for row in sorted(rows, key=lambda x: (x[1], x[0])):
        if selected and row[0] < selected[-1][1]:
            continue
        if digests is not None:
            digest = digests[row[index_at]]
            if not isinstance(digest, str) or not digest or digest in shared or digest in seen:
                continue
            seen.add(digest)
        selected.append(row)
    return selected


def _anchor_digests(rows, digests):
    return {digests[row[5]] for row in rows} if digests is not None else set()


def _independent_target(i, anchor_digests, digests, shared):
    if digests is None:
        return True
    digest = digests[i]
    return (isinstance(digest, str) and bool(digest) and digest not in shared
            and digest not in anchor_digests)


def reconcile_groups(regions, assessments, results, timing=()):
    """One vote per non-overlapping clean cue; never override conflicting strong evidence."""
    from .voice_classifier import UNKNOWN, LABELS
    if not len(regions) == len(assessments) == len(results):
        raise ValueError('Số dòng bằng chứng phân vai không khớp')
    from .speaker_quality import clean_interval_indices
    clean_indices = clean_interval_indices([(r[0], r[1], a.speaker) for r,a in zip(regions,assessments)])
    digests, shared = _pcm_evidence(results, assessments)
    groups = defaultdict(list)
    conflicting = set()
    observed_labels = defaultdict(set)
    for i, (region, a, (label, score)) in enumerate(zip(regions, assessments, results)):
        if i not in clean_indices or a.ambiguous or a.overlap or a.alternatives or a.speaker == 'Chưa rõ' or a.score is None or not isfinite(a.score) or not .65 <= a.score <= 1:
            continue
        ev = timing[i] if i < len(timing) else None
        if ev is not None and "voice_conflict" in ev.flags:
            conflicting.add(a.speaker)
        if label in LABELS and isfinite(score) and .78 <= score <= 1:
            observed_labels[a.speaker].add(label)
        if not supported_timing(region, ev, 800) or region[1]-region[0] < 1000:
            continue
        if label in LABELS and isfinite(score) and .78 <= score <= 1:
            groups[a.speaker].append((ev.start_ms, ev.end_ms, label, score, ev.speech_ms, i))
    conflicting.update(speaker for speaker, labels in observed_labels.items() if len(labels) > 1)
    profiles = {}
    anchors = {}
    for speaker, candidates in groups.items():
        if speaker in conflicting:
            continue
        # Reject any conflicting strong evidence, even overlapping duplicates.
        if len({x[2] for x in candidates}) != 1:
            conflicting.add(speaker)
            continue
        clean = _independent_rows((x for x in candidates if x[3] >= .85), digests, shared, index_at=5)
        if len(clean) >= 3 and sum(row[4] for row in clean) >= 3000:
            profiles[speaker] = (clean[0][2], min(x[3] for x in clean))
            anchors[speaker] = _anchor_digests(clean, digests)
    out = []
    for i,(a,(label,score)) in enumerate(zip(assessments,results)):
        ev = timing[i] if i < len(timing) else None
        # Reject unsupported direct votes as well as unsupported profile votes.
        if (i not in clean_indices or a.ambiguous or a.overlap or a.alternatives or a.speaker == 'Chưa rõ' or a.speaker in conflicting
                or a.score is None or not isfinite(a.score) or not .65 <= a.score <= 1
                or not supported_timing(regions[i], ev, 350)
                or not isfinite(score) or not 0 <= score <= 1):
            out.append((UNKNOWN,0.)); continue
        profile = profiles.get(a.speaker)
        ev = timing[i] if i < len(timing) else None
        if profile and label == UNKNOWN and (a.score or 0) >= .75 and ev is not None and ev.speech_ms >= 350 and not ev.flags:
            out.append((profile[0], min(profile[1], a.score)) if
                       _independent_target(i, anchors[a.speaker], digests, shared)
                       else (UNKNOWN, 0.))
        elif label in LABELS and (score < .78 or (profile and label != profile[0])):
            out.append((UNKNOWN,0.))
        else:
            out.append((label,score) if label in LABELS else (UNKNOWN,0.))
    return out, profiles


def binary_decision(region, assessment, result, evidence):
    """Explain every rejection; allow short, exceptionally strong corroborated speech."""
    from .voice_classifier import UNKNOWN, LABELS
    from dataclasses import replace
    label, score = result
    a = assessment
    silent_rival = bool(a.alternatives and evidence is not None and evidence.silent_rival_clear)
    if a.overlap or (a.alternatives and not silent_rival):
        return (UNKNOWN, 0.), 'competing_speakers'
    if evidence is None:
        return (UNKNOWN, 0.), 'missing_vad'
    if 'voice_conflict' in evidence.flags:
        return (UNKNOWN, 0.), 'conflicting_voice'
    if 'unusable_voice_sample' in evidence.flags:
        return (UNKNOWN, 0.), 'unusable_voice_sample'
    if label not in LABELS or not isfinite(score) or not .85 <= score <= 1:
        return (UNKNOWN, 0.), 'weak_model'
    flags = set(evidence.flags) - {'leading_gap', 'trailing_gap'}
    # Multiple pauses alone are not a second speaker. Require independent
    # strong agreement measured by the classifier before relaxing this flag.
    if {'multiple_regions', 'strong_window_consensus'} <= flags:
        flags -= {'multiple_regions', 'strong_window_consensus'}
    elif 'strong_window_consensus' in flags:
        flags.remove('strong_window_consensus')
    if flags:
        return (UNKNOWN, 0.), 'timing_' + ','.join(sorted(flags))
    ev = replace(evidence, flags=())
    if silent_rival:
        if score >= .95 and supported_timing(region, ev, 800):
            return (label, score), 'silent_rival_cleared'
        return (UNKNOWN, 0.), 'competing_speakers'
    if supported_timing(region, ev, 800):
        return (label, score), 'direct'
    # Do not infer identity from pitch or borrow a neighbouring label.
    # Short samples require a stronger model score AND independent Sherpa support.
    if (score >= .95 and ev.span_count == 1 and not a.ambiguous
            and a.speaker != 'Chưa rõ' and a.score is not None
            and isfinite(a.score) and .85 <= a.score <= 1
            and supported_timing(region, ev, 550)):
        return (label, score), 'short_corroborated'
    return (UNKNOWN, 0.), 'insufficient_speech'


def turn_vote_candidates(regions, assessments, results, timing):
    """Shared admission for local turn recovery and its final application.

    Direct votes remain untouched. Conflicting independent evidence only
    disables new contextual inheritance, not the original classification.
    """
    from .voice_classifier import UNKNOWN, LABELS
    from .speaker_quality import clean_interval_indices
    from dataclasses import replace
    if not len(regions) == len(assessments) == len(results) == len(timing):
        raise ValueError('Số dòng bằng chứng lượt nói không khớp')
    clean = clean_interval_indices([(a,b,x.speaker) for (a,b),x in zip(regions,assessments)])
    digests, shared = _pcm_evidence(results, assessments)
    strong = defaultdict(set)
    blocked = set()
    eligible = set()
    for i, (r,a,v,ev) in enumerate(zip(regions,assessments,results,timing)):
        label, score = v
        if ev is not None and 'voice_conflict' in ev.flags:
            blocked.add(a.speaker)
        if (i not in clean or a.ambiguous or a.overlap or a.alternatives
                or a.speaker in ('', 'Chưa rõ', 'Chưa xác định')
                or a.score is None or not isfinite(a.score) or not .85 <= a.score <= 1
                or ev is None or ev.span_count != 1
                or set(ev.flags)-{'leading_gap','trailing_gap'}
                or not supported_timing(r,replace(ev,flags=()),350)
                or label not in LABELS or not isfinite(score) or not .78 <= score <= 1
                or not _independent_target(i, set(), digests, shared)):
            continue
        direct, reason = binary_decision(r,a,v,ev)
        if direct[0] != UNKNOWN:
            strong[a.speaker].add(label)
        elif reason in ('weak_model','insufficient_speech'):
            eligible.add(i)
    return {i for i in eligible if assessments[i].speaker not in blocked
            and strong[assessments[i].speaker] <= {results[i][0]}}


def binary_context_decisions(regions, assessments, results, timing=(), *, identity_verdicts=None, turn_votes=None):
    """Recover only agreeing weak direct votes with independent local anchors.

    Sherpa cluster membership is supporting evidence, not proof of identity.
    Profiles are built only from original strong votes, never recovered votes.
    """
    from .voice_classifier import UNKNOWN, LABELS
    from dataclasses import replace
    from bisect import bisect_left
    if not len(regions) == len(assessments) == len(results):
        raise ValueError('Số dòng bằng chứng phân vai không khớp')
    digests, shared = _pcm_evidence(results, assessments)
    evs = [timing[i] if i < len(timing) else None for i in range(len(regions))]
    decisions = [binary_decision(r, a, v, e) for r,a,v,e in zip(regions, assessments, results, evs)]
    from .speaker_quality import clean_interval_indices
    clean_indices = clean_interval_indices([(r[0], r[1], a.speaker) for r,a in zip(regions,assessments)])
    candidates = defaultdict(list)
    labels = defaultdict(set)
    blocked = set()
    def clean_assessment(a):
        return (not a.ambiguous and not a.overlap and not a.alternatives
                and a.speaker not in ('', 'Chưa rõ', 'Chưa xác định')
                and a.score is not None and isfinite(a.score) and .85 <= a.score <= 1)
    for i,(r,a,(label,score),ev,(decision,reason)) in enumerate(zip(regions,assessments,results,evs,decisions)):
        # Even an otherwise unusable cue can warn against propagation.
        if ev is not None and 'voice_conflict' in ev.flags:
            blocked.add(a.speaker)
        if label in LABELS and isfinite(score) and .78 <= score <= 1:
            labels[a.speaker].add(label)
        if i not in clean_indices or not clean_assessment(a) or ev is None or ev.span_count != 1:
            continue
        if (reason == 'direct' and score >= .95 and ev.speech_ms >= 1000
                and not (set(ev.flags) - {'leading_gap','trailing_gap'})):
            candidates[a.speaker].append((r[0],r[1],ev.speech_ms,label,score,i))
    anchors = {}
    profiles = {}
    for speaker, rows in candidates.items():
        if speaker in blocked or len(labels[speaker]) != 1:
            continue
        # Earliest-finish scheduling prevents duplicate or overlapping votes.
        independent = _independent_rows(rows, digests, shared, index_at=5)
        if len(independent) >= 3 and sum(row[2] for row in independent) >= 3000:
            anchors[speaker] = (independent, [row[0] for row in independent], _anchor_digests(independent, digests))
            profiles[speaker] = (independent[0][3], min(row[4] for row in independent))
    for i,(r,a,(label,score),ev) in enumerate(zip(regions,assessments,results,evs)):
        if i not in clean_indices or decisions[i][0][0] != UNKNOWN or a.speaker not in anchors or not clean_assessment(a):
            continue
        if (label != profiles[a.speaker][0] or not isfinite(score) or not .78 <= score <= 1
                or ev is None or ev.span_count != 1
                or set(ev.flags) - {'leading_gap','trailing_gap'}
                or not supported_timing(r,replace(ev,flags=()),550)):
            continue
        rows, starts, anchor_digests = anchors[a.speaker]
        if not _independent_target(i, anchor_digests, digests, shared):
            continue
        # Require nearby, independent anchors on both sides. No extrapolation
        # across distant scenes, overlapping cues or missing acoustic votes.
        pos = bisect_left(starts,r[0])
        if pos == 0 or pos == len(rows):
            continue
        left,right = rows[pos-1],rows[pos]
        if not (0 <= r[0]-left[1] <= 30000 and 0 <= right[0]-r[1] <= 30000):
            continue
        decisions[i] = ((label,min(score,a.score,profiles[a.speaker][1])), 'context_corroborated')
    if identity_verdicts is not None:
        for i, (decision, reason) in enumerate(decisions):
            if reason == "context_corroborated":
                verdict = identity_verdicts.get(i, "identity_unavailable")
                decisions[i] = (decision, "identity_verified") if verdict == "identity_verified" else ((UNKNOWN, 0.), verdict)
    if turn_votes:
        eligible = turn_vote_candidates(regions, assessments, results, evs)
        for i, vote in turn_votes.items():
            if (type(i) is int and i in eligible and i not in (identity_verdicts or {})
                    and decisions[i][0][0] == UNKNOWN
                    and decisions[i][1] in ("weak_model", "insufficient_speech")):
                if vote[0] in LABELS and vote[0] == results[i][0] and isfinite(vote[1]) and .78 <= vote[1] <= 1:
                    decisions[i] = ((vote[0], min(vote[1], results[i][1], assessments[i].score)), "turn_corroborated")
    return decisions, profiles


def reconcile_binary(regions, assessments, results, timing=()):
    decisions, profiles = binary_context_decisions(regions, assessments, results, timing, identity_verdicts=getattr(results, "identity_verdicts", None), turn_votes=getattr(results, "turn_votes", None))
    return [decision for decision, _ in decisions], profiles


def binary_reason_text(reason):
    return {'silent_rival_cleared':'Vai cạnh tranh chỉ nằm ngoài vùng VAD; ONNX đồng thuận mạnh', 'turn_corroborated':'ONNX đồng thuận hai mẫu trong cùng lượt nói', 'direct':'Đủ bằng chứng trực tiếp', 'short_corroborated':'Mẫu ngắn được Sherpa hỗ trợ',
            'context_corroborated':'ONNX đồng thuận hồ sơ giọng độc lập trước và sau câu',
            'identity_verified':'Đã đối chiếu embedding độc lập', 'identity_mismatch':'Embedding không khớp hồ sơ', 'identity_rival':'Embedding gần người nói khác', 'identity_unavailable':'Chưa có model hoặc bằng chứng embedding', 'identity_missing_anchors':'Thiếu mẫu embedding độc lập', 'identity_missing_target':'Mẫu cần kiểm tra không đủ chất lượng', 'identity_missing_rival':'Thiếu bằng chứng đối chứng người nói khác', 'identity_overlap':'Vùng thoại chồng lấn', 'identity_invalid':'Embedding không hợp lệ', 'identity_budget':'Hết ngân sách embedding',
            'competing_speakers':'Có người nói cạnh tranh', 'missing_vad':'Thiếu bằng chứng VAD',
            'unusable_voice_sample':'Mẫu giọng quá yếu hoặc clipping', 'conflicting_voice':'Mẫu giọng mâu thuẫn', 'weak_model':'Điểm model chưa đủ',
            'insufficient_speech':'Thời lượng lời nói hoặc hỗ trợ chưa đủ'}.get(reason, reason)


def mixed_voice_clusters(regions, assessments, results, timing=()):
    """Diagnostic only: strong opposite acoustic labels within one speaker cluster.

    This is not proof of two identities and must not automatically split them.
    """
    from .voice_classifier import LABELS
    groups = defaultdict(set)
    for i, (region, a, (label, score)) in enumerate(zip(regions, assessments, results)):
        ev = timing[i] if i < len(timing) else None
        if (not a.ambiguous and not a.overlap and not a.alternatives
                and a.speaker != 'Chưa rõ' and a.score is not None
                and isfinite(a.score) and .65 <= a.score <= 1
                and label in LABELS and isfinite(score) and .85 <= score <= 1
                and supported_timing(region, ev, 800)):
            groups[a.speaker].add(label)
    return {speaker for speaker, labels in groups.items() if len(labels) > 1}


def binary_decision_summary(decisions):
    """Count final decision reasons, never interpret coverage as accuracy."""
    from collections import Counter
    from .voice_classifier import UNKNOWN
    counts = Counter(reason for _, reason in decisions)
    rejected = Counter(reason for (label, _), reason in decisions if label == UNKNOWN)
    return {'total': len(decisions), 'unknown': sum(rejected.values()),
            'reasons': dict(counts), 'rejected': dict(rejected)}
