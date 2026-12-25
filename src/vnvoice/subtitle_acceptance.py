"""RC651: context-bound, incremental session evidence and acceptance summary."""
from collections import Counter
from .cue_review_context import context_windows


def cue_fingerprints(cues):
    regions=[(i,c.start_ms,c.end_ms) for i,c in enumerate(cues)]
    bounds=context_windows(cues,regions)
    keys=[(a,b,cues[i].text,bounds.get(i),getattr(cues[i],'speaker',''),bool(getattr(cues[i],'karaoke',False))) for i,a,b in regions]
    counts=Counter(keys)
    return {i:key for i,key in enumerate(keys) if key[3] is not None and counts[key]==1}


def current_evidence(ledger,scope,cues):
    if not ledger or ledger[0]!=scope: return {}
    return {i:ledger[1][key] for i,key in cue_fingerprints(cues).items() if key in ledger[1]}


def update_evidence(ledger,scope,cues,evidence):
    # Bound memory to the current snapshot; retain unchanged neighbours only.
    keys=cue_fingerprints(cues)
    old=ledger[1] if ledger and ledger[0]==scope else {}
    result={key:old[key] for key in keys.values() if key in old}
    result.update({keys[i]:kind for i,kind in evidence.items() if i in keys})
    return scope,result


def acceptance_report(status,plan,evidence,audit,total):
    counts=Counter(evidence.values())
    gap_count=None if status['gaps'] is None else len(status['gaps'])
    pending=counts['addition']+counts['change']+counts['unknown']
    if gap_count is None: next_step='Quét bản đồ lời nói'
    elif gap_count: next_step='Phục hồi hoặc nghe đối chiếu vùng nghi thiếu'
    elif not status.get('total_ms'): next_step='Kiểm tra nguồn: chưa có bằng chứng lời nói'
    elif plan['timing'] or audit['error_count']: next_step='Kiểm tra timecode và cấu trúc'
    elif plan['eligible']: next_step='Kiểm chứng các câu chưa tới lượt'
    elif pending or plan['protected'] or plan.get('routed') or audit['warning_count']: next_step='Nghe đối chiếu các câu chưa xác nhận / được bảo vệ'
    else: next_step='Nghe đối chiếu cuối trước khi xuất'
    return (f'{total} câu · {counts["match"]} đối chứng trùng chữ · {plan["eligible"]} chưa tới lượt.\n'
            f'{counts["addition"]} nghi thiếu từ · {counts["change"]} khác nội dung · {counts["unknown"]} thiếu bằng chứng.\n'
            f'{len(plan.get("routed",{}))} chuyển sang kiểm tra âm học/timecode · {len(plan["timing"])} cần xem timecode · {len(plan["protected"])} được bảo vệ · '
            f'{audit["error_count"]} lỗi / {audit["warning_count"]} cảnh báo cấu trúc.\n'
            f'Bước đề xuất: {next_step}.\nKhông chứng nhận chính xác tuyệt đối; cần nghe đối chiếu.')
