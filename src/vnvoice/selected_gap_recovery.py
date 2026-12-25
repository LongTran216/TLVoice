"""Run every explicitly selected dialogue target in small, bounded batches.

One decoded PCM, one exact checkpoint namespace, one Whisper lease. The
optional independent engine is called after Whisper, not once per batch.
A scheduled target is not proof of speech, a successful decode or coverage.
"""
from .recovery_policy import POLICIES, RecoveryLedger, DecodeBudget
from .speech_first import check

def selected_batches(regions, max_windows=8, max_ms=30000):
    batch=[]; ms=0
    for a,b in regions:
        if batch and (len(batch)>=max_windows or ms+b-a>max_ms):
            yield tuple(batch); batch=[]; ms=0
        batch.append((a,b)); ms+=b-a
    if batch: yield tuple(batch)


class SelectedGapReview(list):
    pass


def run_selected(model, stream, regions, language, opts, mode, *, checkpoint=None,
                 verifier='none', checkpoint_root=None, wav=None, release_model=None,
                 cancel=None, progress=None):
    from .gap_batch_asr import recognize_packed
    from .deep_gap_recovery import recover_residual, residual_windows
    from .independent_gap_review import independent_review
    from time import perf_counter
    started=perf_counter()
    policy=POLICIES[mode]
    batches=list(selected_batches(regions))
    result=SelectedGapReview()
    primary_keys=set()
    packed_reports=[]; deep_reports=[]; rescue_reports=[]; receipts=[]
    independent_calls=0; independent_seconds=0.
    key=lambda c:(c.start_ms,c.end_ms,c.text)
    for i, batch in enumerate(batches):
        check(cancel)
        ledger=RecoveryLedger(mode)
        def phase(offset, weight):
            def update(done,total,message):
                if progress:
                    frac=max(0.,min(1.,done/max(1,total)))
                    scale=85 if verifier!='none' and policy.independent else 100
                    progress(round(scale*(i+offset+weight*frac)/len(batches)),100,
                             f'Nhóm {i+1}/{len(batches)} · {message}')
            return update
        # Reserve the deeper inference budget for contiguous original audio.
        # Avoid re-decoding artificial concatenations with another filter.
        budget=ledger.stage(min(12,policy.calls),min(45,policy.seconds))
        primary=recognize_packed(model,stream,batch,language,opts,cancel,
                                 phase(0,.45 if policy.deep else 1),checkpoint,
                                 retry=False,budget=budget)
        ledger.commit('packed',budget)
        packed=getattr(primary,'packed_report',{})
        packed_reports.append(packed)
        primary_keys.update(map(key,primary))
        found=primary
        if policy.deep:
            budget=ledger.stage(policy.calls,policy.seconds)
            found=recover_residual(model,stream,batch,primary,language,opts,cancel,
                                   phase(.45,.55),checkpoint=checkpoint,mode=mode,budget=budget,preserve_target_boundaries=True)
            ledger.commit('deep',budget)
            deep_reports.append(getattr(found,'deep_report',{}))
        rescue_report={}
        if mode=='deep' and residual_windows(batch,found):
            from .acoustic_rescue import rescue
            # Independent engine (if configured) receives the remaining pool.
            acoustic_budget=ledger.stage(4 if verifier!='none' else 6, 12 if verifier!='none' else 20)
            extra,rescue_report=rescue(model,stream,batch,found,language,opts,acoustic_budget,cancel)
            ledger.commit('acoustic_rescue',acoustic_budget)
            rescue_reports.append(rescue_report)
            found.extend(extra)
        result.extend(found)
        receipts.append(dict(targets=list(batch),budget=ledger.report(),
                             packed=packed,deep=getattr(found,'deep_report',{}),acoustic_rescue=rescue_report))
        # Independent inference shares each batch's unused budget.
        spare=ledger.stage(32,120)
        independent_calls+=spare.call_limit
        independent_seconds+=spare.audio_limit
        phase(1,0)(1,1,'Đã xử lý nhóm · chưa xác nhận nội dung')
    # Keep precise per-batch reports; expose essential review metadata at the
    # top level to preserve all existing insertion/alternative safeguards.
    def totals(reports, keys):
        out={k:sum(r.get(k,0) for r in reports) for k in keys}
        for k in ('budget_denied','unresolved','decode_errors'):
            out[k]=sum(r.get(k,0) for r in reports if type(r.get(k,0)) is int)
        warnings=[str(r['warning']) for r in reports if r.get('warning')]
        if warnings: out['warning']='; '.join(dict.fromkeys(warnings))
        return out
    result.packed_report=totals(packed_reports,('calls','elapsed_seconds','remaining','deferred','pcm_zero_candidates_rejected','loop_candidates_deferred','ranked_packs','budget_split_packs'))
    for k in ('pcm_zero_candidate_windows','loop_candidate_windows'):
        result.packed_report[k]=[p for r in packed_reports for p in r.get(k,[])]
    if deep_reports:
        deep=totals(deep_reports,('calls','elapsed_seconds','checked','reused','deferred','remaining','raw_retry_calls','raw_retry_hits','raw_retry_recovered','raw_retry_deferred','alternate_deferred','pcm_zero_candidates_rejected','loop_candidates_deferred','single_context_hits','single_context_saved_ms','budget_split_groups'))
        for k in ('pcm_zero_candidate_windows','loop_candidate_windows','verified_strategy_candidates'):
            deep[k]=[p for r in deep_reports for p in r.get(k,[])]
        conflicts=[r['conflict_verification'] for r in deep_reports if isinstance(r.get('conflict_verification'),dict)]
        if conflicts:
            conflict=totals(conflicts,('checked','deferred','calls','verified','matched','cache_hits'))
            for k in ('replacement_proposals','examples'):
                conflict[k]=[p for r in conflicts for p in r.get(k,[])]
            actions={}
            for r in conflicts:
                for k,v in (r.get('review_actions') or {}).items(): actions[k]=actions.get(k,0)+v
            conflict['review_actions']=actions
            deep['conflict_verification']=conflict
        deep['content_overlap_audit']={'count':sum((r.get('content_overlap_audit') or {}).get('count',0) for r in deep_reports)}
        if all('coverage_gain_ms' in r for r in deep_reports):
            deep.update(totals(deep_reports,('coverage_gain_ms','primary_coverage_gain_ms','raw_coverage_gain_ms','final_uncovered_ms')))
        scopes={r.get('verified_strategy_scope') for r in deep_reports}
        if len(scopes)==1 and None not in scopes: deep['verified_strategy_scope']=scopes.pop()
        result.deep_report=deep
    result.acoustic_rescue_report=dict(coherent_views=sum(r.get('coherent_views',0) for r in rescue_reports),calls=sum(r['calls'] for r in rescue_reports),proposals=sum(r['proposals'] for r in rescue_reports),deferred=sum(r['deferred'] for r in rescue_reports),targets=[t for r in rescue_reports for t in r['targets']])
    if policy.independent and verifier!='none' and residual_windows(regions,result):
        check(cancel)
        if release_model: release_model()
        budget=DecodeBudget(independent_calls,independent_seconds)
        def verify_progress(done,total,message):
            if progress: progress(85+round(15*done/max(1,total)),100,message)
        verified=independent_review(stream,regions,result,language,verifier,cancel=cancel,
                                   progress=verify_progress,checkpoint_root=checkpoint_root,wav=wav,budget=budget)
        result[:]=verified; result.independent_report=verified.independent_report
    else:
        budget=DecodeBudget(0,0)
    # A new provisional cue can include a long exact-zero edge even with
    # valid native ASR timing. Tighten only source-proven outer padding; do
    # not modify candidates bound to conflict/strategy evidence receipts or
    # independent engine geometry. Keep all metadata tied to original keys.
    if mode=='deep' and verifier=='none' and result and hasattr(stream,'getnframes'):
        from .selected_timing import tighten_proposals, report_changes, evidence_bound_keys
        protected=evidence_bound_keys(result,getattr(result,'deep_report',{}))
        tightened,changes=tighten_proposals(stream,result,protected=protected,cancel=cancel)
        result[:]=tightened
        primary_keys={changes.get(k,k) for k in primary_keys}
        result.timing_padding_report=report_changes(changes)
    result.sort(key=key)
    remaining=residual_windows(regions,result,minimum=100)
    budgets=[r['budget'] for r in receipts]
    result.recovery_budget_report=dict(calls=sum(r['calls'] for r in budgets)+budget.calls,
        audio_seconds=sum(r['audio_seconds'] for r in budgets)+budget.seconds,
        call_limit=sum(r['call_limit'] for r in budgets),audio_limit=sum(r['audio_limit'] for r in budgets))
    result.selection_report=dict(batches=len(batches),scheduled=len(regions),
        remaining=len(remaining),remaining_ms=sum(b-a for a,b in remaining),
        remaining_windows=remaining,receipts=receipts)
    result.recovery_attempt_complete=False  # Manual run never records automatic stop proof.
    result.bulk_review_report=dict(mode=mode,decode_seconds=0,elapsed_seconds=perf_counter()-started,
        context_only_retry=policy.deep,review_keys=[key(c) for c in result if key(c) not in primary_keys])
    check(cancel)
    if progress: progress(100,100,'Đã xử lý các nhóm · chờ duyệt, vùng còn thiếu được giữ lại')
    return result
