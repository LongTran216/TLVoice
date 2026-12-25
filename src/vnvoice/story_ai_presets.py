"""Explicit request budgets, not promises of model accuracy."""
PRESETS = {'fast': (4, 6), 'balanced': (40, 12), 'deep': (100, 12), 'full': (2000, 12)}


def review_summary(stats):
    quality=stats.get("quality_control", {})
    detail=(f" · Chưa rõ vai: {quality['unresolved_before']} → {quality['unresolved_after']}" if "unresolved_before" in quality and "unresolved_after" in quality else "")
    detail+=f" · {stats['context_recovered_groups']} nhóm phục hồi ngữ cảnh" if stats.get("context_recovered_groups") else ""
    detail+=f" · {stats['targets_skipped_no_ownership']} câu thiếu bằng chứng" if stats.get("targets_skipped_no_ownership") else ""
    if stats.get('outcome_schema'):
        detail+=f" · {stats['outcome_label']} · phạm vi {stats['scope_targets']} câu · còn {stats['remaining_targets']} câu chưa xử lý · {stats['needs_review_targets']} câu cần duyệt"
        if stats.get('oversize_targets'):detail+=f" · {stats['oversize_targets']} câu quá dài"
        if stats.get('service_deferred_targets'):detail+=f" · {stats['service_deferred_targets']} câu chờ AI"
    return (f"Đã xử lý {stats.get('completed_targets', stats.get('submitted', 0))} câu / kế hoạch {stats.get('planned_targets', stats.get('eligible', 0))} · "
            f"{stats.get('verified_agreements', 0)} đồng thuận AI (chưa xác nhận) · "
            f"{stats.get('accepted', 0)} đề xuất đổi vai · "
            f"{stats.get('calls', 0)} lượt mới · " +
            (f"ngân sách tự động {stats['adaptive_call_budget']} lượt · " if 'adaptive_call_budget' in stats else '') +
            (f"{stats['priority_unresolved_planned']} câu chưa rõ vai trong ngân sách · " if 'priority_unresolved_planned' in stats else '') +
            (f"{stats['verification_skipped_empty_reader']} lượt đối chứng không cần thiết đã bỏ qua · " if stats.get('verification_skipped_empty_reader') else '') +
            f"{stats.get('cached_calls', 0)} lượt khôi phục · "
            f"còn {stats.get('remaining_groups', 0)} nhóm · "
            f"{stats.get('anonymous_accepted', 0)} vai tạm · {stats.get('overflow_unprocessed_targets', 0)} câu vượt context · {stats.get('semantic_hypotheses_saved', 0)} giả thuyết lưu · {stats.get('semantic_memory_groups', 0)} nhóm dùng bộ nhớ AI" + detail)


def adaptive_budget(groups, unresolved_groups):
    """Two calls per group; balanced cap grows with unresolved workload."""
    groups=max(0,int(groups))
    unresolved_groups=max(0,min(groups,int(unresolved_groups)))
    return min(2*groups, max(40,min(100,2*unresolved_groups)))
