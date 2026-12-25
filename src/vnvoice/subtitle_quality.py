"""Non-destructive subtitle and timing quality audit.

All cue timestamps are milliseconds. Never silently shift or rewrite subtitles.
"""
from __future__ import annotations
import re


def audit_cues(cues, max_cps=20.0, max_chars=84, *, max_lines=2, min_duration_ms=250, duration_ms=None):
    """Return (1-based original row, severity, Vietnamese diagnostic).

    Accepts unsorted cues and reports out-of-order timestamps without reordering.
    This function is read-only and suitable for SRT, VTT and ASS-derived cues.
    """
    if max_cps <= 0 or max_chars <= 0 or max_lines <= 0 or min_duration_ms < 0:
        raise ValueError('Ngưỡng kiểm tra phụ đề phải hợp lệ')
    issues = []
    previous_end = -1
    previous_start = -1
    previous_text = None
    for number, cue in enumerate(cues, 1):
        try:
            start, end = int(cue.start_ms), int(cue.end_ms)
        except (TypeError, ValueError, AttributeError, OverflowError):
            issues.append((number, 'error', 'Timecode không hợp lệ'))
            continue
        text = str(getattr(cue, 'text', '') or '').strip()
        if duration_ms is not None and (type(duration_ms) is not int or duration_ms <= 0 or end > duration_ms):
            issues.append((number, 'error', 'Timecode vượt thời lượng nguồn hoặc nguồn chưa xác định thời lượng'))
        if start < 0 or end < 0:
            issues.append((number, 'error', 'Timecode âm'))
        if end <= start:
            issues.append((number, 'error', 'Thời gian kết thúc không lớn hơn bắt đầu'))
            continue
        if previous_start >= 0 and start < previous_start:
            issues.append((number, 'warning', 'Thứ tự timecode không tăng'))
        if start < previous_end:
            issues.append((number, 'warning', 'Chồng thời gian với phụ đề trước'))
        previous_end = max(previous_end, end)
        previous_start = start
        if not text:
            issues.append((number, 'warning', 'Phụ đề trống'))
            continue
        duration = end - start
        if duration < min_duration_ms:
            issues.append((number, 'warning', f'Thời lượng quá ngắn ({duration} ms)'))
        visible = re.sub(r'<[^>]*>', '', text)
        visible = re.sub(r'\{\\[^}]*\}', '', visible)  # ASS override tags
        visible = visible.replace(r'\N', '\n').replace(r'\n', '\n')
        lines = visible.splitlines()
        if len(lines) > max_lines:
            issues.append((number, 'warning', f'Phụ đề có {len(lines)} dòng'))
        if len(visible.replace('\n', '')) > max_chars:
            issues.append((number, 'warning', f'Câu dài {len(visible.replace(chr(10), ""))} ký tự'))
        cps = len(visible.replace('\n', '')) / (duration / 1000)
        if cps > max_cps:
            issues.append((number, 'warning', f'Tốc độ đọc {cps:.1f} ký tự/giây'))
        normalized = ' '.join(visible.split()).casefold()
        if normalized and normalized == previous_text:
            issues.append((number, 'info', 'Nội dung trùng phụ đề liền trước'))
        previous_text = normalized
    return issues


def audit_summary(cues, **kwargs):
    """Structured overview for media-editor diagnostics without modifying cues."""
    issues = audit_cues(cues, **kwargs)
    return {'cue_count': len(cues), 'error_count': sum(i[1] == 'error' for i in issues),
            'warning_count': sum(i[1] == 'warning' for i in issues),
            'info_count': sum(i[1] == 'info' for i in issues), 'issues': issues}


def asr_review(cues, *, duration_ms=None, language="auto"):
    """Diagnostics only: short Han fragments can be legitimate dialogue."""
    issues = audit_cues(cues)
    for row, cue in enumerate(cues, 1):
        if duration_ms is not None:
            try:
                if int(cue.end_ms) > duration_ms + 100:
                    issues.append((row, 'error', 'Timecode vượt quá thời lượng nguồn'))
            except (TypeError, ValueError, AttributeError, OverflowError):
                pass
        try:
            if int(cue.end_ms)-int(cue.start_ms)>5000:
                issues.append((row, 'warning', 'Vùng thoại dài hơn 5 giây: kiểm tra ngắt câu thực tế'))
        except (TypeError, ValueError, AttributeError, OverflowError):
            pass
        raw = str(getattr(cue, 'text', '') or '')
        if language == 'zh' and re.search(r'[\u3041-\u3096\u30a1-\u30fa\uac00-\ud7a3]', raw):
            issues.append((row, 'warning', 'Có chữ kana hoặc Hangul trong ASR tiếng Trung: nghe lại để kiểm chứng'))
        text = ''.join(c for c in raw if c.isalnum())
        if len(text)==1 and '\u3400' <= text <= '\u9fff':
            issues.append((row, 'info', 'Một chữ Hán: nghe lại để kiểm tra phân mảnh, không tự động ghép'))
    return issues
