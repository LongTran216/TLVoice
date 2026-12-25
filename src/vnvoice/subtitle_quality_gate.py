"""Conservative technical acceptance; never certify transcription accuracy."""
def evaluate(status, plan, evidence, audit, timing, hints, word_report, matched_cues, total, mixed=None):
    issues=[]
    def add(action, message): issues.append((action,message))
    if mixed is not None:
        key, reason = mixed_resolution(mixed)
        add(key, reason)
    valid_total = type(total) is int and total > 0
    if not valid_total: add('recover','Chưa có phụ đề hợp lệ')
    if status.get('gaps') is None: add('recover','Chưa có bản đồ lời nói hợp lệ')
    elif status['gaps']: add('recover',f"{len(status['gaps'])} vùng nghi thiếu")
    elif type(status.get('total_ms')) is not int or status['total_ms'] <= 0:
        add('audit','Bản đồ chưa có bằng chứng lời nói hợp lệ')
    elif status.get('missing_ms', 0) != 0:
        add('recover','Báo cáo độ bao phủ còn thời lượng chưa xác minh')
    if status.get('speech_map_scope') in ('partial','unknown') and status.get('gaps') is not None:
        add('scan_full','Bản đồ chỉ quét vùng thiếu hoặc chưa rõ phạm vi; chưa đủ đối chứng toàn nguồn')
    if status.get('short_missing_ms',0):
        add('residual','Còn vùng dưới ngưỡng phục hồi tự động; nghe kiểm tra biên')
    guidance=status.get('recognition_guidance') or {}
    if 'cue_acoustic_review' in guidance.get('reasons',()) or any(status.get('cue_activity',{}).get(k) for k in ('no_activity','low_activity')):
        add('residual','Có câu ít hoặc không giao vùng VAD toàn nguồn; nghe đối chiếu')
    if audit.get('error_count') or audit.get('warning_count'):
        add('audit','Còn lỗi hoặc cảnh báo cấu trúc')
    if 'cue_count' in audit and (type(audit['cue_count']) is not int or audit['cue_count'] != total):
        add('audit','Báo cáo cấu trúc không khớp số câu hiện tại')
    if any(r in ('acoustic_conflict','low_vad_support') for r in plan.get('routed',{}).values()):
        add('residual','Có câu được chuyển sang nghe đối chiếu PCM/VAD, chưa xác nhận nội dung')
    if plan.get('timing'): add('timing','Còn câu cần kiểm tra timecode')
    if not timing: add('timing','Thiếu bằng chứng timecode hiện tại')
    elif any(timing.get(k) for k in ('proposed','no_evidence','ambiguous','conflict','protected')):
        add('timing','Timecode còn đề xuất hoặc chưa xác minh')
    elif type(timing.get('unchanged')) is not int or timing['unchanged'] != total:
        add('timing','Bằng chứng timecode không bao phủ đúng toàn bộ số câu')
    if plan.get('eligible') or plan.get('regions'): add('deep','Còn câu chưa tới lượt kiểm chứng')
    if (not valid_total or len(evidence) != total or
            any(type(i) is not int or not 0 <= i < total or kind != 'match'
                for i, kind in evidence.items()) or plan.get('protected')):
        add('audit','Chưa có đối chứng trùng chữ cho đúng từng dòng phụ đề')
    if hints: add('audit','Còn cảnh báo nội dung')
    if (not valid_total or word_report is None or type(matched_cues) is not int or matched_cues != total
            or type(word_report.get('total')) is not int or word_report['total'] < total):
        add('timing','Thiếu đối chiếu từ/VAD cho toàn bộ câu')
    elif any(type(word_report.get(k, 0)) is not int or word_report.get(k, 0) != 0
             for k in ('unsupported','partial','invalid')):
        add('timing','Còn token thiếu bằng chứng âm học hoặc báo cáo không hợp lệ')
    return {'ready':bool(valid_total and not issues),'issues':issues,
            'message':'Đủ điều kiện kỹ thuật theo bằng chứng hiện có; vẫn cần nghe đối chiếu.' if valid_total and not issues else f'Chưa đủ điều kiện kỹ thuật · {len(issues)} nhóm vấn đề.'}

def recommend(gate, actions, fallback):
    keys={a[0] for a in actions}
    for key,reason in gate['issues']:
        if key in keys: return key,reason
    return fallback


def mixed_resolution(mixed):
    """A finished empty session must not recommend an identical collection."""
    groups = getattr(mixed, 'groups', {})
    batches = getattr(mixed, 'recovery_batches', ())
    cursor = getattr(mixed, 'recovery_cursor', 0)
    retry = getattr(mixed, 'recovery_retry_start', None)
    if (set(groups) != {'addition', 'content', 'timing'}
            or cursor < len(batches) or (batches and retry is None)):
        return 'mixed_continue', 'Còn nhóm hoặc lượt phục hồi chưa thu thập'
    if mixed.proposals():
        return 'mixed_review', 'Đã thu thập đủ nhóm; duyệt đề xuất trước khi nhận dạng lại'
    return 'mixed_cancel', 'Đã hết lượt, không có đề xuất; kết thúc phiên và nghe đối chiếu'


def resolution(gate, actions, fallback, status, timing, plan, word_report):
    """Choose one explicit next action; no hidden inference or automatic export."""
    keys = {a[0] for a in actions}
    issues = gate['issues']
    for key, reason in issues:
        if key.startswith('mixed_'):
            if key in keys:
                return key, reason
            if 'mixed_review' in keys:
                return 'mixed_review', 'Không thể tiếp tục với cấu hình hiện tại; duyệt các đề xuất đã thu thập.'
            return None, 'Phiên thu thập cần cấu hình phù hợp; kiểm tra hoặc hủy phiên.'
    if gate['ready']:
        return ('audit', 'Nghe đối chiếu cuối trước khi xuất') if 'audit' in keys else (None, 'Nghe đối chiếu cuối')
    if status.get('speech_map_scope') in ('partial','unknown') and 'scan_full' in keys and not status.get('full_scan_attempted'):
        return 'scan_full','Quét lời nói toàn nguồn trước khi lấy bản đồ làm bằng chứng âm học của từng câu'
    if status.get('gaps') is None and 'recover' in keys:
        return 'recover', 'Quét bản đồ lời nói trước khi đánh giá'
    if status.get('gaps'):
        if fallback[0] == 'timing' and 'timing' in keys:
            return fallback
        if 'mixed_auto' in keys:
            return 'mixed_auto', 'Thu thập hàng đợi phục hồi có giới hạn, gồm lượt bổ sung sâu'
        if 'recover' in keys:
            return 'recover', 'Còn vùng nghi thiếu; phục hồi hoặc nghe đối chiếu'
    if any(k=='residual' for k,_ in issues) and 'residual' in keys:
        return 'residual','Nghe vùng ngắn có ngữ cảnh; không ép ASR'
    if 'timing' in keys and (not timing or timing.get('proposed') or plan.get('timing')):
        return 'timing', 'Thu thập hoặc duyệt bằng chứng timecode'
    if 'deep' in keys and plan.get('regions'):
        return 'deep', 'Kiểm chứng các câu chưa có bằng chứng phù hợp'
    if 'audit' in keys:
        return 'audit', 'Còn nghi vấn hoặc thiếu bằng chứng; nghe đối chiếu thay vì lặp nhận dạng'
    return None, 'Chưa có tác vụ phù hợp; kiểm tra nguồn và cấu hình'
