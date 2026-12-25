"""Sequential, resumable media production using existing studio engines."""
import hashlib
import json
import os
import threading
import time
from pathlib import Path
from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class Production:
    source: str
    workspace: str
    subtitles: str = ''
    language: str = 'auto'
    target: str = ''
    voice: str = ''
    remove: bool = False
    speakers: bool = False
    dub: bool = True
    burn: bool = True
    encoding: str = 'balanced'
    region: tuple | None = None
    voice_map: dict | None = None
    speaker_mode: str = "speaker"
    hardware: bool = False
    release_models: bool = True
    max_fit_speed: float = 1.3
    mix_original: bool = False
    removal_method: str = "balanced"
    precise_asr: bool = False
    recognition_mode: str = ""
    model_size: str = "small"
    translation_model: str = "gemini-2.5-flash"
    translation_preset: str = "film"
    asr_gap_recovery: bool = True
    asr_glossary: str = ""
    asr_audio_enhancement: str = "off"
    subtitle_style: dict | None = None
    caption_layout: dict | None = None
    mixer: dict | None = None
    dub_speed: float = 1.0
    dub_alignment: str = "custom"
    emotion_bank: str = ""
    transfer_dynamics: bool = False
    normalize_source_audio: bool = False
    auto_check_source_audio: bool = False
    dub_quality_check: bool = False
    use_cast_voices: bool = True
    speaker_count: int = 0
    speaker_classifier_variant: str | None = None
    speaker_split_clusters: bool | None = None
    dub_pronunciation: bool = False
    output_frame: tuple | None = None
    frame_fit: str = "contain"
    remove_motion_aware: bool = True


def apply_removal_motion_identity(config, settings):
    """Keep old non-Pro checkpoint keys; isolate effective Pro recovery policies."""
    if type(config.remove_motion_aware) is not bool:
        raise ValueError('Tùy chọn bù chuyển động không hợp lệ.')
    if config.remove and config.removal_method == 'pro':
        settings['removal_motion_policy'] = 1057 if config.remove_motion_aware else 1047
    else:
        settings.pop('remove_motion_aware', None)


_atomic_write_lock = threading.Lock()

def atomic_json(path, value):
    from .atomic_storage import write_json
    write_json(path, value, indent=2, allow_nan=True, durable=True,
               replace_lock=_atomic_write_lock)


def _manifest_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def restore_production_manifest(path):
    """Restore the newest committed snapshot, preserving legacy primary precedence."""
    path = Path(path)
    backup = path.with_name('production.backup.json')
    def read(candidate):
        try:
            value = json.loads(candidate.read_text(encoding='utf-8'))
            if not isinstance(value, dict) or not isinstance(value.get('completed'), dict):
                raise ValueError('Invalid checkpoint')
            if 'checkpoint_generation' in value and (type(value['checkpoint_generation']) is not int or value['checkpoint_generation'] < 1):
                raise ValueError('Invalid checkpoint generation')
            return value, 'valid'
        except FileNotFoundError:
            return None, 'missing'
        except (ValueError, RecursionError):
            return None, 'corrupt'
    previous, status = read(path)
    recovered, backup_status = read(backup)
    if previous is not None:
        if 'checkpoint_generation' not in previous:
            # First upgrade write: trust a versioned backup only when it
            # explicitly identifies this exact legacy primary as its predecessor.
            if (recovered is not None and recovered.get('checkpoint_generation', 0) > 0
                    and recovered.get('legacy_predecessor') == _manifest_digest(previous)):
                return recovered, 'backup'
        elif recovered is not None and recovered.get('checkpoint_generation', 0) > previous['checkpoint_generation']:
            return recovered, 'backup'
        return previous, 'primary'
    if status == 'corrupt':
        os.replace(path, path.with_name(f'production.corrupt.{time.time_ns()}.json'))
    if backup_status == 'corrupt':
        os.replace(backup, backup.with_name(f'production.backup.corrupt.{time.time_ns()}.json'))
    return recovered, 'backup' if recovered is not None else 'fresh'


def persist_production_manifest(path, state):
    # Both copies must record invalidation before an action can start.
    path = Path(path)
    if not state.get('checkpoint_generation'):
        try:
            prior = json.loads(path.read_text(encoding='utf-8'))
        except (FileNotFoundError, ValueError, RecursionError):
            prior = None
        if isinstance(prior, dict) and 'checkpoint_generation' not in prior:
            state['legacy_predecessor'] = _manifest_digest(prior)
    state['checkpoint_generation'] = state.get('checkpoint_generation', 0) + 1
    atomic_json(path.with_name('production.backup.json'), state)
    atomic_json(path, state)


def signature(path):
    p = Path(path).resolve(strict=True)
    s = p.stat()
    stamp = [str(p), s.st_size, s.st_mtime_ns]
    # Hash small artifacts fully; avoid repeatedly reading multi-GB media in check().
    if s.st_size <= 1024 * 1024:
        with p.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        after = p.stat()
        if (s.st_size, s.st_mtime_ns, s.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise OSError('Artifact changed while hashing: ' + str(p))
        stamp.append(digest)
    return stamp


def validate_cues(cues, duration_ms):
    if not cues:
        raise ValueError('Không có phụ đề hợp lệ.')
    for c in cues:
        if c.start_ms < 0 or c.end_ms <= c.start_ms or c.end_ms > duration_ms + 100:
            raise ValueError('Timecode phụ đề không hợp lệ hoặc vượt thời lượng video.')


def run_production(config, *, cancel=None, progress=None):
    from .dubbing_voice_policy import effective_production
    config = effective_production(config)
    from .video_tools import Cue, read_subtitles, write_ass, render_video, probe_media_duration_ms
    from .subtitle_quality import audit_cues
    from .subtitle_ai import transcribe_video
    from .subtitle_removal import remove_auto_balanced
    from .speaker_diarization import diarize_video
    from .dubbing_worker import render_subtitle_dubbing
    from .smart_video_encoder import inspect
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã yêu cầu dừng')
    if not config.dub and not config.burn: raise ValueError('Chọn lồng tiếng hoặc ghi phụ đề.')
    if type(config.remove_motion_aware) is not bool: raise ValueError('Tùy chọn bù chuyển động không hợp lệ.')
    if config.removal_method not in ('balanced', 'pro'): raise ValueError('Phương pháp xóa không hợp lệ.')
    if config.remove and config.removal_method == 'pro' and not config.region: raise ValueError('Pro yêu cầu vùng phụ đề chính xác.')
    from .production_mix import validate_mixer
    mixer = validate_mixer(config.mixer, config.dub)
    from .production_caption import validate_layout, presentation_cues, qt_measure, presentation_style
    caption_layout = validate_layout(config.caption_layout)
    caption_measure = qt_measure(config.subtitle_style or {}) if caption_layout and caption_layout.get('mode') != 'vertical' and not config.output_frame else None
    if type(config.dub_pronunciation) is not bool: raise ValueError('Cách đọc tiếng Việt không hợp lệ.')
    if not 0.6 <= config.dub_speed <= 1.6: raise ValueError("Tốc độ lồng tiếng không hợp lệ.")
    if config.dub_alignment not in ("safe", "custom", "off", "strict", "adaptive", "natural_no_overlap"): raise ValueError("Chế độ căn khớp không hợp lệ.")
    from .production_emotion import emotion_inputs, emotion_kwargs
    emotional_inputs = emotion_inputs(config)
    source = original_source = Path(config.source).resolve(strict=True)
    translating = bool(config.target and config.target != config.language)
    if translating and not config.translation_model.strip(): raise ValueError('Chưa chọn model dịch.')
    if config.remove and config.removal_method == 'pro':
        from .tesseract_runtime import configure_pytesseract
        configure_pytesseract()
    # Preserve checkpoint keys for unchanged legacy configurations.
    settings = asdict(config)
    from .output_frame import portrait_filter
    portrait_filter(config.output_frame, config.frame_fit)
    if config.output_frame is None:
        settings.pop("output_frame"); settings.pop("frame_fit")
    else:
        settings["portrait_caption_revision"] = 786
    from .production_speaker import speaker_options, prune_speaker_defaults
    diarization_options, classifier_options = speaker_options(config)
    prune_speaker_defaults(settings)
    if config.use_cast_voices: settings.pop("use_cast_voices")
    if not config.dub_quality_check: settings.pop("dub_quality_check")
    from .narration_intelligence import narration_policy
    if config.dub and config.dub_pronunciation:
        settings['dub_pronunciation'] = narration_policy(True)
    else:
        settings.pop('dub_pronunciation')
    if not config.normalize_source_audio: settings.pop('normalize_source_audio')
    if not config.auto_check_source_audio: settings.pop('auto_check_source_audio')
    if config.auto_check_source_audio and config.normalize_source_audio: raise ValueError('Chọn một chế độ tương thích nguồn.')
    if config.asr_gap_recovery: settings.pop('asr_gap_recovery')
    if not config.asr_glossary: settings.pop('asr_glossary')
    from .speech_preprocessing import ASR_FILTERS
    if config.asr_audio_enhancement not in ASR_FILTERS and config.asr_audio_enhancement != "recall_auto": raise ValueError('Chế độ lọc ASR không hợp lệ')
    if config.asr_audio_enhancement == 'off': settings.pop('asr_audio_enhancement')
    if not config.subtitle_style: settings.pop('subtitle_style')
    if not caption_layout: settings.pop('caption_layout')
    if not config.emotion_bank: settings.pop('emotion_bank')
    if not config.transfer_dynamics: settings.pop('transfer_dynamics')
    if not mixer: settings.pop('mixer')
    if config.dub_speed == 1.0: settings.pop('dub_speed')
    if config.dub_alignment == 'custom': settings.pop('dub_alignment')
    if not translating:
        settings.pop("translation_model"); settings.pop("translation_preset")
    if not config.precise_asr: settings.pop('precise_asr')
    if not config.recognition_mode: settings.pop("recognition_mode")
    if config.model_size == "small": settings.pop("model_size")
    if config.recognition_mode not in ("", "manual", "adaptive", "batch", "precise", "speech_first", "speech_first_speaker"):
        raise ValueError("Chế độ nhận dạng không hợp lệ.")
    if config.removal_method == 'balanced': settings.pop('removal_method')
    apply_removal_motion_identity(config, settings)
    references = {}
    missing_references = set()
    if config.dub:
        from .db import get_voice
        for name in sorted(set([config.voice, *(config.voice_map or {}).values()]) - {''}):
            row = get_voice(name)
            if row:
                references[name] = signature(row['reference_path'])
            else:
                missing_references.add(name)
    initial_inputs = [signature(source), signature(config.subtitles) if config.subtitles else None]
    music_signature = signature(mixer["music"]) if mixer.get("music") else None
    identity = ["precision-16.1", settings, *initial_inputs]
    if music_signature: identity.append(music_signature)
    if emotional_inputs: identity.append(emotional_inputs)
    if config.speakers:
        identity.append(["speaker-policy-rc257", diarization_options])
        if config.speaker_mode != "speaker":
            from .voice_classifier import model_spec
            identity.append(["speaker-binary-rc248-context", model_spec(classifier_options["variant"])[1]])
    if references:
        identity.append(references)
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:20]
    root = Path(config.workspace).resolve() / key
    if translating and not any((root / name).is_file() for name in ('production.json', 'production.backup.json')):
        import keyring
        try:
            available_key = bool(keyring.get_password('VNVoiceStudio', 'gemini_api_key'))
        except Exception as exc:
            raise ValueError('Không đọc được Gemini API key; kiểm tra Cài đặt.') from exc
        if not available_key:
            raise ValueError('Cần lưu Gemini API key trong Nhận dạng & Dịch trước khi chạy batch.')
    root.mkdir(parents=True, exist_ok=True)
    lock = root / 'running.lock'
    from .production_runtime import ProjectLock, encoder_candidates, release_tts
    guard = ProjectLock(lock)
    manifest = root / 'production.json'
    state = {'completed': {}, 'status': 'running', 'config': asdict(config)}
    stages = ['Nhận dạng và dịch', 'Phân vai'] + (['Xóa phụ đề'] if config.remove else []) + (['Lồng tiếng'] if config.dub else []) + ['Chuẩn bị phụ đề', 'Xuất video']
    if translating: stages.insert(2, 'Dịch Gemini')
    if config.auto_check_source_audio: stages.insert(0, 'Kiểm tra audio nguồn')
    if config.normalize_source_audio: stages.insert(0, 'Chuẩn hóa nguồn')
    from .pipeline_eta import PipelineETA
    from .resource_runtime import resource_plan
    from . import __version__
    plan = resource_plan()
    eta_profile = [__version__, plan['profile'], plan['cpu_threads'], plan['memory_tier']]
    eta = PipelineETA(stages)
    state['eta_profile'] = eta_profile
    state['eta_history'] = eta.history
    normalized_signature = None
    def report_stage(name, done=0, total=1, label=None):
        if progress:
            detail = f"{name} · {label}" if label else name
            record = state.get('performance', {}).get('stages', {}).get(name, {})
            seconds = eta.observe(name, done, total, running=record.get('status') == 'running')
            if seconds is not None:
                import math
                detail += f' · Toàn quy trình ~{math.ceil(seconds/60)} phút nếu các bước sau chạy lại như lịch sử'
            progress(stages.index(name)*100 + min(99, max(0, int(100*done/max(total,1)))), len(stages)*100, detail)
    def callback(name, start=0, span=100):
        return lambda done,total,label: report_stage(name, start + span * max(0, min(1, done/max(total,1))), 100, label)
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng tại điểm lưu.')
        if initial_inputs != [signature(original_source), signature(config.subtitles) if config.subtitles else None]:
            raise RuntimeError('Nguồn thay đổi trong khi sản xuất; chạy lại với nguồn mới.')
        if normalized_signature is not None and signature(source) != normalized_signature:
            raise RuntimeError('Bản chuẩn hóa thay đổi trong khi sản xuất.')
        if emotional_inputs != emotion_inputs(config):
            raise RuntimeError('Thư viện cảm xúc hoặc mẫu giọng đã thay đổi.')
        if references or missing_references:
            from .db import get_voice
            if any(get_voice(name) for name in missing_references):
                raise RuntimeError('Mẫu giọng mới được đăng ký trong khi sản xuất; chạy lại với cấu hình mới.')
            for name, stamp in references.items():
                row = get_voice(name)
                if not row or signature(row['reference_path']) != stamp:
                    raise RuntimeError('Mẫu giọng đã thay đổi trong khi sản xuất.')
        if music_signature and signature(mixer['music']) != music_signature:
            raise RuntimeError('Nhạc nền đã thay đổi trong khi sản xuất.')
    from .production_director import StageDirector, dependencies
    director = StageDirector(state, dependencies(config, translating))
    def stage(name, output, action, validator):
        director.run(name, output, action, validator, check=check, signature=signature,
                     persist=lambda: persist_production_manifest(manifest, state), report=report_stage,
                     retry_validation=name == 'Chuẩn bị phụ đề', on_commit=eta.completed)
        # Executed stages already committed output and ETA together. Reused
        # stages still need a snapshot of their verification record.
        if state['performance']['stages'][name]['status'] == 'reused':
            persist_production_manifest(manifest, state)
    source_duration = None
    def duration():
        nonlocal source_duration
        if source_duration is None:
            source_duration = probe_media_duration_ms(str(source))
        return source_duration
    def read_cues(p):
        return [Cue(**item) for item in json.loads(p.read_text(encoding='utf-8'))]
    def subs(p):
        validate_cues(read_subtitles(p), duration())
    def media(p):
        if not any(s.get('codec_type') == 'video' for s in inspect(p)['streams']): raise ValueError('Thiếu video.')
        if abs(probe_media_duration_ms(str(p))-duration()) > 1000: raise ValueError('Sai thời lượng video.')
    def nonempty(p):
        if not p.is_file() or p.stat().st_size == 0: raise ValueError('Đầu ra rỗng.')
    def audio_valid(p):
        import soundfile as sf
        info = sf.info(str(p))
        if info.frames <= 0 or info.samplerate <= 0:
            raise ValueError('Âm thanh không hợp lệ.')
        if abs(info.duration*1000-duration()) > 1000:
            raise ValueError('Sai thời lượng lồng tiếng.')
    def cast_valid(p):
        labels = json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(labels,list) or len(labels)!=len(cues) or not all(isinstance(x,str) for x in labels):
            raise ValueError('Dữ liệu phân vai không hợp lệ.')
    guard.acquire()
    restored = False
    try:
        previous, origin = restore_production_manifest(manifest)
        if previous is not None:
            state['completed'] = previous['completed']
            state['checkpoint_generation'] = previous.get('checkpoint_generation', 0)
            if 'legacy_predecessor' in previous:
                state['legacy_predecessor'] = previous['legacy_predecessor']
            eta.restore(previous, eta_profile)
            state['eta_history'] = eta.history
        state['checkpoint_origin'] = origin
        restored = True
        # Forecast before expensive work; run() remains the authoritative validator.
        filenames = {'Chuẩn hóa nguồn': 'source.compatible.mp4',
                     'Kiểm tra audio nguồn': 'source.audio.audit.json',
                     'Nhận dạng và dịch': 'captions.recognized.json',
                     'Phân vai': 'speakers.json', 'Dịch Gemini': 'captions.translated.json',
                     'Xóa phụ đề': 'clean.mp4', 'Lồng tiếng': 'dub.wav',
                     'Chuẩn bị phụ đề': 'captions.ass', 'Xuất video': 'final.mp4'}
        task_plan = director.plan({name: root / filenames[name] for name in stages},
                                  check=check, signature=signature)
        persist_production_manifest(manifest,state)
        if progress:
            progress(0, len(stages)*100, f"Kế hoạch: {task_plan['execute']} bước cần chạy · "
                     f"{task_plan['verify_reuse']} bước chờ kiểm chứng lại · "
                     f"{task_plan['blocked']} bước có lỗi đọc · "
                     f"{task_plan['deferred']} bước phụ thuộc đang chờ")
        director.require_executable_plan(task_plan)
        if config.normalize_source_audio:
            from .media_compatibility import normalize_video_audio, validate_compatible
            compatible = root/'source.compatible.mp4'
            stage('Chuẩn hóa nguồn', compatible, lambda p: normalize_video_audio(original_source,p,cancel=cancel,progress=callback('Chuẩn hóa nguồn')), lambda p: validate_compatible(original_source,p))
            source = compatible
            normalized_signature = signature(source)
        if config.auto_check_source_audio:
            from .media_compatibility import audit_source_audio, normalize_video_audio, validate_compatible
            compatible = root/'source.compatible.mp4'
            evidence = root/'source.audio.audit.json'
            def audit(p):
                result = audit_source_audio(original_source, cancel=cancel, progress=callback('Kiểm tra audio nguồn',0,50))
                if result['sbr_warning']:
                    normalize_video_audio(original_source,compatible,cancel=cancel,progress=callback('Kiểm tra audio nguồn',50,50))
                    result['normalized_signature'] = signature(compatible)
                atomic_json(p,result)
            def audit_valid(p):
                result = json.loads(p.read_text(encoding='utf-8'))
                if not isinstance(result.get('sbr_warning'),bool): raise ValueError('Báo cáo audio không hợp lệ')
                if result['sbr_warning']:
                    if result.get('normalized_signature') != signature(compatible): raise ValueError('Bản chuẩn hóa đã thay đổi')
                    validate_compatible(original_source,compatible)
            stage('Kiểm tra audio nguồn',evidence,audit,audit_valid)
            if json.loads(evidence.read_text(encoding='utf-8'))['sbr_warning']:
                source = compatible
                normalized_signature = signature(source)
        srt = root / 'captions.recognized.json'
        timing_evidence = root/'recognition_timing_evidence.json'
        def recognize(p):
            from .media_integrity import source_signature
            from .production_timing import capture
            # Clear old evidence before a new recognition attempt.
            atomic_json(timing_evidence, None)
            before = source_signature(source)
            coverage = {}
            cues = read_subtitles(config.subtitles) if config.subtitles else transcribe_video(str(source), language=config.language, alignment_mode='precise' if config.precise_asr else 'balanced', recognition_mode=config.recognition_mode or ('adaptive' if config.precise_asr else 'manual'), model_size=config.model_size, gap_recovery=config.asr_gap_recovery, glossary=config.asr_glossary, **({"audio_enhancement": config.asr_audio_enhancement} if config.asr_audio_enhancement != "off" else {}), coverage_out=coverage, cancel=cancel, checkpoint_dir=root/'asr', progress=callback('Nhận dạng và dịch', 0, 100))
            validate_cues(cues, duration())
            if coverage: atomic_json(root/"asr_coverage.json", coverage)
            atomic_json(timing_evidence, capture(cues, source, before, coverage))
            atomic_json(p, [asdict(c) for c in cues])
        stage('Nhận dạng và dịch',srt,recognize,lambda p: validate_cues(read_cues(p), duration()))
        cues = read_cues(srt)
        issues = audit_cues(cues)
        atomic_json(root/'subtitle_audit.json',issues)
        if any(i[1] == 'error' for i in issues): raise ValueError('Kiểm chứng phụ đề phát hiện lỗi timecode.')
        cast = root/'speakers.json'
        def casting(p):
            labels = [getattr(c, 'speaker', '') or 'Chưa rõ' for c in cues]
            if config.speakers:
                turns = diarize_video(str(source),cues=cues,cancel=cancel,pcm_checkpoint_dir=root/'asr',**diarization_options,progress=callback('Phân vai',0,60 if config.speaker_mode != 'speaker' else 100))
                from .speaker_modes import conservative_labels
                labels, assessments = conservative_labels(cues, turns, (), 'speaker')
                if config.speaker_mode != 'speaker':
                    from .voice_classifier import analyze_cues
                    from .speaker_identity import reconcile_groups, reconcile_binary
                    from .speaker_quality import combined_label
                    from .runtime_diagnostics import require_executable
                    regions = [(c.start_ms,c.end_ms) for c in cues]
                    results = analyze_cues(str(source), regions, require_executable('ffmpeg'), **classifier_options, pcm_checkpoint_dir=root/'asr', cancel=cancel, progress=callback('Phân vai',60,40), collect_pcm_identity=True, identity_assessments=assessments if config.speaker_mode == 'gender' else None, speaker_turns=turns if config.speaker_mode == 'gender' else None)
                    policy = reconcile_binary if config.speaker_mode == 'gender' else reconcile_groups
                    groups, _ = policy(regions, assessments, results, getattr(results,'timing',()))
                    labels = [label for label, _ in groups] if config.speaker_mode == 'gender' else [combined_label(a,label,score)[0] for a,(label,score) in zip(assessments,groups)]
                from .speaker_quality import assessment_text
                atomic_json(root / "speaker_audit.json", [dict(row=i+1, label=label, ambiguous=a.ambiguous, overlap=a.overlap, evidence=assessment_text(a)) for i, (label, a) in enumerate(zip(labels, assessments))])
            atomic_json(p,labels)
        stage('Phân vai',cast,casting,cast_valid)
        labels = json.loads(cast.read_text(encoding='utf-8'))
        if len(labels)!=len(cues): raise ValueError('Sai số lượng vai.')
        for cue,label in zip(cues,labels): cue.speaker=label
        translation_issues = []
        if translating:
            translated = root/'captions.translated.json'
            def validate_translation(p):
                rows = read_cues(p)
                validate_cues(rows, duration())
                if len(rows) != len(cues) or any({k:v for k,v in asdict(a).items() if k != "text"} != {k:v for k,v in asdict(b).items() if k != "text"} or not b.text.strip() for a,b in zip(cues,rows)):
                    raise ValueError('Bản dịch không khớp câu nguồn.')
            def translate_stage(p):
                import keyring
                from .subtitle_ai import gemini_translate_cues
                key = keyring.get_password('VNVoiceStudio','gemini_api_key') or ''
                if not key: raise ValueError('Cần lưu Gemini API key trong Nhận dạng & Dịch trước khi chạy batch.')
                rows = gemini_translate_cues(cues, config.language, config.target, key, config.translation_model, config.translation_preset, cancel=cancel, progress=callback('Dịch Gemini'))
                atomic_json(p,[asdict(c) for c in rows])
            stage('Dịch Gemini',translated,translate_stage,validate_translation)
            # Rebuild diagnostics even on checkpoint reuse: reports are derived,
            # not proof that the current translation was audited.
            from .translation_quality import audit_translation
            rows = read_cues(translated)
            translation_issues = audit_translation(cues, rows, config.language, config.target,
                duration_aware=config.translation_preset == 'dubbing')
            atomic_json(root/'translation_audit.json', translation_issues)
            cues = rows
        if config.dub:
            from .production_timing import production_preflight
            timing_check = production_preflight(cues, source, duration(), timing_evidence)
            atomic_json(root/'pre_dub_timing_audit.json', timing_check)
            if timing_check['errors']:
                raise ValueError('Kiểm chứng trước lồng tiếng: ' + '; '.join(timing_check['errors']))
            if timing_check['warnings']:
                import logging
                logging.getLogger(__name__).warning('Kiểm chứng trước lồng tiếng: %s', '; '.join(timing_check['warnings']))
        clean = root/'clean.mp4' if config.remove else source
        def remove_stage(p):
            if config.removal_method == 'pro':
                from .balanced_subtitle_removal import remove_balanced
                remove_balanced(str(source),str(p),region=config.region,pro=True,motion_aware=config.remove_motion_aware,cancel=cancel,on_progress=callback('Xóa phụ đề'))
            else:
                remove_auto_balanced(str(source),str(p),cancel=cancel,encoding=config.encoding,region=config.region,progress=callback('Xóa phụ đề'))
        if config.remove: stage('Xóa phụ đề',clean,remove_stage,media)
        audio = root/'dub.wav'
        if config.dub: stage('Lồng tiếng',audio,lambda p: render_subtitle_dubbing(cues,str(p),voice=config.voice,voice_map=config.voice_map,quality_check=config.dub_quality_check,speed=config.dub_speed,alignment_mode=config.dub_alignment,target_duration_ms=duration(), checkpoint_dir=root/"cue_audio", pcm_checkpoint_dir=root/"asr", cancel=cancel,max_fit_speed=config.max_fit_speed,progress=callback('Lồng tiếng'), **({'pronunciation': True} if config.dub_pronunciation else {}), **emotion_kwargs(config, str(source))),audio_valid)
        ass = root/'captions.ass'
        stage('Chuẩn bị phụ đề',ass,lambda p: write_ass(list(cues) if config.output_frame and caption_layout.get("mode") != "vertical" else presentation_cues(cues, caption_layout, config.subtitle_style or {}, caption_measure),p,**(presentation_style(caption_layout, config.subtitle_style) | ({"portrait":True} if config.output_frame else {}))),subs)
        final = root/'final.mp4'
        def export(p):
            pending=p.with_name('final.partial.mp4')
            try:
                for args in encoder_candidates(config.encoding, config.hardware and config.burn):
                    check()
                    try:
                        common = dict(subtitle_ass=str(ass), narration=str(audio) if config.dub else None,
                                      burn_subtitles=config.burn, stop_event=cancel, encoder_args=args,
                                      progress=callback('Xuất video') if progress else None)
                        if config.output_frame:
                            common.update(output_frame=config.output_frame,frame_fit=config.frame_fit)
                        if mixer:
                            from .video_mixer import render_mixed_video
                            render_mixed_video(str(clean), str(pending), **common, **mixer)
                        else:
                            render_video(str(clean), str(pending), **common, limit_to_video=True,
                                         audio_mode="mix" if config.mix_original and config.dub else "replace",
                                         original_volume=.18 if config.mix_original and config.dub else 1.0)
                        final_valid(pending); check(); os.replace(pending,p); return
                    except (RuntimeError,ValueError):
                        check()
                        if 'libx264' in args: raise
            finally: pending.unlink(missing_ok=True)
        def final_valid(p):
            media(p)
            if config.output_frame:
                from .media_integrity import probe_video
                evidence=probe_video(p)
                if (evidence["width"],evidence["height"]) != tuple(config.output_frame): raise RuntimeError("Khung xuất không đúng")
            if config.dub:
                from .media_integrity import validate_video
                validate_video(p, audio_required=True, expected_duration=duration()/1000)
        stage('Xuất video',final,export,final_valid)
        state['workflow_verification'] = director.finalize(check=check, signature=signature, persist=lambda: persist_production_manifest(manifest, state))
        state['workflow_verification']['subtitle_warnings'] = sum(i[1] == 'warning' for i in issues)
        state['workflow_verification']['translation_warning_rows'] = len(translation_issues)
        state['workflow_verification']['translation_warnings'] = sum(len(i['warnings']) for i in translation_issues)
        state['workflow_verification']['translation_audited'] = translating
        state['workflow_verification']['content_review_required'] = bool(
            state['workflow_verification']['subtitle_warnings'] or translation_issues)
        state['workflow_verification']['semantic_accuracy_verified'] = False
        state['status']='completed'; persist_production_manifest(manifest,state)
        if progress: progress(len(stages)*100,len(stages)*100,'Hoàn thành')
        return str(final)
    except BaseException as exc:
        from .tts_memory import TTSMemoryPause
        state['status']='paused' if isinstance(exc, TTSMemoryPause) or (cancel is not None and cancel.is_set()) else 'failed'
        state['error']=str(exc)
        if restored:
            try:
                persist_production_manifest(manifest,state)
            except Exception as save_error:
                exc.add_note(f"Không lưu được checkpoint lỗi: {save_error}")
        raise
    finally:
        try:
            if config.dub and config.release_models: release_tts()
        finally: guard.release()
