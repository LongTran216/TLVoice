"""Read-only final recognition evidence and next-action routing.

Counts describe suspect geometry, not confirmed errors nor word accuracy.
No inference, model load, subtitle mutation or automatic retry is performed.
"""
from .interval_geometry import subtract
from .recovery_convergence import intervals as cue_intervals, residual_plan, sample_bounds, reconcile_independent

RATE=16000
LIMIT=256

def mapping(v):
    return v if isinstance(v,dict) else {}

def positive(v):
    return type(v) is int and v>0

def final_quality(cues, coverage):
    c=mapping(coverage); p=mapping(c.get('recognition_performance'))
    a=mapping(c.get('recall_audit')); g=mapping(p.get('gap_recovery'))
    if isinstance(a.get('independent_pending_windows'),list):
        a=dict(a)
        reconcile_independent(a,cues,cues=True)
    t=mapping(c.get('timecode_intelligence')); f=mapping(t.get('final_timing_audit'))
    # Recompute from final displayed cue geometry, not pre-alignment rows.
    # Hybrid OCR may cover a gap visually, not prove its spoken text.
    from .cue_timing_evidence import map_profile,audit_cue_activity,current_boundary_targets
    map_state,spans,total,map_scope=map_profile(c)
    residual=subtract(spans,cue_intervals(cues,cues=True),1) if map_state=='available' else []
    gaps=[(x,y) for x,y in residual if y-x>=3200]
    shorts=[(x,y) for x,y in residual if 1280<=y-x<3200]
    micro=[(x,y) for x,y in residual if y-x<1280]
    cue_activity=audit_cue_activity(cues,spans,total,map_scope)
    boundary_state,boundary_rows,boundary_truncated=current_boundary_targets(cues,f,total)
    def regions(items):
        return dict(count=len(items),samples=sum(y-x for x,y in items),
                    regions_samples=[list(r) for r in items[:LIMIT]],truncated=len(items)>LIMIT)
    reasons=[]; actions=[]
    def route(reason, action):
        if reason not in reasons: reasons.append(reason)
        if action not in actions: actions.append(action)
    if map_state != 'available': route('speech_map_unverified','review_speech_map')
    if gaps: route('final_uncovered','recover_missing_regions')
    if shorts: route('short_speech_residual','listen_short_regions')
    if micro: route('micro_speech_residual','review_timecode')
    if positive(g.get('digital_silence_skipped')) or positive(g.get('digital_silent_rows_rejected')) or a.get('digital_silence_skipped') or positive(mapping(a.get('acoustic_view_routing')).get('silent_rows_rejected')) or positive(a.get('independent_pcm_zero_skipped')) or positive(a.get('independent_silent_views_rejected')) or positive(a.get('ctc_pcm_zero_rejected')):
        route('vad_pcm_conflict','review_acoustic_evidence')
    if cue_activity['no_activity'] or cue_activity['low_activity']:
        route('cue_acoustic_review','review_original_audio')
    if cue_activity['invalid'] or boundary_state in ('stale','invalid'):
        route('timing_unverified','review_timecode')
    if boundary_state not in ('stale','invalid') and any(positive(f.get(k)) for k in ('onset_candidates','tail_candidates','unresolved_onset_count','unresolved_tail_count')):
        route('timing_candidates','review_timecode')
    if f.get('status') in ('partial','unavailable') or t.get('ctc_status') not in (None,'not_needed','completed'):
        route('timing_unverified','review_timecode')
    convergence=mapping(a.get('convergence'))
    plan=residual_plan(residual,a)
    action_samples=plan['action_samples']
    if positive(action_samples.get('inspect_source')): route('vad_pcm_conflict','review_acoustic_evidence')
    if positive(action_samples.get('review_alignment')): route('timing_candidates','review_timecode')
    review_windows=a.get('independent_review_windows')
    review_windows=review_windows if isinstance(review_windows,(list,tuple)) else ()
    if any(isinstance(x,dict) and x.get('confirmation') for x in review_windows):
        route('lexical_review','review_original_audio')
    elif review_windows: route('partial_recovery','review_unresolved_regions')
    if positive(action_samples.get('continue_checkpoint')) or (convergence and positive(a.get('independent_budget_remaining'))):
        route('verification_pending','continue_verified_checkpoint')
    if positive(action_samples.get('review_residual')):
        route('partial_recovery','review_unresolved_regions')
    if any(positive(t.get(k)) for k in ('ctc_deferred','recovery_timing_unmatched')) or any(positive(a.get(k)) for k in (('ctc_budget_deferred','omission_budget_deferred','completeness_unverified') if convergence else ('deferred','independent_budget_deferred','ctc_budget_deferred','omission_budget_deferred','completeness_unverified'))):
        route('verification_pending','continue_verified_checkpoint')
    if a.get('possible_omissions') or a.get('uncertain_existing'): route('lexical_review','review_original_audio')
    review_targets=set()
    for key in ('independent_review_windows','possible_omissions','uncertain_existing','unresolved'):
        items=a.get(key) or ()
        if not isinstance(items,(list,tuple)):continue
        for item in items:
            if not isinstance(item,dict):continue
            bounds=sample_bounds(item.get('start'),item.get('end'))
            if bounds:review_targets.add(bounds)
    # Reserve slots for current positional timing/acoustic evidence before
    # chronologically filling with legacy recall targets. Keep global counts.
    typed={}
    for r in cue_activity['targets']+boundary_rows:
        pair=(r['start_sample'],r['end_sample'])
        typed.setdefault(pair,set()).add(r['reason'])
    # Preserve exact actionable residual partitions from the convergence
    # planner. They may be smaller than the original ASR window and must
    # never be padded back into that window for presentation.
    action_kinds={'inspect_source':'residual_pcm_conflict','continue_checkpoint':'residual_checkpoint',
                  'review_alignment':'residual_alignment','review_residual':'residual_partial'}
    for r in plan['intervals']:
        kind=action_kinds.get(r['action'])
        if kind:typed.setdefault((r['start_sample'],r['end_sample']),set()).add(kind)
    all_targets=review_targets|set(typed)
    prioritized=sorted(typed,key=lambda p:(all(k.startswith('residual_') for k in typed[p]),p))
    selected=(prioritized+sorted(review_targets-set(typed)))[:LIMIT]
    review_targets=sorted(selected)
    typed_targets=[dict(start_sample=x,end_sample=y,reasons=sorted(typed[(x,y)])) for x,y in review_targets if (x,y) in typed]
    truncated=len(all_targets)>LIMIT or cue_activity['targets_truncated'] or boundary_truncated or plan['intervals_truncated']
    # Windows may overlap existing cues. Do not subtract coverage from lexical evidence.
    if not actions: actions=['review_original_audio']
    # A conflict with the source should take precedence over another decode.
    # Keep other actions accessible; no implicit retry, mutation or grant.
    priority=('review_acoustic_evidence','review_speech_map','continue_verified_checkpoint',
              'review_timecode','recover_missing_regions','review_unresolved_regions',
              'listen_short_regions','review_original_audio')
    # When every remaining sample is explicitly routed to listening, another
    # identical recovery run is not the recommended next step. If any
    # uncovered sample is genuinely unclassified, retain the recovery option.
    if (residual and action_samples.get('review_residual',0)==sum(b-a for a,b in residual)):
        priority=tuple(x for x in priority if x!='recover_missing_regions')+('recover_missing_regions',)
    recommended=next(x for x in priority if x in actions)
    return dict(schema=3,map_state=map_state,map_scope=map_scope,cue_activity=cue_activity,boundary_evidence=boundary_state,uncovered=regions(gaps),short_residual=regions(shorts),
                micro_residual=regions(micro),all_residual=regions(residual),residual_plan=plan,
                reason_codes=reasons,next_actions=actions,recommended_action=recommended,
                review_targets={'count':len(all_targets),'count_exact':not (cue_activity['targets_truncated'] or boundary_truncated or plan['intervals_truncated']),'regions_samples':[list(x) for x in review_targets],'typed_regions':typed_targets,'truncated':truncated},
                independent_budget_remaining=a.get('independent_budget_remaining'),
                scope='VAD and timing geometry only; no reference transcript or verified word accuracy.')

def quality_issues(quality):
    """Vietnamese report-only guidance; row zero is not a subtitle index."""
    q=mapping(quality); reasons=q.get('reason_codes',[])
    result=[]
    for key,label in (('uncovered','vùng VAD chưa có phụ đề'),('short_residual','vùng VAD ngắn 80–199 ms cần nghe lại'),('micro_residual','vùng VAD dưới 80 ms cần kiểm tra biên')):
        count=mapping(q.get(key)).get('count',0)
        if positive(count): result.append((0,'warning',f'{count} {label}. Không phải số câu thiếu đã xác nhận.'))
    for reason,message in (
        ('speech_map_unverified','Bản đồ lời nói chưa có, trống hoặc không hợp lệ; kiểm tra nguồn, không kết luận đủ lời.'),
        ('vad_pcm_conflict','VAD và PCM mâu thuẫn; kiểm tra nguồn, không chèn chữ vào vùng PCM bằng 0.'),
        ('cue_acoustic_review','Có câu nằm ngoài hoặc ít giao với vùng VAD toàn nguồn; cần nghe, không kết luận nhận dạng sai.'),
        ('timing_candidates','Còn biên thời gian cần kiểm tra trên âm thanh gốc.'),
        ('timing_unverified','Căn chỉnh chưa xác minh hoặc không hỗ trợ ngôn ngữ hiện tại.'),
        ('lexical_review','Còn nội dung chưa đối chứng; nghe âm thanh gốc.'),
        ('partial_recovery','Đã phục hồi một phần; nghe các vùng còn lại trong báo cáo.'),
        ('verification_pending','Còn kiểm chứng bị hoãn hoặc chưa thực hiện; tiếp tục checkpoint hợp lệ nếu có.'),
    ):
        if reason in reasons: result.append((0,'warning',message))
    return result
