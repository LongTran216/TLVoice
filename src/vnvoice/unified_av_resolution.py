"""Conservative, explicit row-level resolution; never merges whole labels."""
from .speaker_correction import approved_changes
from .speaker_evidence_guard import unique_rows, independent_rows, trusted_anchors, valid_interval


def proposals(report, result):
    if report['source'] != result['source']:
        raise ValueError('Nguồn không khớp.')
    rows = unique_rows(report)
    ac = result['acoustic']; meta = ac['acoustic']
    anchors = trusted_anchors(rows, ac['anchors'], meta)
    if not anchors:
        return {'results': []}
    duplicates = {i for group in meta['duplicate_pcm_groups'] for i in group}
    reserved = {a['row'] for a in ac['anchors']}
    conflicts = {i for p in result['pairs'] if p['status']=='modality_conflict' for i in p['rows']}
    clean = independent_rows(rows)
    # Conflicting anchors cannot support corrections elsewhere. A conflict is
    # uncertainty, not evidence that either modality or label is wrong.
    anchors = {i:name for i,name in anchors.items() if i not in conflicts}
    support = {}
    support_rows = {}
    pair_counts = {}
    for p in result['pairs']:
        key = tuple(sorted(p['rows']))
        pair_counts[key] = pair_counts.get(key, 0) + 1
    for p in result['pairs']:
        if p['status'] not in ('joint_split_candidate','joint_merge_candidate'): continue
        a,b = p['rows']
        if p['labels'] != [rows[a]['label'],rows[b]['label']]: raise ValueError('Nhãn đã thay đổi.')
        if a == b or pair_counts[tuple(sorted((a,b)))] != 1:
            continue
        if not all(i in clean for i in (a,b)):
            continue
        if not (rows[a]['end_ms'] <= rows[b]['start_ms'] or rows[b]['end_ms'] <= rows[a]['start_ms']):
            continue
        for i,j in ((a,b),(b,a)):
            if j in anchors and p['voice']=='same' and p['visual']=='same' and anchors[j]==rows[j]['label']:
                support.setdefault(i,set()).add(anchors[j])
                support_rows.setdefault(i,set()).add(j)
    found=[]; seen=set()
    for r in ac['rows']:
        i=r['row']; old=rows[i]['label']; target=r['proposed_identity']
        if i in seen: raise ValueError('Đề xuất trùng.')
        seen.add(i)
        if (i not in clean or i in reserved or i in conflicts or i in duplicates or rows[i]['locked'] or
            r['status']!='label_conflict_review' or r['previous_label']!=old or
            target==old or support.get(i)!= {target}): continue
        proposal = dict(row=i,previous_label=old,identity=target,status='proposed_for_manual_approval',reference_rows=sorted(support_rows[i]))
        refs = independent_references(rows, proposal)
        if not refs: continue
        proposal['reference_rows'] = sorted(clip[0] for clip in refs)
        found.append(proposal)
    return {'results':found}


def independent_references(rows, proposal):
    """Maximum number of disjoint valid reference intervals (earliest finish)."""
    clips = []
    target = rows[proposal['row']]
    start, end = target['start_ms'], target['end_ms']
    if type(start) is not int or type(end) is not int or not 0 <= start < end:
        return ()
    for i in set(proposal['reference_rows']):
        r = rows[i]; a,b = r['start_ms'],r['end_ms']
        if type(a) is int and type(b) is int and 0 <= a < b and (b <= start or end <= a):
            clips.append((i,a,b))
    selected = []; last = -1
    for clip in sorted(clips,key=lambda c:(c[2],c[1],c[0])):
        if clip[1] >= last:
            selected.append(clip); last = clip[2]
    return tuple(selected)


def review_queue(report, result):
    """Rank manual proposals by independent references, not probability."""
    rows = {r['row']:r for r in report['rows']}
    queue = []
    for p in proposals(report,result)['results']:
        refs = independent_references(rows,p)
        if not refs: continue
        r = rows[p['row']]
        queue.append(dict(p, independent_count=len(refs), clips=((p['row'],r['start_ms'],r['end_ms']),refs[0])))
    return sorted(queue,key=lambda p:(-p['independent_count'],p['row']))


def audition_intervals(report, result, row):
    """Return original and a verified reference clip; never guess a reference."""
    if type(row) is not int:
        return ()
    return next((p['clips'] for p in review_queue(report,result) if p['row']==row), ())


def resolve(report,result,selected,cues,locked,bindings):
    return approved_changes(report,proposals(report,result),selected,cues,locked,bindings)


def undo_changes(before, after, current, changes, locked_before, locked_now, bindings_after, bindings_now):
    if after != current or set(locked_before)!=set(locked_now) or bindings_after!=bindings_now:
        raise ValueError('Dữ liệu đã thay đổi; không thể hoàn tác an toàn.')
    return [(i,before['rows'][i]['label']) for i,_ in changes]
