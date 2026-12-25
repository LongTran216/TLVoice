"""Opt-in, read-only AV review of the current subtitle timeline."""
from .media_integrity import source_signature
from .visual_speaker_fusion import fuse


def snapshot_report(cues, locked, signature):
    from .speaker_report import build_report
    report = build_report(cues, locked)
    report['source'] = list(signature)
    return report


def _eligible_windows(report, *, index=None):
    # Only complete, unambiguous 1.6s windows; never merge adjacent cues.
    rows = sorted(report['rows'], key=lambda r: (r['start_ms'], r['end_ms']))
    result = []
    previous_end = -1
    for i, r in enumerate(rows):
        a, b = r['start_ms'], r['end_ms']
        overlaps = previous_end > a or (i+1 < len(rows) and rows[i+1]['start_ms'] < b)
        previous_end = max(previous_end,b)
        if r['locked'] or b-a < 1600 or overlaps:
            continue
        lo = a + (b-a-1600)//2
        result.append((lo, lo+1600, r.get("label", "")))
        if index is not None:
            index[lo,lo+1600]=r
    return result


def review_intervals(report):
    return [(a,b) for a,b,_ in _eligible_windows(report)]


def balanced_intervals(report, limit=30):
    """Round-robin existing labels, with temporal spread within each label.

    Labels are not verified identities. Preserve unknown/blank as a group.
    Return chronological order for efficient decoding.
    """
    from collections import defaultdict, deque
    if type(limit) is not int or limit < 1:
        raise ValueError('Invalid window limit')
    groups = defaultdict(list)
    for a,b,label in _eligible_windows(report):
        groups[label].append((a,b))
    # Visit rare labels first when even one window per label exceeds budget.
    queues = []
    for label, windows in sorted(groups.items(), key=lambda kv: (len(kv[1]),kv[1][0][0])):
        # Breadth-first bisection: first midpoint, then both halves.
        ranges = deque([(0,len(windows))]); ordered = deque()
        while ranges:
            lo,hi = ranges.popleft()
            if lo >= hi: continue
            mid = (lo+hi-1)//2
            ordered.append(windows[mid])
            ranges.extend(((lo,mid),(mid+1,hi)))
        queues.append(ordered)
    active = deque(queues); result = []
    while active and len(result) < limit:
        q = active.popleft(); result.append(q.popleft())
        if q: active.append(q)
    return sorted(result)


def review_visual_project(source, signature, report, model, repo, weights, *, cancel=None, progress=None, previews=False, cache_path=None):
    from .resource_runtime import model_scope
    from .visual_active_speaker import LightASDCPU
    from .visual_speech_probe import run
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng kiểm chứng hình ảnh')
        if source_signature(source)!=signature: raise ValueError('Nguồn đã thay đổi')
    check()
    if report.get('source') != list(signature): raise ValueError('Nguồn báo cáo không khớp')
    intervals = review_intervals(report)
    if not intervals: raise ValueError('Không có câu độc lập đủ 1,6 giây để kiểm chứng.')
    selected = balanced_intervals(report)
    cache_key = None
    reused, reused_costs = {}, {}
    if cache_path is not None:
        from .visual_review_cache import runtime_key, plan_key, report_key, load, save
        try:
            runtime_id = runtime_key(signature, model, repo, weights, cancel)
            evidence_id = plan_key(runtime_id, selected)
            cache_key = report_key(evidence_id, report)
        except (OSError, ValueError): pass
        if cache_key:
            cached = load(cache_path, cache_key)
            rebound = False
            if cached is None:
                old = load(cache_path, evidence_id, evidence=True)
                if old is not None:
                    try:
                        cached = rebind_evidence(report, selected, old)
                        rebound = True
                    except (ValueError, KeyError, TypeError, AttributeError): pass
            if cached is not None:
                try:
                    profile_summary(report,cached)
                    if sorted((r['start_ms'],r['end_ms']) for r in cached['results']) != selected: raise ValueError('Invalid cache coverage')
                    if not isinstance(cached['coverage'],dict) or not isinstance(cached['sampling'],dict): raise ValueError('Invalid cache summary')
                except (ValueError, KeyError, TypeError): cached = None
            if cached is not None:
                check()
                cached['cache_status']='rebound' if rebound else 'hit'
                if rebound: save(cache_path,cache_key,cached)
                cached['execution'] = dict(reused_windows=len(selected), new_windows=0, new_asd_calls=0)
                return cached
            old = load(cache_path, runtime_id, runtime=True)
            if old is not None:
                reused, reused_costs = reusable_windows(report, selected, old)
    missing = [w for w in selected if w not in reused]
    remaining = 24 - sum(c['calls'] for c in reused_costs.values())
    if missing and remaining == 0:
        # Leave a real opportunity to inspect new regions.
        reused, reused_costs, missing, remaining = {}, {}, selected, 24
    if progress: progress(0,0,'Quét vùng còn thiếu (thử nghiệm)' if missing else 'Tái liên kết bằng chứng đã lưu')
    visual = dict(schema=4, source=list(signature), cancelled=False, bursts=[])
    if missing:
        with model_scope(release_tts=True,cancel=cancel,task='visual_speaker_review'):
            check()
            asd = LightASDCPU(repo, weights)
            visual = run(source,model,missing,motion=True,step_ms=40,limit=1200,asd=asd,asd_limit=remaining,cancel=cancel.is_set if cancel is not None else None)
            check()
            if visual.get('cancelled'): raise InterruptedError('Đã dừng kiểm chứng hình ảnh')
            result = fuse(report,visual)
            if previews:
                from .visual_character_preview import candidates, thumbnails
                result["previews"] = thumbnails(source,candidates(result,visual),cancel=cancel.is_set if cancel is not None else None)
    else:
        result = fuse(report,visual)
    check()
    fresh_costs = window_costs(visual)
    if sum(c['calls'] for c in fresh_costs.values()) > remaining:
        raise ValueError('ASD budget exceeded')
    result['results'] = sorted([*result['results'], *reused.values()], key=lambda r:r['start_ms'])
    costs = {**reused_costs, **fresh_costs}
    result['window_costs'] = [dict(start_ms=a,end_ms=b,**c) for (a,b),c in sorted(costs.items())]
    combined = {'bursts':[dict(start_ms=a,end_ms=b,asd=c) for (a,b),c in sorted(costs.items())]}
    result['sampling'] = sampling_summary(report, selected, combined)
    result['scored_windows'] = [[a,b] for (a,b),c in sorted(costs.items()) if c['status']=='experimental_scores']
    result = rebind_evidence(report, selected, result)
    result['execution'] = dict(reused_windows=len(reused),new_windows=len(missing),new_asd_calls=sum(c['calls'] for c in fresh_costs.values()))
    if cache_key is not None:
        result['evidence_key'] = evidence_id
        result['runtime_key'] = runtime_id
        try: unchanged = runtime_key(signature, model, repo, weights, cancel)==runtime_id
        except (OSError, ValueError): unchanged=False
        check()
        result['cache_status']='saved' if unchanged and save(cache_path,cache_key,result) else 'not_saved'
    return result


def sampling_summary(report, selected, visual):
    from collections import Counter
    eligible = _eligible_windows(report)
    chosen = set(selected)
    labels = {(a,b): label for a,b,label in eligible}
    planned = Counter(labels[w] for w in chosen if w in labels)
    totals = Counter(label for _,_,label in eligible)
    scored = Counter(); calls = 0; deferred = 0; skipped = 0
    for burst in visual['bursts']:
        asd = burst.get('asd', {})
        calls += asd.get('calls',0)
        status = asd.get('status')
        if status == 'budget_deferred': deferred += 1
        if status == 'incomplete_visual_competitors': skipped += 1
        window = (burst['start_ms'],burst['end_ms'])
        if status == 'experimental_scores' and window in labels:
            scored[labels[window]] += 1
    return dict(policy='label_balanced', selected_windows=len(chosen), asd_calls=calls,
                budget_deferred=deferred, incomplete_skipped=skipped,
                labels={label:dict(eligible=n, selected=planned[label], scored=scored[label])
                        for label,n in totals.items()})


def profile_summary(report, result):
    """Aggregate diagnostic coverage by existing label, not inferred identity."""
    if report.get('source') != result.get('source'):
        raise ValueError('Nguồn báo cáo không khớp')
    rows = {r['row']: r for r in report['rows']}
    profiles = {}
    for r in rows.values():
        label = r['label']
        p = profiles.setdefault(label, dict(label=label, total=0, locked=0, reviewed=0, linked=0, no_face=0, uncertain=0, rows=[]))
        p['total'] += 1; p['locked'] += int(r['locked'])
    seen = set()
    for item in result['results']:
        i = item.get('row')
        if i is None: continue
        r = rows.get(i)
        if r is None or i in seen or item.get('audio_label') != r['label'] or not r['start_ms'] <= item['start_ms'] < item['end_ms'] <= r['end_ms']:
            raise ValueError('Bằng chứng không khớp câu thoại')
        seen.add(i)
        p = profiles[r['label']]; p['reviewed'] += 1; p['rows'].append(i)
        key = {'experimental_association':'linked','no_visible_face_audio_retained':'no_face'}.get(item['status'],'uncertain')
        p[key] += 1
    return sorted(profiles.values(), key=lambda p: (-p['uncertain'], -p['total'], p['label']))


def valid_model_paths(paths):
    from pathlib import Path
    if len(paths) != 3 or not all(isinstance(p,str) and p.strip() for p in paths): return False
    model, repo, weights = map(Path, paths)
    return (model.is_file() and model.suffix.lower()=='.onnx' and repo.is_dir()
            and weights.is_file() and weights.suffix.lower() in ('.model','.pt','.pth'))


def rebind_evidence(report, selected, old):
    """Validate complete plan coverage and recompute current cue attribution.

    Never reuse old row IDs or labels, including after partial diagnostic assembly.
    """
    from collections import Counter
    from copy import deepcopy
    if old.get('source') != report.get('source'):
        raise ValueError('Source mismatch')
    result = deepcopy(old)
    if [(r['start_ms'],r['end_ms']) for r in result['results']] != selected:
        raise ValueError('Plan mismatch')
    owners={}
    eligible = _eligible_windows(report,index=owners)
    labels = {(a,b):label for a,b,label in eligible}
    scored = [tuple(w) for w in result['scored_windows']]
    if len(set(scored)) != len(scored) or not set(scored) <= set(selected):
        raise ValueError('Invalid score coverage')
    counts = Counter()
    for item in result['results']:
        a,b = item['start_ms'],item['end_ms']
        r = owners.get((a,b))
        if r is None:
            raise ValueError('Invalid cue attribution')
        if r['locked'] or not r['start_ms']<=a<b<=r['end_ms'] or item['status']=='ambiguous_audio_window':
            raise ValueError('Invalid cue')
        item.update(row=r['row'],audio_label=r['label'],locked=r['locked'])
        counts[item['status']]+=1
    totals=Counter(label for _,_,label in eligible)
    planned=Counter(labels[w] for w in selected)
    scored_labels=Counter(labels[w] for w in scored)
    result['sampling']['labels']={label:dict(eligible=n,selected=planned[label],scored=scored_labels[label]) for label,n in totals.items()}
    result['counts']=dict(counts)
    result['coverage']=dict(total_cues=len(report['rows']),eligible_windows=len(eligible),reviewed_windows=len(selected))
    profile_summary(report,result)
    return result


def window_costs(visual):
    """Keep bounded per-window admission accounting; never persist frames or logits."""
    result = {}
    for burst in visual['bursts']:
        w = (burst['start_ms'], burst['end_ms'])
        asd = burst.get('asd', {})
        n = asd.get('calls', 0)
        if type(n) is not int or not 0 <= n <= 8 or w in result:
            raise ValueError('Invalid ASD window accounting')
        result[w] = dict(status=asd.get('status','insufficient_evidence'), calls=n)
    if sum(c['calls'] for c in result.values()) > 24:
        raise ValueError('Invalid ASD budget')
    return result


def reusable_windows(report, selected, old):
    """Reuse only complete local diagnostics. Charge cached calls to the logical budget.

    Deferred, ambiguous-input and failed windows are eligible for a new attempt.
    Tracklet IDs remain local to each window, never cross-scene identity.
    """
    from copy import deepcopy
    try:
        if old['source'] != report['source']: return {}, {}
        records = old['window_costs']
        costs = {(c['start_ms'],c['end_ms']):dict(status=c['status'],calls=c['calls']) for c in records}
        items = {(r['start_ms'],r['end_ms']):r for r in old['results']}
        if len(costs)!=len(records) or len(items)!=len(old['results']) or costs.keys()!=items.keys(): return {}, {}
        if any(type(c['calls']) is not int or not 0<=c['calls']<=8 for c in costs.values()): return {}, {}
        if sum(c['calls'] for c in costs.values())>24: return {}, {}
        chosen, charges = {}, {}
        for w in selected:
            if w not in costs: continue
            c, r = costs[w], items[w]
            if ((r['status'] in ('experimental_association','ambiguous_visual_evidence') and c['status']=='experimental_scores' and c['calls']>0)
                or (r['status']=='no_visible_face_audio_retained' and c['status']=='insufficient_evidence' and c['calls']==0)):
                chosen[w]=deepcopy(r); charges[w]=c
        return chosen, charges
    except (KeyError,TypeError,ValueError,AttributeError):
        return {}, {}
