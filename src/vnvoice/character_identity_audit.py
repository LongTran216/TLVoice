"""Read-only label consistency diagnostics, not face re-identification."""
from collections import defaultdict, deque, Counter
from .speaker_evidence_guard import valid_identity, independent_rows, trusted_anchors

UNKNOWN = {'', 'nam', 'nữ', 'male', 'female', 'unknown', 'chưa rõ', 'chưa xác định'}


def balanced_targets(rows, by_row, reserved, *, priority=()):
    """Interleave visible associations and audio-only targets, then labels.

    Preserve time order within each label/evidence class. Missing visual evidence
    is not a negative identity signal. No additional inference is requested.
    """
    pools = [defaultdict(deque), defaultdict(deque)]
    for i,r in sorted(rows.items(), key=lambda p:(p[1]['start_ms'],p[0])):
        if i in reserved or r['locked']: continue
        visible = any(x['status']=='experimental_association' for x in by_row[i])
        pools[not visible][r['label']].append(i)
    queues = [deque(p.values()) for p in pools]
    result=[]
    while any(queues):
        for q in queues:
            if not q: continue
            group=q.popleft(); result.append(group.popleft())
            if group: q.append(group)
    # Alternate risk and representative targets, retaining the original
    # label/visibility fairness within each queue. No extra model calls.
    flagged = set(priority)
    urgent = deque(i for i in result if i in flagged)
    regular = deque(i for i in result if i not in flagged)
    ordered = []
    while urgent or regular:
        if urgent: ordered.append(urgent.popleft())
        if regular: ordered.append(regular.popleft())
    return ordered


def audit_labels(rows, anchors, reviewed, acoustic):
    """Flag repeated label/identity inconsistencies; never recommend auto merge.

    Require two independent nonoverlapping cues per relationship. Independence
    metadata is supplied by the acoustic engine; absent metadata means no flags.
    """
    if 'duplicate_pcm_groups' not in acoustic or 'valid_reference_rows' not in acoustic:
        return {'status':'independence_unavailable','split_candidates':[], 'merged_label_candidates':[], 'relationships':[]}
    if not acoustic.get('reference_banks_complete'):
        return {'status':'reference_banks_incomplete','split_candidates':[], 'merged_label_candidates':[], 'relationships':[]}
    duplicates={i for group in acoustic['duplicate_pcm_groups'] for i in group}
    valid_anchors=trusted_anchors(rows, anchors, acoustic)
    reviewed_counts=Counter(r['row'] for r in reviewed)
    reserved={a['row'] for a in anchors}
    clean=independent_rows(rows)
    links=defaultdict(list)
    for a in anchors:
        if a['row'] not in valid_anchors: continue
        links[(rows[a['row']]['label'],a['identity'])].append((a['row'],'anchor'))
    for r in reviewed:
        if (r['row'] in rows and r['row'] not in reserved and reviewed_counts[r['row']]==1
                and not rows[r['row']]['locked'] and valid_identity(r['proposed_identity'])):
            links[(rows[r['row']]['label'],r['proposed_identity'])].append((r['row'],'proposal'))
    relationships=[]; by_label=defaultdict(list); by_identity=defaultdict(list)
    for (label,identity), candidates in sorted(links.items()):
        if not valid_identity(label): continue
        # Earliest finishing interval maximizes count of disjoint time intervals.
        selected=[]; end=-1
        for i,kind in sorted(candidates,key=lambda x:(rows[x[0]]['end_ms'],rows[x[0]]['start_ms'],x[0])):
            r=rows[i]
            if i in duplicates or i not in clean or r['start_ms']<end:continue
            end=r['end_ms']; selected.append({'row':i,'kind':kind})
        rel=dict(label=label,identity=identity,independent_cues=len(selected),evidence=selected)
        relationships.append(rel)
        if len(selected)>=2:
            by_label[label].append(rel); by_identity[identity].append(rel)
    def flags(groups,key):
        output = []
        for name, rels in sorted(groups.items()):
            # Each relationship has independent samples internally, but two
            # relationships can still share overlapping acoustic time windows.
            # Require an independent pair of relationships before flagging.
            compatible = []
            for pos, left in enumerate(rels):
                for right in rels[pos+1:]:
                    if all(rows[a['row']]['end_ms'] <= rows[b['row']]['start_ms']
                           or rows[b['row']]['end_ms'] <= rows[a['row']]['start_ms']
                           for a in left['evidence'] for b in right['evidence']):
                        compatible.extend((left, right))
            if compatible:
                output.append({key:name, 'relationships':[r for r in rels if r in compatible]})
        return output
    return dict(status='manual_review_only',relationships=relationships,
                split_candidates=flags(by_identity,'identity'),merged_label_candidates=flags(by_label,'label'))
