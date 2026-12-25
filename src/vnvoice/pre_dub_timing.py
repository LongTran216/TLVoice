"""Read-only timing preflight. Warnings are evidence gaps, not ASR accuracy."""
from .media_integrity import source_unchanged
from .speech_workspace import validated_speech_spans, uncovered_ms
from .recognition_report import diagnostic_issues


def timing_key(cues):
    return tuple(sorted((c.start_ms, c.end_ms, bool(c.karaoke)) for c in cues))


def make_stamp(cues, source, signature, diagnostics):
    if not signature or not source or not source_unchanged(source, signature):
        return None
    return (tuple(signature), timing_key(cues), diagnostics)


def duration_risks(rows, duration_ms, speed):
    """Advisory Vietnamese text-density screen; not a measured TTS prediction.

    Use the next cue's start or media end, allowing available gaps. Do not
    change text, timestamps, speed, or infer actual speech duration.
    """
    import math
    from .contextual_translation import syllable_proxy
    if not duration_ms or not math.isfinite(speed) or speed <= 0:
        return []
    ordered = sorted(((i, c) for i, c in enumerate(rows)
                      if c.text.strip() and 0 <= c.start_ms < c.end_ms <= duration_ms),
                     key=lambda x: (x[1].start_ms, x[0]))
    risks = []
    for pos, (i, cue) in enumerate(ordered):
        boundary = min(duration_ms, ordered[pos+1][1].start_ms) if pos+1 < len(ordered) else duration_ms
        available = boundary - cue.start_ms
        if available <= 0:
            continue  # Existing overlap diagnostics handle this.
        units = syllable_proxy(cue.text)
        if units > max(2, math.ceil(available / 1000 * 5.5 * speed)):
            risks.append(dict(row=i+1, units=units, available_ms=available))
    return risks


def preflight(cues, source, duration_ms=0, *, speech_map=None, audit_stamp=None, speech_speed=None):
    """Never mutate cues; never apply an old audit to changed timing/source."""
    warnings = []
    errors = []
    rows = list(cues)
    from .cue_risk import nearby_duplicates
    pairs=nearby_duplicates(rows)
    if pairs:
        sample=', '.join(f'{j+1}–{i+1}' for j,i in pairs[:5])
        warnings.append(f'{len(pairs)} cặp gần trùng cùng vai ({sample}). Nghe lại trước khi tạo giọng.')
    pending=sum(c.text.strip()=='Phụ đề mới' for c in rows)
    if pending:
        warnings.append(f'{pending} dòng có nội dung mặc định, kể cả dòng đã gán vai.')
    invalid = sum(c.start_ms < 0 or c.end_ms <= c.start_ms or
                  (duration_ms > 0 and c.end_ms > duration_ms + 100) for c in rows)
    if invalid:
        errors.append(f'{invalid} câu có timecode không hợp lệ hoặc vượt thời lượng nguồn.')
    ordered = sorted((c.start_ms, c.end_ms) for c in rows if 0 <= c.start_ms < c.end_ms)
    overlaps = 0
    end = -1
    for a, b in ordered:
        overlaps += int(a < end)
        end = max(end, b)
    if overlaps:
        warnings.append(f'{overlaps} câu chồng lấn timecode; kiểm tra nguy cơ chồng giọng.')
    if source:
        spans = validated_speech_spans(speech_map, source, duration_ms)
        if not spans:
            warnings.append('Chưa có bản đồ lời nói phù hợp để kiểm tra độ bao phủ.')
        else:
            gaps = uncovered_ms(spans, [(i,c.start_ms,c.end_ms,c.text) for i,c in enumerate(rows)], minimum=200)
            if gaps:
                warnings.append(f'{len(gaps)} vùng tín hiệu chưa được phụ đề bao phủ ({sum(b-a for a,b in gaps)/1000:.2f} giây); cần nghe đối chiếu.')
        if (audit_stamp and source_unchanged(source, audit_stamp[0]) and
                audit_stamp[1] == timing_key(rows)):
            diagnostics = audit_stamp[2]
            final = diagnostics.get('final_timing_audit', {})
            if not final:
                warnings.append('Chưa có kiểm chứng biên cuối cho phụ đề hiện tại.')
            warnings.extend(message for _, level, message in diagnostic_issues(diagnostics) if level == 'warning')
        else:
            warnings.append('Chưa có báo cáo biên cuối khớp timecode và nguồn hiện tại.')
    risks = duration_risks(rows, duration_ms, speech_speed) if speech_speed is not None else []
    if risks:
        sample = ', '.join(str(r['row']) for r in risks[:8])
        warnings.append(f'{len(risks)} câu có mật độ chữ cao so với khung audio (câu {sample}); nên đo TTS. Đây chỉ là ước lượng, không tự sửa lời hoặc tăng tốc.')
    return {'errors': errors, 'warnings': warnings, 'duration_risks': risks}
