"""Compact completion status and numeric-only diagnostics for ASR/Hybrid.

Reporting is observational: it must never change subtitles, inference or review
flags. Do not copy transcripts, audio paths or arbitrary engine messages.
"""
import math

_BEAMS = {str(i) for i in range(1, 21)}


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _number(value):
    if type(value) is int:
        return 0 <= value <= 2**63-1
    return type(value) is float and math.isfinite(value) and value >= 0


def _fields(data, names):
    data = _mapping(data)
    return {key: data[key] for key in names if _number(data.get(key))}


def _counts(data, names):
    data = _mapping(data)
    return {key + '_count': len(data[key]) for key in names
            if isinstance(data.get(key), (list, tuple))}


def recognition_diagnostics(coverage):
    """Allow-list metrics formerly shown in the completion banner."""
    coverage = _mapping(coverage)
    result = {}
    acoustic = _mapping(coverage.get('acoustic_intelligence'))
    metrics = _fields(acoustic, ('vad_rescue_calls', 'vad_zero_windows', 'vad_rescue_exact_hits', 'vad_rescue_exact_samples'))
    beams = _mapping(acoustic.get('beam_counts'))
    metrics['beam_counts'] = {str(k): v for k, v in beams.items()
                              if type(k) in (str, int) and (type(k) is str or 1 <= k <= 20) and str(k) in _BEAMS and type(v) is int and _number(v)}
    if acoustic: result['acoustic_intelligence'] = metrics
    gap = _mapping(coverage.get('gap_scan'))
    if gap:
        metrics = _fields(gap, ('new_spans', 'added_seconds','vad_calls_new','pcm_read_samples_new','local_quiet_deferred'))
        if gap.get('status') in ('failed', 'completed', 'skipped'):
            metrics['status'] = gap['status']
        result['gap_scan'] = metrics
    audit = _mapping(coverage.get('recall_audit'))
    if audit:
        metrics = _fields(audit, ('recovered', 'omission_recovered', 'decode_calls', 'call_limit', 'whisper_inference_seconds', 'completeness_planned', 'completeness_checked', 'completeness_unverified', 'completeness_same_text_unconfirmed', 'completeness_deferred', 'contextual_content_reused', 'contextual_review_reused', 'contextual_insertion_routed', 'contextual_conflict_routed', 'gap_timing_conflicts', 'contextual_timing_conflicts', 'omission_timing_conflicts', 'exact_input_hits', 'exact_input_saved_seconds', 'short_context_cores', 'short_context_windows', 'short_context_checked', 'short_context_recovered', 'short_context_deferred', 'native_insertion_confirmed', 'native_insertion_review_only', 'omission_native_review_only', 'omission_preflight_skipped_confirmations', 'omission_preflight_avoided_audio_seconds', 'context_native_candidates', 'context_native_recovered', 'context_native_unconfirmed', 'context_boundary_checked', 'context_boundary_conflicts', 'context_boundary_skipped_confirmations', 'context_boundary_avoided_audio_seconds', 'independent_pcm_zero_skipped', 'independent_silent_views_rejected','independent_covered_retired','independent_budget_remaining','ctc_zero_target_avoided','pcm_confirmation_skipped','pcm_confirmation_avoided_seconds','independent_invalid_word_views','independent_accepted_geometry_samples'))
        outcomes=_fields(audit.get('independent_route_outcomes'),('inspect_source','budget_deferred','accepted','alignment_review','empty_no_gain','content_review'))
        if outcomes:metrics['independent_route_outcomes']=outcomes
        delta = _fields(audit.get('coverage_delta'), ('before_samples', 'after_samples', 'before_regions', 'after_regions', 'sample_rate'))
        if delta: metrics['coverage_delta'] = delta
        metrics.update(_counts(audit, ('unresolved', 'uncertain_existing', 'possible_omissions', 'skipped_no_vad', 'deferred_short_vad', 'predicted_budget_denials', 'timing_review_candidates', 'short_context_residual_vad','independent_review_windows')))
        routing = _fields(audit.get('acoustic_view_routing'), ('regions','filter_not_indicated','filter_computations','filter_rejected','first_band','first_raw','gain_applied','confirm_raw','confirm_band','same_pcm_distinct_beam','stale_weak_checkpoint_rejected','weak_checkpoint_not_saved','silent_rows_rejected'))
        if routing: metrics['acoustic_view_routing']=routing
        convergence=_mapping(audit.get('convergence'))
        if convergence:
            metrics['convergence']={
                'initial_samples':_mapping(convergence.get('initial')).get('samples'),
                'final_samples':_mapping(convergence.get('final')).get('samples'),
                'interval_count':convergence.get('interval_count'),
                'action_samples':_fields(convergence.get('action_samples'),('inspect_source','observe_boundary','continue_checkpoint','review_alignment','review_residual','review_original_audio'))}
        result['recall_audit'] = metrics
    perf = _mapping(coverage.get('recognition_performance'))
    if perf:
        metrics = _fields(perf, ('whisper_calls', 'whisper_inference_seconds', 'whisper_model_loads'))
        for name, keys in (('retry_selection', ('calls', 'eligible', 'accepted', 'deferred', 'planning_samples_limit', 'shared_budget_deferred', 'budget_denied', 'decoded_samples')),
                           ('optional_inference', ('calls', 'elapsed_seconds', 'denied')),
                           ('gap_recovery', ('planned','checked','new_candidates','accepted','deferred','unresolved','calls','pass_hits','saved_audio_seconds','tight_retry_queued','tight_retry_checked','tight_retry_accepted','tight_retry_deferred','tight_retry_blocked_hits','checkpoint_hit','digital_silence_skipped','digital_silent_rows_rejected')),
                           ('gap_verifier', ('calls','accepted','budget_denied','unresolved','cache_hits','oversized_deferred'))):
            sub = _fields(perf.get(name), keys)
            status = _mapping(perf.get(name)).get('status')
            if name in ('gap_recovery','gap_verifier') and status in ('checked','partial','disabled','unavailable'):
                sub['status']=status
            if sub: metrics[name] = sub
        cache=_mapping(perf.get('automatic_gap_vad_cache'))
        if cache:
            metrics['automatic_gap_vad_cache']=_fields(cache,('avoided_vad_calls','avoided_pcm_samples'))
            if cache.get('status') in ('hit','miss','bypass'):metrics['automatic_gap_vad_cache']['status']=cache['status']
        result['recognition_performance'] = metrics
    boundary = _mapping(_mapping(coverage.get('timecode_intelligence')).get('speech_boundary_precision'))
    if boundary:
        result['speech_boundary_precision'] = _fields(boundary, ('onset_adjusted', 'long_onset_adjusted', 'long_onset_trim_ms', 'head_extended', 'head_extension_ms', 'source_supported_head', 'source_supported_tail', 'tail_extended', 'tail_extension_ms', 'unresolved_tail_count', 'unresolved_onset_count'))
    final = _mapping(_mapping(coverage.get('timecode_intelligence')).get('final_timing_audit'))
    if final:
        result['final_timing_audit'] = _fields(final, ('rows', 'onset_candidates', 'tail_candidates', 'digital_tail_candidates', 'unresolved_onset_count', 'unresolved_tail_count', 'checked_rows', 'skipped_empty', 'skipped_invalid', 'skipped_overlap', 'skipped_karaoke', 'incomplete_reads', 'vad_available'))
        if final.get('status') in ('completed', 'partial', 'unavailable'):
            result['final_timing_audit']['status'] = final['status']
    unified = _mapping(coverage.get('unified_verification'))
    if unified:
        metrics = _fields(unified, ('reserved_regions', 'ctc_calls', 'ctc_cache_hits'))
        stages = _mapping(unified.get('stages'))
        if stages:
            counts = [_mapping(v).get('deferred') for v in stages.values()]
            metrics['deferred'] = sum(v for v in counts if type(v) is int and _number(v))
        result['unified_verification'] = metrics
    return result


def completion_text(cue_count, review_count, diagnostics):
    text = f'Đã nhận dạng {cue_count} câu thoại'
    if review_count:
        text += f' · {review_count} dòng cần kiểm tra'
    # Row-level review does not measure recall. Keep a short reminder when
    # separate coverage diagnostics exist, even if no rows were flagged.
    perf = _mapping(_mapping(diagnostics).get('recognition_performance'))
    gap = _mapping(perf.get('gap_recovery'))
    verifier = _mapping(perf.get('gap_verifier'))
    audit = _mapping(_mapping(diagnostics).get('recall_audit'))
    if _mapping(perf.get('retry_selection')).get('deferred') or gap.get('deferred') or gap.get('unresolved') or verifier.get('budget_denied') or verifier.get('unresolved') or verifier.get('status') == 'unavailable' or audit.get('possible_omissions_count') or (audit.get('short_context_cores') and audit.get('unresolved_count')):
        text += ' · Còn vùng chưa xác minh'
    if diagnostics:
        text += ' · Xem báo cáo'
    return text + '.'


def diagnostic_issues(diagnostics):
    """Report-only flags, never assign synthetic issues to subtitle rows."""
    audit = _mapping(diagnostics.get('recall_audit'))
    issues = []
    perf = _mapping(diagnostics.get('recognition_performance'))
    gap = _mapping(perf.get('gap_recovery'))
    verifier = _mapping(perf.get('gap_verifier'))
    retry = _mapping(perf.get('retry_selection'))
    if retry.get('deferred'):
        issues.append((0,'warning',f"{retry['deferred']} câu nghi vấn chưa được nhận dạng lại."))
    for key, label in (('deferred','vùng phục hồi bị hoãn'),('unresolved','vùng phục hồi chưa đủ bằng chứng')):
        if gap.get(key):
            issues.append((0,'warning',f'{gap[key]} {label}.'))
    if verifier.get('budget_denied') or verifier.get('unresolved') or verifier.get('status') == 'unavailable':
        issues.append((0,'warning','Đối chứng độc lập chưa hoàn tất hoặc không khả dụng.'))
    unresolved = audit.get('unresolved_count', 0) + audit.get('uncertain_existing_count', 0)
    if unresolved:
        issues.append((0, 'warning', f'{unresolved} vùng đối chứng chưa thống nhất.'))
    if audit.get('possible_omissions_count'):
        issues.append((0, 'warning', f"{audit['possible_omissions_count']} câu nghi thiếu từ."))
    if audit.get('native_insertion_review_only'):
        issues.append((0, 'warning', f"{audit['native_insertion_review_only']} đề xuất thêm từ chưa có vị trí âm thanh đáng tin cậy; không tự chèn."))
    if audit.get('timing_review_candidates_count'):
        issues.append((0, 'warning', f"{audit['timing_review_candidates_count']} câu có bằng chứng nhận dạng khớp nội dung nhưng lệch timecode; kiểm tra sau căn chỉnh."))
    if audit.get('skipped_no_vad_count'):
        issues.append((0, 'info', f"{audit['skipped_no_vad_count']} khoảng không có bằng chứng VAD, chưa kiểm chứng."))
    if audit.get('short_context_deferred'):
        issues.append((0,'info',f"{audit['short_context_deferred']} vùng thoại ngắn chưa thống nhất · mở Hoàn thiện phụ đề để nghe đối chiếu."))
    if audit.get('deferred_short_vad_count'):
        issues.append((0, 'info', f"{audit['deferred_short_vad_count']} vùng VAD quá ngắn, chưa kiểm chứng."))
    timing = _mapping(diagnostics.get('speech_boundary_precision'))
    final = _mapping(diagnostics.get('final_timing_audit'))
    if final.get('status') == 'unavailable':
        issues.append((0, 'warning', 'Không thể kiểm tra lại biên lời thoại sau căn chỉnh cuối.'))
        final = {}
    if final:
        if final.get('status') == 'partial':
            issues.append((0, 'warning', 'Kiểm chứng biên cuối chưa bao phủ toàn bộ câu thoại.'))
        for key, message in (('skipped_invalid', 'câu có timecode ngoài phạm vi PCM hoặc không hợp lệ'), ('skipped_overlap', 'câu chồng lấn cần kiểm tra'), ('skipped_karaoke', 'câu Karaoke được bảo toàn, chưa kiểm chứng biên'), ('incomplete_reads', 'lượt đọc PCM không đầy đủ')):
            if final.get(key):
                issues.append((0, 'warning', f"{final[key]} {message}."))
        if final.get('vad_available') == 0 and final.get('rows', 0):
            issues.append((0, 'warning', 'Không có bản đồ VAD; chưa đủ bằng chứng kiểm chứng đuôi lời thoại.'))
        pending = final.get('onset_candidates', 0) + final.get('unresolved_onset_count', 0)
        if pending:
            issues.append((0, 'warning', f'{pending} biên đầu còn nghi vấn sau căn chỉnh cuối.'))
        pending = final.get('tail_candidates', 0) + final.get('unresolved_tail_count', 0)
        if pending:
            issues.append((0, 'warning', f'{pending} biên cuối còn nghi vấn sau căn chỉnh cuối.'))
    if (not final or final.get('status') == 'partial') and timing.get('unresolved_onset_count'):
        issues.append((0, 'warning', f"{timing['unresolved_onset_count']} đầu câu còn nghi vấn ở bước PCM; kiểm tra kết quả căn chỉnh."))
    if (not final or final.get('status') == 'partial') and timing.get('unresolved_tail_count'):
        issues.append((0, 'warning', f"{timing['unresolved_tail_count']} đuôi lời thoại chưa đủ bằng chứng timecode; cần đối chứng."))
    if timing.get('tail_extended'):
        issues.append((0, 'info', f"{timing['tail_extended']} biên cuối ước lượng từ PCM và VAD, chưa xác minh từng từ."))
    if _mapping(diagnostics.get('gap_scan')).get('status') == 'failed':
        issues.append((0, 'warning', 'Quét bù VAD chưa hoàn tất.'))
    return issues
