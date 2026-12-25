"""RC156: opt-in, resource-bounded Faster-Whisper primary inference.

Never mix partial batch output with sequential fallback. Optional recovery and
alignment continue using the original sequential model.
"""
import math
import gc
from time import perf_counter


def choose_batch(model, duration, threads, snapshot):
    """Conservative initial policy, not a measured throughput predictor."""
    if snapshot is None or not math.isfinite(duration) or duration < 35 or duration > 300 or threads < 2:
        return 0
    free = snapshot.get('available', 0) / 2**30
    heavy = model not in ('tiny', 'base', 'small', 'tiny.en', 'base.en', 'small.en')
    if free < (6 if heavy else 4):
        return 0
    return 4 if not heavy and free >= 8 and threads >= 4 else 2


def primary_batch(engine, audio, options, *, model, duration, threads, cancel, progress, telemetry, pipeline_factory=None, snapshot_fn=None):
    """Return (rows, info) or None to request a clean sequential fallback."""
    from .resource_runtime import memory_snapshot
    from .adaptive_asr import suspicious
    from .asr_checkpoint import rows_digest
    snapshot_fn = snapshot_fn or memory_snapshot
    report = telemetry.setdefault('batch_primary', {})
    def check():
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy nhận dạng theo lô')
    check()
    size = choose_batch(model, duration, threads, snapshot_fn())
    report.update(batch_size=size, status='skipped', reason='resource_or_duration_policy', seconds=0.)
    if not size:
        return None
    started = perf_counter()
    pipeline = iterator = None
    rows = []
    try:
        if pipeline_factory is None:
            from faster_whisper import BatchedInferencePipeline
            pipeline_factory = BatchedInferencePipeline
        pipeline = pipeline_factory(model=engine)
        # Batch implementation does not offer identical hallucination handling;
        # preserve VAD, glossary and word timing; validate before publication.
        kwargs = dict(options)
        kwargs.pop('hallucination_silence_threshold', None)
        kwargs.pop('condition_on_previous_text', None)
        iterator, info = pipeline.transcribe(audio, batch_size=size, **kwargs)
        end = 0.
        for row in iterator:
            check()
            snap = snapshot_fn()
            if snap is not None and snap['available'] < 1024**3:
                report.update(status='fallback', reason='memory_pressure')
                return None
            if not row.text.strip() or not (0 <= row.start < row.end <= duration+.25) or row.start < end-.05:
                report.update(status='fallback', reason='invalid_interval')
                return None
            if not getattr(row,'words',None) or any(not (max(0, row.start-.25) <= w.start < w.end <= min(duration+.25,row.end+.25) and 0 <= w.probability <= 1) for w in row.words):
                report.update(status='fallback', reason='missing_word_timing')
                return None
            end = row.end
            rows.append(row)
            if progress: progress(min(end,duration),duration,'ASR theo lô · kiểm tra kết quả')
        check()
        if not rows or not getattr(info,'language',None) or rows_digest(rows,duration) is None or sum(suspicious(r) for r in rows) > len(rows)*.25:
            report.update(status='fallback', reason='quality_heuristic')
            return None
        report.update(status='accepted', reason=None, rows=len(rows))
        return rows, info
    except (ImportError, RuntimeError, MemoryError, ValueError, TypeError, AttributeError, OSError) as exc:
        if isinstance(exc, InterruptedError):
            report.update(status='cancelled', reason='user_cancel')
            raise
        check()
        report.update(status='fallback', reason=type(exc).__name__)
        return None
    finally:
        try:
            if iterator is not None and hasattr(iterator,'close'): iterator.close()
        finally:
            iterator = pipeline = None
            if report['status'] != 'accepted':
                rows.clear()
                gc.collect()
            report['seconds'] = perf_counter()-started
            telemetry['whisper_inference_seconds'] += report['seconds']
            telemetry['whisper_calls'] += 1
