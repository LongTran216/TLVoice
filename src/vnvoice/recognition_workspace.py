"""RC152: shared GUI recognition plan and non-invasive wall-clock diagnostics."""
from time import perf_counter
from pathlib import Path
import logging
import uuid

LOCAL = {'paraformer-zh', 'sensevoice'}

# Desktop presets are intentionally fewer than the backend/API modes.
# Keep historical mode identifiers for saved projects and controlled A/B runs.
QUALITY_CHOICES = (
    ('Thông minh (khuyên dùng)', 'adaptive'),
    ('Nhanh · ưu tiên tốc độ', 'fast'),
    ('Chuyên sâu · chống sót lời', 'speech_first'),
    ('Theo ranh giới người nói · chậm', 'speech_first_speaker'),
    ('Thủ công (Beam)', 'manual'),
)



def normalize_options(options):
    """Normalize inactive controls without changing the user's selected model."""
    result = dict(options)
    if result['model_size'] in LOCAL:
        result.update(recognition_mode='manual', audio_enhancement='off',
                      gap_recovery=False, gap_verifier='none',
                      independent_report=None, consensus=False)
    elif result['recognition_mode'] == 'fast':
        result.update(gap_recovery=False, gap_verifier='none',
                      independent_report=None, consensus=False, alignment_mode='fast')
        if result.get('audio_enhancement') == 'recall_auto':
            result['audio_enhancement'] = 'off'
    if not result.get('gap_recovery'):
        result['gap_verifier'] = 'none'
    if 'rescan_gaps' in result and (not result.get('gap_recovery') or result['model_size'] in LOCAL or result['recognition_mode']=='fast'):
        result['rescan_gaps']=False
    return result


def review_availability(model, mode, language, music, inspected):
    """Explicit capability gate; experimental review must never be implicit."""
    from .chinese_asr import LANGUAGES
    if model in LOCAL or mode == 'fast' or music:
        return False, False
    sense = bool(inspected.get('sensevoice', {}).get('ready'))
    para = bool(inspected.get('paraformer-zh', {}).get('ready'))
    return sense and language in LANGUAGES['sensevoice'], sense and para and language == 'zh'


def hybrid_policy(mode):
    return dict(profile={'fast':'fast','balanced':'balanced','precise':'precise',
                         'speech_first':'precise','speech_first_speaker':'precise',
                         'adaptive':'smart_hybrid','batch':'smart_hybrid'}.get(mode,'adaptive'),
                refine_timing=mode!='fast',
                recover_missing=mode not in ('fast','adaptive','batch','balanced'))


def run_profiled(fn, args, kwargs, folder, *, clock=perf_counter):
    """Measure actual invocation wall time, including failures/cancellation.

    Progress labels are observations, not exact inference boundaries. Preserve
    callbacks, exception semantics and engine result; diagnostics never gate output.
    """
    options = dict(kwargs)
    callback = options.get('progress')
    start = clock()
    marks = []
    last = None
    dropped = 0
    status = 'failed'
    result = None
    error_type = None
    def progress(done, total, stage):
        nonlocal last, dropped
        label = str(stage).split(' · Còn ~', 1)[0][:240]
        if label != last:
            if len(marks) < 512:
                marks.append({'stage': label, 'elapsed_seconds': round(clock()-start, 3),
                              'done': done, 'total': total})
            else:
                dropped += 1
            last = label
        if callback:
            callback(done, total, stage)
    options['progress'] = progress
    try:
        result = fn(*args, **options)
        status = 'completed'
        from .recognition_outcome import recognition_outcome
        result_outcome=recognition_outcome(result)
        if isinstance(result,dict) and 'fusion_review' in result and isinstance(result.get('cues'),list):
            from .recognition_outcome import classify
            asr=options.get('asr_options') or {}
            result_outcome=classify(result['cues'],asr.get('coverage_out'))
            result['recognition_outcome']=result_outcome
        if result_outcome is not None: status=result_outcome['outcome']
        return result
    except Exception as exc:
        error_type = type(exc).__name__
        from .task_runtime import TaskCancelled
        from .pipeline import Cancelled
        if isinstance(exc, (InterruptedError, TaskCancelled, Cancelled)):
            status = 'cancelled'
        raise
    finally:
        elapsed = round(clock()-start, 3)
        try:
            from .autonomous import atomic_json
            folder = Path(folder)
            folder.mkdir(parents=True, exist_ok=True)
            asr = options.get('asr_options') or options
            coverage = asr.get('coverage_out') or {}
            source = Path(args[0]).name if args and isinstance(args[0], (str, Path)) else None
            report = dict(schema=1, task=fn.__name__, status=status, wall_seconds=elapsed,
                          source_name=source, error_type=error_type,
                          cue_count=len(result) if isinstance(result, (list, tuple)) else None,
                          mode=asr.get('recognition_mode'), model=asr.get('model_size'), content_type=asr.get('content_type','dialogue'),
                          lyrics_profile=coverage.get('lyrics_profile', {}),
                          progress_observations=marks, dropped_observations=dropped,
                          asr_performance=coverage.get('recognition_performance', {}),
                          quality_control=coverage.get('quality_control', {}),
                          scope='Current worker invocation; excludes queue, dialogs and publication; progress observations are not stage durations.')
            if hasattr(result,'deep_report'): report['gap_recovery']=result.deep_report
            if isinstance(result, dict):
                report['visual_performance'] = result.get('performance', {})
                report['ocr_samples'] = result.get('samples')
                report['ocr_calls'] = result.get('calls')
            from .stage_profiler import summarize
            report['stage_profile'] = summarize(elapsed, report['asr_performance'], report.get('visual_performance'))
            atomic_json(folder / ('recognition-'+uuid.uuid4().hex+'.json'), report)
        except Exception:
            logging.getLogger(__name__).warning('Recognition diagnostics could not be saved', exc_info=True)
