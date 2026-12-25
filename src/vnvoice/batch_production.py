"""Persistent sequential production queue; one runner per workspace."""
import json
import hashlib
from pathlib import Path
from dataclasses import asdict
from .autonomous import Production, atomic_json, run_production, signature
from .production_runtime import ProjectLock
from .tts_memory import TTSMemoryPause


def create_batch(path, configs):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = ProjectLock(path.with_suffix('.lock')); lock.acquire()
    try:
        if path.exists(): raise FileExistsError('Hàng đợi đã tồn tại; hãy tiếp tục hoặc chọn tên mới.')
        jobs = [{'config': asdict(c), 'state': 'queued', 'output': '', 'error': ''} for c in configs]
        if not jobs: raise ValueError('Không có video.')
        atomic_json(path, {'version': 1, 'jobs': jobs})
    finally: lock.release()
    return str(path)


def input_signatures(config):
    from .dubbing_voice_policy import effective_production
    config = effective_production(config)
    values = [signature(config.source), signature(config.subtitles) if config.subtitles else None]
    if config.mixer and config.mixer.get("music"):
        values.append(signature(config.mixer["music"]))
    names = sorted(set([config.voice, *(config.voice_map or {}).values()]) - {''}) if config.dub else []
    if names:
        from .db import get_voice
        for name in names:
            row = get_voice(name)
            values.append([name, signature(row['reference_path']) if row else None])
    from .production_emotion import emotion_inputs
    values.extend(emotion_inputs(config))
    return values


def config_signature(config):
    from .dubbing_voice_policy import effective_production
    config = effective_production(config)
    settings = asdict(config)
    from .autonomous import apply_removal_motion_identity
    apply_removal_motion_identity(config, settings)
    from .narration_intelligence import narration_policy
    if config.dub and config.dub_pronunciation:
        settings['dub_pronunciation'] = narration_policy(True)
    else:
        settings.pop('dub_pronunciation')
    from .production_speaker import prune_speaker_defaults
    prune_speaker_defaults(settings)
    if config.use_cast_voices: settings.pop("use_cast_voices")
    if not config.dub_quality_check: settings.pop("dub_quality_check")
    if not config.caption_layout: settings.pop('caption_layout')
    if not config.normalize_source_audio: settings.pop('normalize_source_audio')
    if not config.auto_check_source_audio: settings.pop('auto_check_source_audio')
    return hashlib.sha256(json.dumps(settings, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def reusable(job):
    try:
        config = Production(**job['config'])
        output = Path(job['output'])
        return (output.is_file() and output.stat().st_size > 0
                and job.get('config_signature') == config_signature(config)
                and job.get('output_signature') == signature(output)
                and job.get('input_signatures') == input_signatures(config))
    except (OSError, ValueError, TypeError, KeyError):
        return False


def _load_batch(path):
    state = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(state, dict) or state.get('version') != 1 or not isinstance(state.get('jobs'), list) or not state['jobs']:
        raise ValueError('File hàng đợi không hợp lệ.')
    for job in state['jobs']:
        if not isinstance(job, dict) or not isinstance(job.get('config'), dict):
            raise ValueError('Dữ liệu video trong hàng đợi không hợp lệ.')
    return state


def run_batch(path, *, cancel=None, progress=None, runner=None, report_out=None):
    path = Path(path)
    runner = runner or run_production
    lock = ProjectLock(path.with_suffix('.lock')); lock.acquire()
    try:
        state = _load_batch(path)
        jobs = state['jobs']
        for i, job in enumerate(jobs):
            if cancel is not None and cancel.is_set():
                break
            if job.get('state') == 'completed':
                if reusable(job):
                    if progress:
                        progress((i + 1) * 100, len(jobs) * 100,
                                 f'{i + 1}/{len(jobs)} · đã có đầu ra')
                    continue
                job.update(state='queued', error='Đầu ra hoàn tất trước đó không còn hợp lệ.', output='')
            # Interrupted running jobs are retried with the production checkpoint.
            job.update(state='running', error='', output='')
            for key in ('output_signature', 'input_signatures', 'config_signature', 'pause_reason'):
                job.pop(key, None)
            atomic_json(path, state)
            try:
                config = Production(**job['config'])
                if not Path(config.source).is_file(): raise FileNotFoundError(config.source)
                if config.subtitles and not Path(config.subtitles).is_file(): raise FileNotFoundError(config.subtitles)
                def report(done, total, label):
                    if progress: progress(i*100 + max(0, min(99, int(100*done/max(total,1)))), len(jobs)*100, f'{i+1}/{len(jobs)} · {label}')
                inputs = input_signatures(config)
                settings_stamp = config_signature(config)
                output = runner(config, cancel=cancel, progress=report)
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã yêu cầu dừng')
                if inputs != input_signatures(config): raise RuntimeError('Nguồn thay đổi trong khi xử lý.')
                if settings_stamp != config_signature(config): raise RuntimeError('Cấu hình hiệu lực thay đổi trong khi xử lý.')
                if not Path(output).is_file() or not Path(output).stat().st_size: raise ValueError('Đầu ra không hợp lệ.')
                job.update(state='completed', output=str(output), output_signature=signature(output), input_signatures=inputs, config_signature=settings_stamp)
            except TTSMemoryPause as exc:
                # Memory pressure is global: do not attempt the remaining videos.
                job.update(state='paused', error=str(exc), output='', pause_reason='memory')
                atomic_json(path, state)
                raise
            except InterruptedError as exc:
                job.update(state='paused', error=str(exc), output='', pause_reason='interrupted')
                atomic_json(path, state)
                break
            except Exception as exc:
                job.update(state='paused' if cancel is not None and cancel.is_set() else 'failed', error=str(exc), output='')
            atomic_json(path, state)
            if job['state'] == 'paused':
                break
            if progress: progress((i+1)*100,len(jobs)*100,f'{i+1}/{len(jobs)} · {job["state"]}')
        if report_out is not None:
            # A later job may have overwritten a prior output or changed a shared
            # input. Recheck before reporting aggregate completion.
            changed=False
            for job in jobs:
                if job['state']=='completed' and not reusable(job):
                    job.update(state='failed',error='Đầu ra hoặc đầu vào thay đổi trước khi công bố batch.')
                    changed=True
            if changed: atomic_json(path,state)
            # Bind quality status to the same committed manifest while holding the lock.
            reviews=[production_review(j['output'],j.get('output_signature'))['quality']
                     for j in jobs if j['state']=='completed']
            report_out.update(total=len(jobs),review=reviews.count('review'),unknown=reviews.count('unknown'))
        return {k: sum(j['state']==k for j in jobs) for k in ('completed','failed','paused','queued','running')}
    finally: lock.release()


def production_review(output, stamp):
    """Read-only quality evidence bound to the completed video signature."""
    unknown = {'quality': 'unknown', 'warnings': None, 'checkpoint_origin': '', 'executed': None, 'reused': None}
    if not output or not stamp:
        return unknown
    try:
        path = Path(output).resolve()
        if path.name != 'final.mp4': return unknown
        state = json.loads((path.parent / 'production.json').read_text(encoding='utf-8'))
        if state['status'] != 'completed' or state['completed']['Xuất video'] != stamp:
            return unknown
        v = state['workflow_verification']
        if v.get('status') != 'verified' or v.get('scope') != 'artifact_integrity_not_semantic_accuracy': return unknown
        if type(v['content_review_required']) is not bool: return unknown
        counts = [v['subtitle_warnings'], v['translation_warnings']]
        if any(type(n) is not int or n < 0 for n in counts): return unknown
        if bool(sum(counts)) != v['content_review_required']: return unknown
        perf = state.get('performance', {})
        if not isinstance(perf, dict): perf = {}
        def count(name):
            n = perf.get(name)
            return n if type(n) is int and n >= 0 else None
        return {'quality': 'review' if v['content_review_required'] else 'no_warnings',
                'warnings': sum(counts), 'checkpoint_origin': state.get('checkpoint_origin', ''),
                'executed': count('executed'), 'reused': count('reused')}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return unknown


def inspect_batch(path):
    """Read the last atomically committed state; no lock or execution required."""
    state = _load_batch(path)
    rows = []
    for job in state['jobs']:
        status = job.get('state', 'queued')
        if status == 'completed' and not reusable(job): status = 'needs_review'
        evidence = production_review(job.get('output'), job.get('output_signature')) if status == 'completed' else production_review(None, None)
        rows.append(dict(source=str(job['config'].get('source', '')), state=status,
                         output=str(job.get('output', '')), error=str(job.get('error', '')), **evidence))
    return rows


def run_batch_gui(path, **kwargs):
    """Keep the persistent summary API, but audit partial GUI outcomes truthfully."""
    result = run_batch(path, **kwargs)
    cancel = kwargs.get('cancel')
    if cancel is not None and cancel.is_set():
        raise InterruptedError(f'Đã dừng batch. Hoàn tất {result["completed"]}; mở Chi tiết batch để kiểm tra.')
    if result['failed'] or result['paused'] or result['queued'] or result['running']:
        raise RuntimeError(f'Batch chưa hoàn tất: {result["completed"]} thành công, {result["failed"]} lỗi. Mở Chi tiết batch để xem từng video.')
    return result


def run_batch_report(path, **kwargs):
    """GUI path: publish counts even when work remains; retain old API contract."""
    from .workflow_outcome import receipt
    quality={}
    counts=run_batch(path,report_out=quality,**kwargs)
    total=quality['total'];done=counts['completed']
    review=quality['review']+quality['unknown']
    reasons=[]
    if quality['review']: reasons.append('quality_warning')
    if quality['unknown']: reasons.append('quality_unknown')
    if counts['failed']: reasons.append('batch_failed')
    if counts['paused'] or counts['queued'] or counts['running']: reasons.append('batch_remaining')
    cancel=kwargs.get('cancel')
    if cancel is not None and cancel.is_set() and done<total:
        state='cancelled';reasons.append('batch_cancelled')
    elif counts['paused'] or counts['queued'] or counts['running']: state='paused'
    elif counts['failed']: state='incomplete' if done else 'failed'
    elif review: state='needs_review'
    else: state='completed'
    return dict(counts,review=review,unknown_quality=quality['unknown'],
                workflow_outcome=receipt('batch',state,'pending',total=total,done=done,review=review,reasons=reasons))


def batch_publication(result):
    from .workflow_outcome import receipt,workflow_outcome
    status=workflow_outcome(result)
    if status is None or status['kind']!='batch': raise ValueError('Invalid batch report')
    return receipt('batch',status['outcome'],'reported',total=status['total'],done=status['done'],
                   review=status['review'],reasons=status['reason_codes'])
