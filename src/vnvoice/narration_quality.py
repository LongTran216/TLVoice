"""Lightweight bounded narration screening; flags are not transcript proof."""
import wave


def screen_chunks(chunks, paths, *, cancel=None):
    if len(chunks) != len(paths):
        raise ValueError('Số đoạn audio không khớp.')
    from .voice_reference_quality import inspect_reference
    rows = []
    for i, (text, path) in enumerate(zip(chunks, paths), 1):
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng kiểm tra audiobook.')
        with wave.open(str(path), 'rb') as wav:
            seconds = wav.getnframes() / wav.getframerate()
        units = sum(not c.isspace() for c in text)
        density = units / max(seconds, .001)
        reasons = []
        # Deliberately conservative: punctuation, language and narration style vary.
        if units >= 15 and density > 35:
            reasons.append('duration_short')
        if units >= 15 and density < 1.5:
            reasons.append('duration_long')
        # Only a bounded streaming peak/finite scan; no speech classifier.
        # A quiet but audible recording is not evidence of a content error.
        signal = inspect_reference(path, cancel=cancel, signal_only=True, pause_scan=True)
        if signal['invalid_samples']:
            reasons.append('invalid_signal')
        if signal['peak_dbfs'] < -80:
            reasons.append('near_silence')
        pauses = {k: signal.get(k, 0.) for k in ('leading_quiet_seconds', 'trailing_quiet_seconds', 'internal_quiet_seconds')}
        if not {'near_silence', 'invalid_signal'}.intersection(reasons):
            if pauses['internal_quiet_seconds'] >= 1.5:
                reasons.append('long_internal_pause')
            if max(pauses['leading_quiet_seconds'], pauses['trailing_quiet_seconds']) >= 1.5:
                reasons.append('long_edge_pause')
        rows.append({'chunk': i, 'seconds': round(seconds, 4), 'characters': units,
                     'characters_per_second': round(density, 2), 'flags': reasons,
                     'peak_dbfs': signal['peak_dbfs'], 'invalid_samples': signal['invalid_samples'], **pauses})
    return rows


def review_narration(chunks, paths, *, selective_asr=False, cancel=None, checkpoint_dir=None, transcript_report=None):
    rows = screen_chunks(chunks, paths, cancel=cancel)
    flagged = [i for i, row in enumerate(rows) if row['flags']]
    # ASR cannot recover meaningful evidence from near-silence or invalid PCM.
    blocked = [i for i in flagged if {'near_silence', 'invalid_signal'}.intersection(rows[i]['flags'])]
    blocked_set = set(blocked)
    # Edge padding alone is a timing issue, not a content mismatch. Keep
    # it visible for listening; do not launch ASR solely for that flag.
    # Internal pauses and duration anomalies still receive content review.
    edge_only = [i for i in flagged if set(rows[i]['flags']) == {'long_edge_pause'}]
    edge_set = set(edge_only) if transcript_report is None else set()
    selected = [i for i in flagged if i not in blocked_set and i not in edge_set]
    if selective_asr:
        for i in blocked:
            rows[i]['asr_skipped'] = 'unusable_signal'
        for i in edge_set:
            rows[i]['asr_skipped'] = 'edge_pause_listen'
    report = {'policy': 'narration-quality-v5', 'chunks': rows, 'flagged': len(flagged),
              'asr_skipped_unusable': len(blocked) if selective_asr else 0,
              'asr_skipped_edge_only': len(edge_set) if selective_asr else 0,
              'asr_requested': bool(selective_asr), 'asr_checked': 0,
              'scope': 'Duration and signal screening only; absence of flags does not establish correct reading.'}
    if selective_asr and selected and transcript_report is not None:
        from .speech_verification import valid_retry_result, evidence_matches_audio
        evidence = transcript_report['chunks']
        if len(evidence) != len(chunks) or any(
            not valid_retry_result(row, i+1) or row.get('chunk') != i+1
            or row.get('expected') != chunks[i] or not evidence_matches_audio(row, paths[i]) for i, row in enumerate(evidence)
        ):
            raise ValueError('Báo cáo ASR toàn văn không khớp kế hoạch đọc.')
        for i in selected:
            rows[i]['asr'] = dict(evidence[i])
        report.update(asr_checked=len(selected), asr_model=transcript_report['model'],
                      asr_inference_calls=0, asr_reused_full_review=len(selected),
                      scope='Reused full ASR review; disagreement is not proof of reading error.')
    elif selective_asr and selected:
        from .speech_verification import review_chunks
        evidence = review_chunks([chunks[i] for i in selected], [paths[i] for i in selected],
                                 cancel=cancel, checkpoint_dir=checkpoint_dir)
        import math
        if len(evidence['chunks']) != len(selected) or any(
            row.get('chunk') != j+1 or type(row.get('cer')) not in (int, float)
            or not math.isfinite(row['cer']) or row['cer'] < 0
            or row.get('expected', chunks[i]) != chunks[i]
            for j, (i, row) in enumerate(zip(selected, evidence['chunks']))
        ):
            raise RuntimeError('Kết quả ASR chọn lọc không khớp hoặc không hợp lệ.')
        for i, row in zip(selected, evidence['chunks']):
            rows[i]['asr'] = dict(row, chunk=i+1)
        report.update(asr_checked=len(selected), asr_model=evidence['model'],
                      asr_inference_calls=evidence.get('inference_calls'),
                      scope='Selective ASR disagreement is not proof of reading error.')
    return report
