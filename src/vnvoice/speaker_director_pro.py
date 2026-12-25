"""Deterministic casting helpers; no inference of personal identity."""
import re
import math
from collections import Counter


def voice_group(label):
    label = str(label).casefold()
    if 'chưa rõ' in label or 'chưa xác định' in label:
        return ''
    if 'thiên nam' in label or 'nam (ước lượng)' in label and 'nữ' not in label:
        return 'male'
    if 'thiên nữ' in label or 'nữ (ước lượng)' in label:
        return 'female'
    return ''


def voice_tags(voice):
    tags = set(re.findall(r'\w+', (voice['name']+' '+(voice.get('tags') or '')).casefold()))
    male = bool(tags & {'nam','male'}); female = bool(tags & {'nữ','nu','female'})
    return ('male' if male else 'female') if male != female else ''


def profile_groups(profiles):
    """Conflicting qualified profiles cannot silently overwrite one another."""
    evidence = {}
    for p in profiles:
        try:
            score = float(p.confidence)
        except (TypeError, ValueError, OverflowError):
            continue
        group = voice_group(p.presentation)
        if math.isfinite(score) and .65 <= score <= 1 and group:
            evidence.setdefault(str(p.speaker), set()).add(group)
    return {key: next(iter(values)) if len(values) == 1 else ''
            for key, values in evidence.items()}


def auto_bind(labels, profiles, voices, existing):
    groups = profile_groups(profiles)
    pools = {'male': [], 'female': []}
    for v in sorted(voices, key=lambda v: v['name'].casefold()):
        group = voice_tags(v)
        if group: pools[group].append(v['name'])
    result = dict(existing)
    active = sorted(set(labels))
    # Inactive roles retain their bindings but do not consume casting capacity.
    used = Counter(result[label] for label in active if result.get(label))
    for label in active:
        if result.get(label) or not label.strip() or "Chưa rõ" in label or "Chưa xác định" in label: continue
        explicit = voice_group(label)
        base = label.split(' · ', 1)[0]
        evidence = groups.get(label, groups.get(base))
        if evidence is not None and (not evidence or (explicit and explicit != evidence)):
            continue
        group = explicit or evidence or ''
        if group and pools[group]:
            chosen = min(pools[group], key=lambda v: (used[v], v.casefold()))
            result[label] = chosen; used[chosen] += 1
    return result


def cue_keys(cues):
    import hashlib, json
    return [hashlib.sha256(json.dumps([c.start_ms,c.end_ms,c.text],ensure_ascii=False).encode()).hexdigest() for c in cues]
