"""Opt-in Vietnamese ASR review of synthesized cues, with bounded local retries."""
from pathlib import Path
import soundfile as sf


def review_dubbing(cues, files, voices, temp, *, synthesize, normalize, validate, retry=False, cancel=None, progress=None, reviewer=None, checkpoint_dir=None):
    from .speech_verification import review_chunks, select_quality_retries, valid_retry_result, evidence_matches_audio, current_repair_candidates, repair_content_improves, mark_stale_evidence, invalidate_changed_rows
    from .voice_reference_quality import reference_signature, reference_unchanged
    if reviewer is None:
        from functools import partial
        reviewer = partial(review_chunks, checkpoint_dir=checkpoint_dir) if checkpoint_dir is not None else review_chunks
    texts = [c.text for c in cues]
    files, voices = list(files), list(voices)
    if not len(texts)==len(files)==len(voices):
        raise ValueError('Dữ liệu kiểm chứng TTS không khớp')
    def stop():
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng kiểm chứng TTS')
    def checked(report, expected):
        rows=report['chunks']
        if len(rows)!=len(expected) or any(r['chunk']!=i+1 or not valid_retry_result(r, i+1) or r.get('expected', expected[i]) != expected[i] for i,r in enumerate(rows)):
            raise ValueError('Báo cáo ASR không hợp lệ')
        return [dict(r) for r in rows]
    stop()
    try:
        stamps = [reference_signature(p) for p in files]
    except OSError as exc:
        raise ValueError('Audio kiểm chứng TTS không hợp lệ hoặc không tồn tại') from exc
    report=reviewer(list(texts),list(files),cancel=cancel,progress=progress)
    rows=checked(report,texts); output=list(files); candidates=[]
    if not retry and any(not reference_unchanged(p, stamp) or not evidence_matches_audio(row, p)
                         for p, stamp, row in zip(files, stamps, rows)):
        raise ValueError('Audio đã thay đổi trong lúc kiểm chứng ASR')
    if retry:
        import tempfile
        from contextlib import ExitStack
        from .resource_runtime import model_scope
        # Bound retries and never overwrite the original checkpoint.
        for i, row in enumerate(rows):
            if not reference_unchanged(files[i], stamps[i]) or not evidence_matches_audio(row, files[i]):
                mark_stale_evidence(row, 'stale evidence; kept current')
        from .adaptive_speech_repair import repair_plan, synthesize_repair
        selected = select_quality_retries(rows)
        plan = repair_plan(texts, rows, selected)
        completed=False
        try:
            # One lazy admission for the entire generation phase, released before ASR.
            with ExitStack() as generation:
                admitted = False
                for i in selected:
                    row = rows[i]
                    stop()
                    if not reference_unchanged(files[i], stamps[i]) or not evidence_matches_audio(row, files[i]):
                        mark_stale_evidence(row); continue
                    if not admitted:
                        generation.enter_context(model_scope(cancel=cancel, task="TTS retry"))
                        admitted = True
                    stop()
                    # Unique names prevent an earlier failed retry being mistaken for a new one.
                    fd, name = tempfile.mkstemp(prefix=f'qc-{i}-', suffix='.wav', dir=temp)
                    import os
                    os.close(fd)
                    candidate=Path(name); candidate.unlink()
                    raw=candidate.with_name(candidate.stem+'-raw.wav')
                    candidates.append((i,candidate))
                    try:
                        row['retry_strategy'] = 'clauses' if len(plan[i]) == 2 else 'whole'
                        synthesize_repair(plan[i], raw, lambda text, path: synthesize(text, str(path), voice=voices[i]), cancel=cancel)
                        normalize(raw,candidate)
                        validate(candidate)
                        if sf.info(str(candidate)).frames>sf.info(str(files[i])).frames:
                            row['retry']='longer'; candidate.unlink(missing_ok=True)
                    except InterruptedError: raise
                    except Exception:
                        stop(); candidate.unlink(missing_ok=True); row['retry']='failed'
                    finally:
                        raw.unlink(missing_ok=True)
            valid=current_repair_candidates(candidates, files, stamps, rows)
            if valid:
                candidate_stamps = {i: reference_signature(p) for i,p in valid}
                second=reviewer([texts[i] for i,p in valid],[p for i,p in valid],cancel=cancel,progress=progress)
                for (i,p),new in zip(valid,checked(second,[texts[i] for i,p in valid])):
                    stop(); old=rows[i]
                    if repair_content_improves(texts[i], old, new, second['model']==report['model']):
                        if not reference_unchanged(files[i], stamps[i]) or not reference_unchanged(p, candidate_stamps[i]) or not evidence_matches_audio(new, p):
                            old['retry']='audio changed; kept current'; continue
                        output[i]=p; rows[i]=dict(new,chunk=i+1,retry='accepted',original_cer=old['cer'],retry_strategy=old['retry_strategy'])
            stop()
            final_stamps = [stamps[i] if output[i] == files[i] else candidate_stamps[i]
                            for i in range(len(output))]
            invalidate_changed_rows(rows, output, final_stamps)
            # A changed accepted candidate is not safe to publish. The original
            # remains untouched and all scratch candidates are cleaned up.
            if any(output[i] != files[i] and row.get('evidence_stale') for i, row in enumerate(rows)):
                raise ValueError('Audio phục hồi đã thay đổi trong lúc kiểm chứng ASR')
            completed=True
        finally:
            for i, candidate in candidates:
                if not completed or output[i] != candidate:
                    candidate.unlink(missing_ok=True)
    stop()
    return output, dict(model=report['model'],chunks=rows,scope='ASR disagreement on audio before timing fit; not proof of pronunciation error')
