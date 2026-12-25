"""Optional, CPU-friendly subtitle transcription and translation adapters.

No cloud requests are made unless the user explicitly selects online mode.
"""
from .runtime_diagnostics import find_executable, require_executable
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
from urllib.request import Request
from .secure_http import urlopen
from urllib.error import HTTPError, URLError

from .video_tools import Cue


def split_karaoke_words(text: str):
    """Return UTF-16-independent Python character offsets for words in Qt QTextCursor.

    Qt cursor positions use UTF-16, so convert astral code points to two positions.
    """
    spans = []
    for match in re.finditer(r'\S+', text):
        start = len(text[:match.start()].encode('utf-16-le')) // 2
        end = len(text[:match.end()].encode('utf-16-le')) // 2
        spans.append((start, end))
    return spans


ASR_PROFILES = {
    'balanced': {'threshold': 0.50, 'min_silence_duration_ms': 450, 'speech_pad_ms': 250, 'min_speech_duration_ms': 180},
    'sensitive': {'threshold': 0.35, 'min_silence_duration_ms': 280, 'speech_pad_ms': 400, 'min_speech_duration_ms': 100},
    'noisy': {'threshold': 0.65, 'min_silence_duration_ms': 550, 'speech_pad_ms': 220, 'min_speech_duration_ms': 250},
}


def vad_options(profile: str):
    if profile not in ASR_PROFILES:
        raise ValueError(f'Chế độ độ nhạy không hợp lệ: {profile}')
    return dict(ASR_PROFILES[profile])


def refine_cues_with_audio(cues, wav_path, mode='balanced', cancel=None, *, speech_spans=(), report=None, source_edges=None):
    """Refine both edges using PCM and bounded supporting speech-map evidence.

    Fast mode is unchanged. Speech-map extensions are estimates, not verified
    word alignments; long or ambiguous tails are left for recovery/review.
    """
    if mode == 'fast':
        return list(cues)
    if mode not in ('balanced', 'precise'):
        raise ValueError('Chế độ căn chỉnh không hợp lệ')
    from .speech_boundary_precision import refine_boundaries
    refined, metrics = refine_boundaries(cues, wav_path, speech_spans, cancel=cancel, source_edges=source_edges, trim_tails=mode == "precise")
    if report is not None:
        report.update(metrics)
    return refined


from .resource_runtime import coordinated_model
from .recognition_outcome import guarded_recognition, InternalCoverage

@coordinated_model
@guarded_recognition
def transcribe_video(video_path: str, language: str = 'auto', model_size: str = 'small', beam_size: int = 5,
                     sensitivity: str = 'balanced', progress=None, cancel=None, alignment_mode: str = 'balanced', recognition_mode: str = 'manual', return_words=False, glossary="", gap_recovery=True, gap_verifier="none", checkpoint_dir=None, independent_report=None, consensus=False, coverage_quality_dir=None, coverage_out=None, audio_enhancement="off", visual_regions=None, visual_evidence=None, inference_session=None, rescan_gaps=False, content_type="dialogue", vocal_stem=None, vocal_demucs=None, vocal_verify=False, alignment_evidence=None):

    """Transcribe speech offline with optional faster-whisper, keeping original timings.

    Downloads model weights on first use if not already cached. Uses CPU/int8.
    """
    if progress: progress(0, 1, 'Kiểm tra đầu vào')
    video = Path(video_path)
    if not video.is_file():
        raise FileNotFoundError(video)
    from .music_subtitles import music_content
    if music_content(content_type):
        if return_words or independent_report or consensus:
            raise ValueError('Ca nhạc/Hỗn hợp không dùng đối chứng lời thoại hoặc căn chỉnh từ tự động trong bản này.')
        from .music_subtitles import transcribe_lyrics
        return transcribe_lyrics(video,language,model_size,beam_size,recognition_mode,content_type,
            glossary=glossary,checkpoint_dir=checkpoint_dir,coverage_out=coverage_out,progress=progress,cancel=cancel,vocal_stem=vocal_stem,vocal_demucs=vocal_demucs,vocal_verify=vocal_verify)
    if vocal_stem or vocal_demucs:
        raise ValueError("File giọng hát đã tách chỉ dùng trong chế độ Ca nhạc/Hỗn hợp.")
    if consensus and (not independent_report or return_words):
        raise ValueError("Đối chứng tự sửa cần báo cáo JSON và chế độ phụ đề")
    if independent_report and (Path(independent_report).suffix.lower() != ".json" or Path(independent_report).resolve() == video.resolve()):
        raise ValueError("Chọn báo cáo JSON khác file nguồn")
    from .speech_preprocessing import ASR_FILTERS, enhance_asr_pcm
    recall_mode = audio_enhancement == "recall_auto"
    if recall_mode and return_words: raise ValueError("Chế độ phủ lời thoại chỉ dùng cho phụ đề")
    if audio_enhancement not in ASR_FILTERS and not recall_mode: raise ValueError("Chế độ lọc ASR không hợp lệ")
    from .chinese_asr import MODELS, transcribe_local
    if model_size in MODELS:
        if audio_enhancement != "off": raise ValueError("Lọc ASR hiện chỉ hỗ trợ Whisper")
        if recognition_mode in ("speech_first", "speech_first_speaker", "batch"): raise ValueError("Chế độ này hiện cần Whisper")
        if independent_report: raise ValueError("Đối chứng độc lập cần Whisper làm ASR chính")
        if alignment_mode == 'ctc': raise ValueError('CTC hiện hỗ trợ luồng Whisper tiếng Trung')
        if return_words: raise ValueError('Căn chỉnh từ cần chọn Whisper; Sherpa ASR hiện chỉ có mốc vùng VAD.')
        from .region_model_cache import release as release_whisper_cache
        release_whisper_cache()
        return transcribe_local(video, model_size, language, progress=progress, cancel=cancel, checkpoint_dir=checkpoint_dir)
    if alignment_mode == 'ctc':
        if language not in ('zh','auto'):
            raise ValueError('CTC hiện chỉ hỗ trợ tiếng Trung')
        from .ctc_alignment import require_model
        from .model_manager import app_root
        require_model(app_root()/'models'/'alignment'/'zh')
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError('Thiếu faster-whisper. Cài: uv pip install faster-whisper') from exc
    evidence_stamp = None
    primary_words = ()
    if checkpoint_dir is not None and audio_enhancement == 'off' and (alignment_evidence is not None or return_words):
        from .shared_alignment_evidence import evidence_key, restore_words, capture_words, save_words
        evidence_stamp = evidence_key(video, language, model_size, beam_size, sensitivity)
        if return_words:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy căn chỉnh')
            cached_words = restore_words(checkpoint_dir, evidence_stamp, alignment_evidence)
            if cached_words is not None:
                if progress: progress(1000,1000,'Dùng timestamp nhận dạng đã lưu')
                return cached_words
    from time import perf_counter as recognition_clock
    task_start = recognition_clock()
    with tempfile.TemporaryDirectory(prefix='vnvoice_asr_') as tmp:
        wav = Path(tmp) / 'speech.wav'
        from .asr_runtime import phase_progress
        from .decoded_audio_cache import prepare_audio
        audio_report = prepare_audio(video, wav, cancel=cancel, checkpoint_dir=checkpoint_dir)
        if not wav.is_file() or wav.stat().st_size == 0:
            raise RuntimeError('FFmpeg không tạo được file WAV 16 kHz. Kiểm tra quyền ghi thư mục Temp.')
        if progress: progress(80, 1000, 'AAC đã thử phục hồi; cần kiểm tra lời và timecode' if (audio_report or {}).get('recovered') else 'Đã dùng cache PCM; kiểm tra model' if (audio_report or {}).get('cache_hit') else 'Đã trích xuất âm thanh; kiểm tra model')
        original_wav = wav
        from .recognition_director import build_plan
        director = build_plan(recognition_mode, model_size, beam_size, recall_mode, gap_recovery)
        recall_mode = director['audit']
        lean_recovery = recall_mode and director['selective']
        if progress: progress(82,1000, f"Chiến lược {recognition_mode} · Beam {director['options']['beam_size']} · " + ('đối chứng chọn lọc' if recall_mode and director['selective'] else 'đối chứng chuyên sâu' if recall_mode else 'không đối chứng phủ lời'))
        if recall_mode and not lean_recovery:
            filtered_wav = enhance_asr_pcm(original_wav, Path(tmp)/'recall.wav', 'noise_light', cancel)
            bandpass_wav = enhance_asr_pcm(original_wav, Path(tmp)/'recall_band.wav', 'speech_band', cancel)
        elif audio_enhancement not in ('off', 'recall_auto'):
            if progress: progress(85,1000,'Lọc nhiễu trên bản PCM nhận dạng riêng')
            wav = enhance_asr_pcm(original_wav, Path(tmp)/'enhanced.wav', audio_enhancement, cancel)
        # Always require explicitly installed offline weights; never let the
        # transcription engine silently fetch model data over the network.
        from .model_manager import inspect_model
        info = inspect_model(model_size)
        if not info['ready']:
            raise RuntimeError('Mô hình Whisper chưa sẵn sàng: ' + info['path'] +
                               ' | Thiếu: ' + ', '.join(info['missing']))
        from .adaptive_asr import retry_segments
        speech_first = director["speech_first"]
        opts = director["options"]
        model = None
        model_loads = 0
        from .region_model_cache import acquire as acquire_whisper, release as release_whisper_cache
        def release_whisper():
            nonlocal model
            model = None
            release_whisper_cache()
        telemetry = dict(whisper_calls=0, whisper_model_loads=0, whisper_model_cache_hits=0, whisper_acquisition_seconds=0., whisper_load_seconds=0.0, whisper_inference_seconds=0.0, stage_seconds={'prepare':recognition_clock()-task_start})
        recognition_start = recognition_clock()
        if coverage_out is not None:
            coverage_out["recognition_performance"] = telemetry
            coverage_out["recovered_audio"] = bool((audio_report or {}).get("recovered"))
        def ensure_model():
            nonlocal model, model_loads
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy nhận dạng')
            if model is None:
                from .resource_runtime import protect_model_load
                protect_model_load()
                load_start = recognition_clock()
                model, reused = acquire_whisper(WhisperModel, info['path'], opts['cpu_threads'])
                elapsed = recognition_clock()-load_start
                telemetry['whisper_acquisition_seconds'] += elapsed
                if reused:
                    telemetry['whisper_model_cache_hits'] += 1
                else:
                    model_loads += 1
                    telemetry['whisper_model_loads'] = model_loads
                    telemetry['whisper_load_seconds'] += elapsed
            return model
        class SessionModel:
            def transcribe(self, *args, **kwargs):
                engine = ensure_model()
                telemetry["whisper_calls"] += 1
                start = recognition_clock()
                try:
                    rows, details = engine.transcribe(*args, **kwargs)
                finally:
                    telemetry["whisper_inference_seconds"] += recognition_clock()-start
                def measured_rows():
                    iterator = iter(rows)
                    while True:
                        start = recognition_clock()
                        try: row = next(iterator)
                        except StopIteration: return
                        finally: telemetry["whisper_inference_seconds"] += recognition_clock()-start
                        yield row
                return measured_rows(), details
        session_model = SessionModel()
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy nhận dạng')
        if progress: progress(100, 1000, 'Đang nhận dạng âm thanh')
        from .asr_recovery import glossary_options, recover_gaps, verify_recovered
        from .chinese_asr import VERIFIERS
        if gap_verifier not in ("none", *VERIFIERS):
            raise ValueError("Engine kiểm chứng không hợp lệ")
        hints = glossary_options(glossary)
        import wave
        with wave.open(str(wav), 'rb') as stream:
            duration = stream.getnframes() / max(1, stream.getframerate())
        from .unified_verification import VerificationDirector
        from .inference_director import InferenceDirector
        inference = InferenceDirector(duration, director["selective"], cancel, high_recall=bool(rescan_gaps and lean_recovery))
        if inference_session is not None: inference_session['director']=inference
        verification = VerificationDirector(duration, director["selective"], cancel, inference=inference)
        telemetry["optional_inference"] = inference.report
        if coverage_out is not None: coverage_out["unified_verification"] = verification.report
        from .asr_checkpoint import checkpoint_path as raw_checkpoint_path, AudioFingerprintSession, load_stage, save_stage, rows_digest, prune_cache
        fingerprints = AudioFingerprintSession(tmp, telemetry)
        from functools import partial
        checkpoint_path = partial(raw_checkpoint_path, fingerprints=fingerprints)
        phase_started = recognition_clock()
        acoustic_report = {} if recognition_mode in ("adaptive", "batch") and speech_first else None
        speech_spans = None
        boundaries = []
        speaker_turns = []
        vad_evidence = []
        sherpa_evidence = []
        if speech_first:
            from .speech_first import scan, plan, transcribe, uncovered, RATE, speaker_evidence, union
            from .speech_map_cache import scan_cached
            speech_spans, sample_count = scan_cached(scan, wav, vad_options(sensitivity), cancel, phase_progress(progress, 100, 150, measured=True), checkpoint_dir=checkpoint_dir, fingerprints=fingerprints, acoustic_report=acoustic_report, telemetry=telemetry.setdefault('speech_map_cache', {}))
            if (recall_mode and not lean_recovery) or audio_enhancement not in ("off", "recall_auto"):
                original_spans, original_count = scan_cached(scan, filtered_wav if recall_mode else original_wav, vad_options(sensitivity), cancel, checkpoint_dir=checkpoint_dir, fingerprints=fingerprints, telemetry=telemetry.setdefault('speech_map_alternate_cache', {}))
                if original_count != sample_count: raise RuntimeError("Sai số mẫu ASR")
                speech_spans = union(speech_spans + original_spans)
            if visual_regions and recognition_mode in ('adaptive','batch'):
                from .dynamic_visual import confirm_visual_hints
                speech_spans, visual_report=confirm_visual_hints(wav,speech_spans,visual_regions,vad_options(sensitivity),cancel)
                if acoustic_report is not None: acoustic_report['visual_guidance']=visual_report
                if coverage_out is not None: coverage_out['visual_guidance']=visual_report
            vad_evidence = list(speech_spans)
            if recognition_mode == 'speech_first_speaker':
                from .speaker_diarization import diarize_video
                # Use the decoded PCM as the source, so all times refer to one clock.
                # The existing Sherpa worker applies its own analysis filter and cache.
                region = [(0,round(duration*1000))]
                release_whisper()  # Sherpa may need the same RAM budget.
                speaker_turns = diarize_video(str(original_wav), cues=region, backend='sherpa_onnx', cancel=cancel, progress=phase_progress(progress,150,200))
                extra,boundaries = speaker_evidence(speaker_turns,sample_count)
                sherpa_evidence = list(extra)
                speech_spans = union(speech_spans+extra)
        telemetry['stage_seconds']['speech_map'] = recognition_clock()-phase_started
        phase_started = recognition_clock()
        folder = checkpoint_path(checkpoint_dir, wav, info['path'], [language, sensitivity, opts, hints, recognition_mode, speech_spans, boundaries, "rc246-acoustic", director] + ([audio_enhancement] if audio_enhancement != "off" else []), cancel) if checkpoint_dir is not None else None
        if folder is not None: prune_cache(checkpoint_dir, folder)
        cached = load_stage(folder, 'primary', duration)
        segments = None
        if recognition_mode == "batch" and speech_first:
            telemetry["batch_primary"] = dict(status="skipped", reason="speech_first_preserved")
        if cached is not None:
            raw, detected_language = cached
            if recognition_mode == "batch": telemetry["batch_primary"] = dict(status="checkpoint", reason="primary_cache_hit")
            if acoustic_report is not None: acoustic_report["primary_checkpoint_hit"]=True
            if progress: progress(750,1000,'Tiếp tục từ checkpoint nhận dạng chính')
        elif speech_first and speech_spans:
            raw, detected_language = transcribe(session_model, wav, plan(speech_spans, sample_count, boundaries=boundaries), language, opts, hints, cancel, phase_progress(progress, 200, 750, measured=True), checkpoint_folder=folder, **({"acoustic_report":acoustic_report} if acoustic_report is not None else {}))
            save_stage(folder, 'primary', raw, detected_language, duration)
        else:
            if speech_first:
                import logging
                logging.getLogger(__name__).warning('Speech-First không tìm được vùng lời nói; chạy nhận dạng Whisper thông thường')
            primary_options = dict(language=None if language == 'auto' else language,
                vad_filter=True, vad_parameters=vad_options(sensitivity),
                beam_size=opts['beam_size'], patience=opts['patience'], word_timestamps=True,
                temperature=0.0, hallucination_silence_threshold=2.0,
                condition_on_previous_text=False, **hints)
            recognition_progress = phase_progress(progress, 200 if speech_first else 100, 750, measured=True)
            batched = None
            if recognition_mode == 'batch' and not speech_first and not return_words:
                from .adaptive_batch import primary_batch
                batched = primary_batch(ensure_model(), str(wav), primary_options,
                    model=model_size, duration=duration, threads=opts['cpu_threads'],
                    cancel=cancel, progress=recognition_progress, telemetry=telemetry)
                if batched is None:
                    from .resource_runtime import protect_model_load
                    protect_model_load(recover=True)
                    if recognition_progress:
                        recognition_progress(0,duration,'ASR theo lô không phù hợp · chuyển nhận dạng tuần tự')
            if batched is None:
                segments, asr_info = session_model.transcribe(str(wav), **primary_options)
            else:
                segments, asr_info = batched
            def tracked():
                for segment in segments:
                    if cancel is not None and cancel.is_set():
                        raise InterruptedError('Tác vụ nhận dạng đã bị hủy')
                    if progress:
                        recognition_progress(segment.end, duration, 'Nhận dạng theo thời lượng âm thanh')
                    yield segment
            raw = list(tracked())
            detected_language = asr_info.language
            save_stage(folder, 'primary', raw, detected_language, duration)
        if evidence_stamp is not None and not return_words and wav == original_wav and not (audio_report or {}).get('recovered'):
            primary_words = capture_words(raw)
        telemetry['stage_seconds']['primary'] = recognition_clock()-phase_started
        phase_started = recognition_clock()
        # Optional high-recall pass: VAD only on previously unmapped gaps.
        # Newly discovered speech goes through the existing bounded recovery queue.
        gap_scan_report=None
        if rescan_gaps and gap_recovery and speech_first and not return_words and not (audio_report or {}).get('recovered'):
            from .dialogue_recovery import scan_gaps_pcm
            from .speech_first import union
            try:
                preliminary=[Cue(max(0,round(s.start*1000)),min(round(duration*1000),round(s.end*1000)),s.text)
                             for s in raw if s.text.strip() and 0<=s.start<s.end<=duration+.001]
                # Progress uses an indeterminate message here: do not regress the primary ASR progress.
                if progress: progress(750,1000,'Quét bù VAD nhạy cao trong khoảng chưa có bằng chứng')
                from .recognition_rescan_cache import scan_cached as cached_rescan
                scan_result=cached_rescan(scan_gaps_pcm,original_wav,preliminary,speech_spans or (),checkpoint_dir=checkpoint_dir,cancel=cancel,telemetry=telemetry.setdefault('automatic_gap_vad_cache',{}))
                prior=speech_spans or []
                speech_spans=union(prior+scan_result['speech_spans'])
                gap_scan_report={k:v for k,v in scan_result.items() if k!='speech_spans'}
                gap_scan_report['status']='completed'
                reused_rescan=telemetry.get('automatic_gap_vad_cache',{}).get('status')=='hit'
                gap_scan_report['vad_calls_new']=0 if reused_rescan else scan_result.get('vad_calls',0)
                gap_scan_report['pcm_read_samples_new']=0 if reused_rescan else scan_result.get('pcm_read_samples',0)
                gap_scan_report['new_spans']=len(scan_result['speech_spans'])
                gap_scan_report['added_seconds']=(sum(b-a for a,b in speech_spans)-sum(b-a for a,b in prior))/16000
            except InterruptedError: raise
            except Exception as exc:
                import logging
                logging.getLogger(__name__).warning('Quét bù VAD không hoàn tất',exc_info=True)
                gap_scan_report={'status':'failed','error_type':type(exc).__name__}
            telemetry['gap_scan']=gap_scan_report

        if not lean_recovery and (recognition_mode in ('adaptive', 'batch', 'precise', 'speech_first', 'speech_first_speaker') or (recognition_mode == 'balanced' and recall_mode)):
            from .recognition_agreement import POLICY as agreement_policy
            primary_key = rows_digest(raw,duration) if folder is not None else None
            from .adaptive_asr import RETRY_PLANNING_POLICY
            if primary_key is not None: primary_key = agreement_policy+':'+RETRY_PLANNING_POLICY+':'+primary_key
            retried = load_stage(folder, 'retry-rc727', duration, upstream=primary_key, include_route=True) if cached is not None and primary_key is not None else None
            if retried is not None and retried[1] == detected_language and isinstance(retried[2],str) and retried[2].startswith('deferred:') and retried[2][9:].isascii() and retried[2][9:].isdigit():
                raw = retried[0]
                telemetry['retry_selection']={'checkpoint_hit':True,'deferred':int(retried[2][9:])}

                if progress: progress(800,1000,'Tiếp tục từ checkpoint kiểm chứng câu')
            else:
                retried=None
                retry_report={}
                raw = retry_segments(session_model, wav, raw, detected_language, opts, duration, cancel, phase_progress(progress, 750, 800, measured=True), hints=hints, inference=inference, report=retry_report)
                telemetry['retry_selection']=retry_report
                if not retry_report.get('budget_denied') and not retry_report.get('shared_budget_limited'):
                    save_stage(folder if primary_key is not None else None, 'retry-rc727', raw, detected_language, duration, upstream=primary_key, route='deferred:'+str(retry_report.get('deferred',0)))
            if gap_recovery and not return_words and not recall_mode:
                original = list(raw)
                gap_info = None
                gap_folder = None
                from .chinese_asr import resolve_gap_verifier
                effective_verifier, gap_info, warning = resolve_gap_verifier(gap_verifier, detected_language)
                if warning:
                    import logging
                    logging.getLogger(__name__).warning(warning)
                    if progress: progress(800,1000,warning)
                upstream=rows_digest(original,duration) if folder is not None else None
                if folder is not None and upstream is not None:
                    verifier_key = checkpoint_path(folder, wav, gap_info['path'], [effective_verifier, detected_language], cancel, engine='sherpa-onnx').name if gap_info else 'none'
                    import hashlib
                    gap_folder = folder / ('gap-'+hashlib.sha256(('rc1010-gap-v1:'+verifier_key+upstream).encode()).hexdigest()[:32])
                from .recognition_recovery_state import gap_aggregate_scope
                aggregate_scope=gap_aggregate_scope(agreement_policy,speech_spans if speech_first else None,gap_scan_report)
                gap_cached = load_stage(gap_folder, 'verified', duration, upstream=aggregate_scope) if aggregate_scope is not None and retried is not None and not warning and not telemetry['retry_selection'].get('deferred') else None
                if gap_cached is not None and gap_cached[1] == detected_language:
                    raw = gap_cached[0]
                    telemetry['gap_recovery']={'status':'checked','checkpoint_hit':1,'deferred':0,'unresolved':0}
                    if progress: progress(850,1000,'Tiếp tục từ checkpoint phục hồi khoảng trống')
                else:
                    gap_report={}
                    telemetry['gap_recovery']=gap_report
                    if warning:
                        telemetry['gap_verifier']={'status':'unavailable'}
                    raw = recover_gaps(session_model, wav, raw, detected_language, duration, opts, cancel=cancel, progress=phase_progress(progress, 800, 835), fraction=.3 if recognition_mode in ("precise", "speech_first", "speech_first_speaker") else .15, inference=inference, report=gap_report, checkpoint=gap_folder, max_candidates=16 if recognition_mode in ("precise", "speech_first", "speech_first_speaker") else 8, **({"speech_spans":speech_spans} if speech_first and speech_spans else {}))
                    if effective_verifier != "none" and len(raw)>len(original):
                        from .chinese_asr import create_recognizer
                        # Recheck availability after a potentially long Whisper pass.
                        effective_verifier, verification_info, warning = resolve_gap_verifier(effective_verifier, detected_language)
                        if warning:
                            import logging
                            logging.getLogger(__name__).warning(warning)
                            if progress: progress(835,1000,warning)
                            # An admitted independent verifier disappeared mid-task.
                            # Preserve original rows; do not publish unverified additions.
                            telemetry['gap_verifier']={'status':'unavailable','unresolved':len(raw)-len(original)}
                            raw=original
                            gap_folder = None
                        else:
                            segments = None; release_whisper()
                            import gc
                            gc.collect()
                            from .recognition_performance import LazyEngine
                            verifier = LazyEngine(lambda: create_recognizer(effective_verifier, detected_language, verification_info["path"]))
                            verifier_report={}
                            # Revalidate the identity after the long Whisper pass.
                            if gap_folder is not None and checkpoint_path(folder, wav, verification_info['path'], [effective_verifier, detected_language], cancel, engine='sherpa-onnx').name != verifier_key:
                                gap_folder=None
                            telemetry['gap_verifier']=verifier_report
                            raw = verify_recovered(raw, original, wav, verifier, cancel=cancel, progress=phase_progress(progress, 835, 850, measured=True), inference=inference, report=verifier_report, checkpoint=gap_folder, language=detected_language)
                            if verifier_report.get('budget_denied'): gap_folder=None
                            del verifier
                    from .recognition_recovery_state import can_publish_gap_checkpoint
                    if aggregate_scope is not None and can_publish_gap_checkpoint(gap_report, telemetry.get('retry_selection',{}), telemetry.get('gap_verifier')):
                        save_stage(gap_folder, "verified", raw, detected_language, duration, upstream=aggregate_scope)
        recall_report = None
        convergence=None
        if recall_mode:
            from .coverage_asr import audit_coverage
            pending=[]
            stereo=None
            stereo_status="Không có nguồn stereo tương thích"
            if not lean_recovery and not (audio_report or {}).get('recovered'):
                try:
                    from .stereo_recovery import prepare_stereo
                    stereo=prepare_stereo(video,original_wav,Path(tmp)/'recall_stereo.wav',cancel)
                    if stereo: stereo_status="Sẵn sàng kiểm chứng hai kênh"
                except InterruptedError: raise
                except Exception as exc: stereo_status=str(exc)
            recall_checkpoint=None
            if checkpoint_dir is not None and not (audio_report or {}).get('recovered'):
                digest = fingerprints.digest
                recall_checkpoint=checkpoint_path(checkpoint_dir,original_wav,info['path'],['rc1082-lexical-visual-recall',director,detected_language,opts,hints,rows_digest(raw,duration),speech_spans]+([visual_evidence] if visual_evidence else []) if lean_recovery else ['rc1073-lexical-recall',director,detected_language,opts,hints,digest(filtered_wav,cancel),digest(bandpass_wav,cancel),digest(stereo,cancel) if stereo else None],cancel)
                prune_cache(checkpoint_dir,recall_checkpoint)
            from time import perf_counter
            recall_started=perf_counter()
            if lean_recovery:
                if rescan_gaps:
                    from .recovery_convergence import Convergence, pending_windows, reconcile_independent
                    convergence=Convergence(speech_spans,raw)
                from .pipeline_recovery import recover_selectively
                stereo_status='Không tạo bản stereo toàn nguồn trong chế độ chọn lọc'
                raw, recall_report = recover_selectively(session_model, original_wav, raw, detected_language, duration, opts, speech_spans, cancel=cancel, progress=phase_progress(progress,750,835), hints=hints, pending=pending, checkpoint=recall_checkpoint, inference=inference, visual_evidence=visual_evidence, high_recall=rescan_gaps, adaptive_gaps=bool(rescan_gaps), internal_audit=True, omission_preflight=True, contextual_native_retry=True, context_boundary_guard=True)
            else:
                raw, recall_report = audit_coverage(session_model, original_wav, filtered_wav, raw, detected_language, duration, opts, cancel=cancel, progress=phase_progress(progress,800,835), bandpass=bandpass_wav, hints=hints, pending=pending, stereo=stereo, checkpoint=recall_checkpoint, contextual=True, adaptive=True, selective=director["selective"], verification=verification, **({"priority_spans":speech_spans} if acoustic_report is not None else {}))
            if convergence is not None:convergence.observe('whisper_recovery',raw)
            recall_report["whisper_audit_seconds"]=perf_counter()-recall_started
            if recall_checkpoint is not None: prune_cache(checkpoint_dir,recall_checkpoint)
            recall_report["stereo_status"]=stereo_status
            from .recall_verifier import select_verifier, confirm_pending, select_pending
            recall_report.update(independent_checked=0, independent_recovered=0, independent_engine="none")
            if pending and (not lean_recovery or gap_verifier != "none"):
                engine, verifier_info = select_verifier(detected_language, gap_verifier)
                selected_pending = []
                if verifier_info is not None:
                    selected_pending, deferred_pending = select_pending(pending, raw, verification, recall_report, speech_spans=speech_spans)
                    recall_report["independent_budget_deferred"] = len(deferred_pending)
                    if convergence is not None:
                        recall_report['independent_pending_windows']=pending_windows(deferred_pending)
                        recall_report['independent_budget_remaining']=len(recall_report['independent_pending_windows'])
                if selected_pending:
                    segments = None; release_whisper()
                    import gc
                    gc.collect()
                    from .chinese_asr import create_recognizer
                    from .recognition_performance import LazyEngine
                    verifier = LazyEngine(lambda: create_recognizer(engine, detected_language, verifier_info["path"]))
                    recall_report["independent_engine"] = engine
                    evidence_folder=None
                    if recall_checkpoint is not None:
                        evidence_folder=checkpoint_path(checkpoint_dir,original_wav,verifier_info["path"],["rc129-independent",engine,detected_language],cancel,engine="sherpa-onnx")
                    started=perf_counter()
                    raw = confirm_pending(raw, selected_pending, original_wav, verifier, recall_report, cancel=cancel, progress=phase_progress(progress,835,850), checkpoint=evidence_folder, inference=inference, adaptive=verification.selective, verification=verification, deferred=deferred_pending, speech_spans=speech_spans)
                    recall_report["independent_stage_seconds"]=perf_counter()-started
                    del verifier
                else:
                    recall_report["independent_status"] = "Không có model kiểm chứng tương thích; giữ vùng nghi vấn" if verifier_info is None else "Không còn vùng đủ điều kiện hoặc ngân sách đối chứng"
        if convergence is not None:
            # No compatible verifier (or user disabled it): retain unverified work
            # as review evidence, not as a promise of an executable checkpoint.
            if pending and 'independent_pending_windows' not in recall_report:
                recall_report['independent_review_windows']=pending_windows(pending)
                recall_report['independent_status']='Đối chứng không khả dụng hoặc chưa bật; cần duyệt'
            convergence.observe('independent_verification',raw)
        telemetry['stage_seconds']['recovery'] = recognition_clock()-phase_started
        phase_started = recognition_clock()
        if progress: progress(850, 1000, "Kiểm tra kết quả nhận dạng")
        if cancel is not None and cancel.is_set():
            raise InterruptedError("Đã hủy nhận dạng")
        if return_words:
            from .vietnamese_alignment import from_whisper_words
            if cancel is not None and cancel.is_set():
                raise InterruptedError("Đã hủy căn chỉnh")
            return from_whisper_words(s for s in raw if getattr(s, "avg_logprob", 0) >= -1 and getattr(s, "no_speech_prob", 0) < .6)
        if independent_report:
            segments = None; release_whisper()
            import gc
            gc.collect()
            if consensus:
                from .asr_consensus import apply_consensus
                raw = apply_consensus(original_wav,raw,detected_language,independent_report,cancel=cancel,progress=phase_progress(progress,850,900),checkpoint_dir=checkpoint_dir)
            else:
                from .emotional_dubbing import review_asr
                review_asr(original_wav,raw,detected_language,independent_report,cancel=cancel,progress=phase_progress(progress,850,900))
        if alignment_mode in ("precise", "ctc"):
            from .precision_asr import reject_silent_segments, split_word_segments
            if not recall_mode: raw = reject_silent_segments(raw, original_wav, cancel)
            if not speech_first:
                raw = list(split_word_segments(raw, protect_fragments=True))
        sentence_report = None
        if speech_first:
            from .semantic_speech import reconstruct
            raw, sentence_report = reconstruct(raw, speaker_turns, cancel)
        source_edges = {}
        cues = clean_transcription_segments(raw, duration, source_edges=source_edges)
        before_alignment = list(cues)
        timing_report = {}
        ctc_outcomes = {}
        shared_ctc = None
        def get_ctc(path):
            nonlocal shared_ctc
            from .ctc_alignment import LocalCTC
            from .recognition_performance import LazyEngine
            if shared_ctc is None:
                shared_ctc = LazyEngine(lambda: LocalCTC(path))
            return lambda pcm, text: verification.align(shared_ctc, pcm, text, explicit=alignment_mode == "ctc")
        if alignment_mode == 'ctc':
            if (detected_language if language == 'auto' else language) != 'zh':
                raise ValueError('CTC hiện chỉ hỗ trợ tiếng Trung')
            from .ctc_alignment import LocalCTC, refine_ctc
            from .model_manager import app_root
            # Release Whisper before loading the independent acoustic model.
            segments = None
            release_whisper()
            import gc
            gc.collect()
            # refine_ctc has a legacy 850–980 progress range; map to this stage.
            alignment_progress = phase_progress(progress,900,960)
            cues = refine_ctc(cues, original_wav, get_ctc(app_root()/'models'/'alignment'/'zh'), cancel=cancel, report=ctc_outcomes, progress=(lambda d,t,m: alignment_progress(d-850,130,m)) if alignment_progress else None)
        else:
            boundary_report = {}
            cues = refine_cues_with_audio(cues, original_wav, alignment_mode, cancel,
                                          speech_spans=speech_spans or (), report=boundary_report, source_edges=source_edges)
            timing_report['speech_boundary_precision'] = boundary_report
            if alignment_mode == 'precise':
                from .timecode_intelligence import select_ctc_regions, ctc_boundary_margins
                margins = ctc_boundary_margins(boundary_report)
                from .recovery_decision import matching_cues, review_margins
                timing_candidates=(recall_report or {}).get('timing_review_candidates', [])
                review_rows, unmatched = matching_cues(before_alignment,timing_candidates)
                margins = review_margins(before_alignment,cues,timing_candidates,margins)
                timing_report.update(recovery_timing_candidates=len(timing_candidates), recovery_timing_matched=len(review_rows), recovery_timing_unmatched=unmatched)
                selection_report = {}
                selected, deferred = select_ctc_regions(before_alignment, cues, speech_spans or (), margins=margins, boundary_report=boundary_report, timing_review=review_rows, selection_report=selection_report)
                planned = set(selected)
                # Reserve the full adaptive context before model inference.
                selected_list, budget_deferred = verification.select("ctc_timing", sorted(selected), lambda i: (max(0,cues[i].start_ms-margins.get(i,(500,500))[0])/1000, min(duration*1000,cues[i].end_ms+margins.get(i,(500,500))[1])/1000), priority=lambda i: max(max(margins.get(i,(0,0))), 350 if i in review_rows else 0))
                selected = set(selected_list)
                timing_report["ctc_selection"] = dict(selection_report, budget_deferred=sorted(planned-selected), selected=sorted(selected), review_not_ranked=sorted(set(review_rows)-set(selection_report["ranked"])))
                timing_report.update(ctc_selected=len(selected), ctc_deferred=deferred+len(budget_deferred), ctc_status='not_needed')
                if selected and (detected_language if language == 'auto' else language) == 'zh':
                    from .ctc_alignment import require_model, refine_ctc
                    from .model_manager import app_root
                    try:
                        path = require_model(app_root()/'models'/'alignment'/'zh')
                        segments = None; release_whisper()
                        import gc
                        gc.collect()
                        prior = list(cues)
                        ap = phase_progress(progress,900,960)
                        cues = refine_ctc(cues, original_wav, get_ctc(path), selected=selected, margins=margins, cancel=cancel, report=ctc_outcomes, progress=(lambda d,t,m: ap(d-850,130,m)) if ap else None)
                        timing_report.update(ctc_status='completed', ctc_changed=sum(a!=b for a,b in zip(prior,cues)))
                    except InterruptedError:
                        raise
                    except Exception as exc:
                        shared_ctc = None
                        timing_report['ctc_status'] = str(exc)
                elif selected:
                    timing_report['ctc_status'] = 'unsupported_language'

        if cancel is not None and cancel.is_set():
            raise InterruptedError("Đã hủy nhận dạng")
        if speech_first and speaker_turns:
            from .semantic_speech import guard_alignment
            cues, rejected = guard_alignment(before_alignment, cues, speaker_turns)
            sentence_report["alignment_rejected"] = rejected
        if ctc_outcomes:
            from .ctc_alignment import summarize_outcomes
            timing_report['ctc_outcomes'] = summarize_outcomes(ctc_outcomes,cues)
        timing_report.update(start_changed=sum(a.start_ms!=b.start_ms for a,b in zip(before_alignment,cues)) if len(before_alignment)==len(cues) else None, end_changed=sum(a.end_ms!=b.end_ms for a,b in zip(before_alignment,cues)) if len(before_alignment)==len(cues) else None)
        if convergence is not None:convergence.observe('cue_alignment',cues,cues=True)
        if recall_report is not None and any(r.get('reason')=='independent_only_no_verified_timecode' for r in recall_report['unresolved']):
            recall_report['ctc_recovered']=0
            if detected_language == 'zh':
                from .ctc_alignment import LocalCTC, require_model
                from .model_manager import app_root
                from .recall_alignment import recover_aligned
                try:
                    ctc_path=require_model(app_root()/'models'/'alignment'/'zh')
                    segments = None; release_whisper()
                    import gc
                    gc.collect()
                    from .recognition_performance import LazyEngine
                    aligner=get_ctc(ctc_path)
                    evidence_folder=None
                    if recall_checkpoint is not None:
                        evidence_folder=checkpoint_path(checkpoint_dir,original_wav,ctc_path,["rc183-ctc-pcm16",detected_language],cancel,engine="onnxruntime")
                    started=perf_counter()
                    eligible = [r for r in recall_report["unresolved"] if r.get("reason")=="independent_only_no_verified_timecode"]
                    chosen, deferred_items = verification.select("ctc_recovery", eligible, lambda r: (r["start"],r["end"]))
                    recall_report["ctc_budget_deferred"] = len(deferred_items)
                    cues=recover_aligned(cues, original_wav, recall_report, aligner, cancel=cancel, checkpoint=evidence_folder, progress=phase_progress(progress,960,975), allowed=chosen, speech_spans=speech_spans)
                    recall_report["ctc_stage_seconds"]=perf_counter()-started
                    del aligner
                    recall_report['ctc_status']='completed'
                except InterruptedError:
                    raise
                except Exception as exc:
                    import logging
                    logging.getLogger(__name__).warning('Không thể phục hồi ứng viên bằng CTC',exc_info=True)
                    recall_report['ctc_status']=str(exc)
            else:
                recall_report['ctc_status']='CTC cục bộ hiện chỉ hỗ trợ tiếng Trung'
        if convergence is not None:convergence.observe('ctc_recovery',cues,cues=True)
        if recall_report is not None and recall_report.get('possible_omissions'):
            recall_report['omission_recovered']=0
            candidates=recall_report['possible_omissions']
            if recall_report.get('native_insertion_policy'):
                candidates=[r for r in candidates if r.get('native_anchor_status')=='native_anchor_agreement' and r.get('native_anchors')]
                recall_report['omission_native_review_only']=len(recall_report['possible_omissions'])-len(candidates)
            if not candidates:
                recall_report['omission_status']='Chưa có bằng chứng vị trí từ thiếu; giữ để duyệt'
            elif detected_language == 'zh':
                try:
                    from .ctc_alignment import LocalCTC, require_model
                    from .model_manager import app_root
                    from .recognition_performance import LazyEngine
                    from .omission_recovery import recover_omissions
                    ctc_path=require_model(app_root()/'models'/'alignment'/'zh')
                    segments = None; release_whisper()
                    import gc
                    gc.collect()
                    aligner=get_ctc(ctc_path)
                    evidence_folder=None
                    if recall_checkpoint is not None:
                        evidence_folder=checkpoint_path(checkpoint_dir,original_wav,ctc_path,["rc183-ctc-pcm16",detected_language],cancel,engine='onnxruntime')
                    started=perf_counter()
                    chosen, deferred_items = verification.select("ctc_omissions", candidates, lambda r: (r.get("start",0),r.get("end",0)))
                    recall_report["omission_budget_deferred"] = len(deferred_items)
                    cues=recover_omissions(cues,original_wav,recall_report,aligner,cancel=cancel,checkpoint=evidence_folder,progress=phase_progress(progress,975,990),allowed=chosen)
                    recall_report['omission_stage_seconds']=perf_counter()-started
                    recall_report['omission_status']='completed'
                    del aligner
                except InterruptedError:
                    raise
                except Exception as exc:
                    import logging
                    logging.getLogger(__name__).warning('Không thể phục hồi nội dung bằng CTC',exc_info=True)
                    recall_report['omission_status']=str(exc)
            else:
                recall_report['omission_status']='CTC cục bộ hiện chỉ hỗ trợ tiếng Trung'
        if convergence is not None:
            convergence.observe('final_after_omissions',cues,cues=True)
            reconcile_independent(recall_report,cues,cues=True)
            recall_report['convergence']=convergence.finish(recall_report)
        # Audit the actual final cues, after CTC, speaker guard and recovery.
        if alignment_mode != 'fast' and coverage_out is not None and not isinstance(coverage_out, InternalCoverage):
            from .final_timing_audit import audit_final_timing
            timing_report['final_timing_audit'] = audit_final_timing(cues, original_wav, speech_spans or (), cancel=cancel)
        shared_ctc = None
        telemetry["recognition_seconds_after_audio_preparation"] = recognition_clock()-recognition_start
        telemetry["stage_seconds"]["postprocess_alignment"] = recognition_clock()-phase_started
        telemetry["total_seconds_before_report"] = recognition_clock()-task_start
        if coverage_out is not None: coverage_out["timecode_intelligence"] = timing_report
        if speech_spans is not None:
            import logging
            missing=uncovered(speech_spans, [SimpleNamespace(start=c.start_ms/1000,end=c.end_ms/1000,text=c.text) for c in cues])
            coverage = {'schema':1,'sample_rate':RATE,'speech_spans':speech_spans,'initial_speech_evidence':vad_evidence,'sherpa_evidence':sherpa_evidence,'speaker_turns':[vars(t) for t in speaker_turns],'uncovered':missing,'minimum_uncovered_ms':200,'duration_seconds':duration, 'map_empty':not speech_spans, 'mode':recognition_mode,'sentence_reconstruction':sentence_report}
            if acoustic_report is not None: coverage['acoustic_intelligence'] = acoustic_report
            if gap_scan_report is not None: coverage['gap_scan']=gap_scan_report
            coverage['timecode_intelligence'] = timing_report
            coverage['audio_enhancement'] = audio_enhancement
            coverage['director'] = dict(director, whisper_model_loads=model_loads)
            coverage['recognition_performance'] = telemetry
            coverage['unified_verification'] = verification.report
            if recall_report is not None:
                coverage['recall_audit'] = recall_report
                if 'adaptive_budget' in recall_report:
                    recall_report['final_coverage']={'uncovered_regions':len(missing),
                        'uncovered_seconds':round(sum(b-a for a,b in missing)/RATE,3),
                        'scope':'VAD coverage, not confirmed missing words'}
            coverage['recovered_audio'] = bool((audio_report or {}).get('recovered'))
            from .recognition_outcome import classify
            coverage['recognition_outcome']=classify(cues,coverage)
            if coverage_out is not None:
                coverage_out.update(coverage)
            if folder is not None:
                from .autonomous import atomic_json
                try:
                    atomic_json(folder/'coverage.json', coverage)
                except OSError:
                    logging.getLogger(__name__).warning('Không lưu được báo cáo vùng thoại',exc_info=True)
            if coverage_quality_dir is not None:
                from .quality_center import record
                try:
                    issues=[(0,'warning',f'Vùng lời nói chưa có phụ đề: {a/RATE:.3f} – {b/RATE:.3f} giây') for a,b in missing[:200]]
                    if len(missing)>200: issues.append((0,'info',f'Còn {len(missing)-200} vùng; xem coverage.json khi bật cache'))
                    if recall_report is not None:
                        issues.append((0,'info',f"Kiểm chứng chọn lọc: {len(recall_report.get('deferred_confident',[]))} câu hoãn kiểm chứng, {len(recall_report.get('digital_silence_skipped',[]))} vùng PCM bằng 0; không xác nhận đủ lời."))
                        for item in (recall_report['unresolved'] + recall_report['uncertain_existing'])[:200]:
                            issues.append((0,'warning',f"Đối chứng chưa thống nhất: {item['start']:.3f} – {item['end']:.3f} giây"))
                        for item in recall_report.get("possible_omissions", [])[:200]:
                            issues.append((0,"warning",f"Nghi thiếu từ: {item['start']:.3f} – {item['end']:.3f} giây · {item['original']} → {item['candidate']}"))
                    if not speech_spans: issues.append((0,'warning','Không có bản đồ vùng lời nói; đã dùng Whisper thông thường.'))
                    record(coverage_quality_dir,'Speech-First coverage',video,issues,{'cue_count':len(cues),'region_count':len(speech_spans),'uncovered_count':len(missing),'uncovered_seconds':round(sum(b-a for a,b in missing)/RATE,3),'map_empty':not speech_spans,'speaker_turn_count':len(speaker_turns),'sentence_reconstruction':sentence_report},scope='speech coverage before OCR fusion; not CER or confirmed missing dialogue')
                except Exception:
                    logging.getLogger(__name__).warning('Không lưu được báo cáo chất lượng Speech-First',exc_info=True)
            logging.getLogger(__name__).info('Speech-First: %d vùng lời nói nghi vấn chưa phủ >=200ms: %s', len(missing), [(round(a/RATE,3),round(b/RATE,3)) for a,b in missing[:200]])
            if progress: progress(990,1000,f'Speech-First: {len(missing)} vùng lời nói cần kiểm tra (xem log)')
        elif progress: progress(990, 1000, "Đã kiểm tra timecode")
        if primary_words and evidence_stamp == evidence_key(video, language, model_size, beam_size, sensitivity):
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy nhận dạng')
            alignment_evidence.update(key=evidence_stamp, words=primary_words)
            save_words(checkpoint_dir, evidence_stamp, primary_words)
        return cues


def clean_transcription_segments(segments, duration=None, *, source_edges=None):
    """Convert ASR segments to ordered, non-empty, non-overlapping subtitle cues."""
    from .precision_asr import valid_interval, word_bounds
    cues = []
    for seg in segments:
        text = re.sub(r'\s+', ' ', seg.text).strip()
        if not text or not valid_interval(seg.start, seg.end):
            continue
        start, end = word_bounds(seg)
        start_ms = max(0, round(start * 1000))
        end_ms = round(end * 1000)
        if duration is not None:
            end_ms = min(end_ms, round(duration * 1000))
        if end_ms <= start_ms:
            continue
        if cues and start_ms < cues[-1].end_ms:
            if end_ms <= cues[-1].end_ms:
                from dataclasses import replace
                if text.casefold() != cues[-1].text.casefold():
                    cues[-1] = replace(cues[-1], text=cues[-1].text + "\n" + text)
                    if source_edges is not None: source_edges.pop(len(cues)-1, None)
                continue
            start_ms = cues[-1].end_ms
        # Suppress exact repetitions at near-identical times, common with music.
        if cues and text.casefold() == cues[-1].text.casefold() and start_ms - cues[-1].end_ms < 350 and (getattr(seg, "avg_logprob", -2) < -1 or getattr(seg, "no_speech_prob", 0) > .6):
            continue
        if source_edges is not None:
            lo, hi = getattr(seg, 'source_start', seg.start), getattr(seg, 'source_end', seg.end)
            if valid_interval(lo, hi):
                source_edges[len(cues)] = (max(0, round(lo*1000)), min(round(hi*1000), round(duration*1000)) if duration is not None else round(hi*1000))
        cues.append(Cue(start_ms, end_ms, text))
    return cues


def shift_cues(cues, offset_ms: int):
    """Apply an explicit, uniform A/V correction without changing cue text.

    Positive values delay captions. Negative values advance them. Existing
    overlap gaps are preserved when possible; start times never go negative.
    """
    offset_ms = int(offset_ms)
    return [Cue(max(0, c.start_ms + offset_ms),
                max(max(0, c.start_ms + offset_ms) + 1, c.end_ms + offset_ms),
                c.text, c.x, c.y, c.karaoke, c.speaker) for c in cues]


def offline_language_status(source: str, target: str):
    """Check installed translation routes without downloading anything."""
    try:
        from argostranslate import translate
    except ImportError:
        return False, 'Chưa cài argostranslate. Chạy uv sync --extra subtitle_offline.'
    languages = translate.get_installed_languages()
    src = next((x for x in languages if x.code == source), None)
    dst = next((x for x in languages if x.code == target), None)
    if not src or not dst:
        return False, f'Thiếu gói ngôn ngữ {source} hoặc {target}. Hãy cài mô hình Argos phù hợp.'
    try:
        engine = src.get_translation(dst)
        if engine is None or engine.__class__.__name__ == 'IdentityTranslation':
            return False, f'Không có đường dịch {source} → {target}.'
    except Exception as exc:
        return False, f'Không tìm thấy đường dịch: {exc}'
    return True, f'Đã sẵn sàng dịch offline {source} → {target}.'


def install_argos_language(source: str, target: str):
    """Explicitly user-initiated download of a matching Argos package."""
    try:
        from argostranslate import package
    except ImportError as exc:
        raise RuntimeError('Chưa cài argostranslate; chạy uv sync --extra subtitle_offline.') from exc
    package.update_package_index()
    available = package.get_available_packages()
    matching = next((p for p in available if p.from_code == source and p.to_code == target), None)
    if not matching:
        raise RuntimeError(f'Kho Argos không có gói trực tiếp {source} → {target}. Thử cài gói qua tiếng Anh hoặc dùng online.')
    package.install_from_path(matching.download())
    return f'Đã cài gói dịch {source} → {target}. '


def check_online_endpoint(endpoint: str, api_key: str = ''):
    """Check a LibreTranslate-compatible HTTPS endpoint with a real translation request."""
    return _online_translate('Hello', 'en', 'vi', endpoint, api_key)


def _online_translate(text: str, source: str, target: str, endpoint: str, api_key: str = ''):
    parsed = urlsplit(endpoint)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Endpoint phải là URL HTTPS hợp lệ, ví dụ https://host/translate')
    payload = {'q': text, 'source': source, 'target': target, 'format': 'text'}
    if api_key:
        payload['api_key'] = api_key
    request = Request(endpoint, data=json.dumps(payload).encode('utf-8'),
                      headers={'Content-Type': 'application/json', 'Accept': 'application/json'}, method='POST')
    try:
        with urlopen(request, timeout=35) as response:
            data = json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f'Máy chủ trả HTTP {exc.code}; kiểm tra URL, API key hoặc hạn mức.') from exc
    except URLError as exc:
        raise RuntimeError(f'Không kết nối được máy chủ dịch: {exc.reason}') from exc
    result = data.get('translatedText') if isinstance(data, dict) else None
    if not isinstance(result, str) or not result.strip():
        raise RuntimeError('Phản hồi thiếu translatedText; URL có thể không phải LibreTranslate API.')
    return result


def translate_cues(cues, source: str, target: str, mode: str = 'offline', endpoint: str = '', api_key: str = ''):
    """Translate cue text without changing timings, coordinates or cue order."""
    if source == target:
        return [Cue(c.start_ms, c.end_ms, c.text, c.x, c.y, c.karaoke, c.speaker) for c in cues]
    if mode == 'offline':
        try:
            from argostranslate import translate
        except ImportError as exc:
            raise RuntimeError('Thiếu Argos Translate. Cài: uv pip install argostranslate, sau đó cài gói ngôn ngữ.') from exc
        ready, detail = offline_language_status(source, target)
        if not ready: raise RuntimeError(detail)
        installed = translate.get_installed_languages()
        src = next((lang for lang in installed if lang.code == source), None)
        dst = next((lang for lang in installed if lang.code == target), None)
        if not src or not dst:
            raise RuntimeError(f'Chưa cài mô hình dịch {source} → {target} trong Argos Translate.')
        try:
            engine = src.get_translation(dst)
        except Exception as exc:
            raise RuntimeError(f'Không có đường dịch offline {source} → {target}.') from exc
        texts = [engine.translate(c.text) for c in cues]
    elif mode == 'online':
        texts = [_online_translate(c.text, source, target, endpoint, api_key) for c in cues]
    else:
        raise ValueError('Chế độ dịch không hợp lệ')
    return [Cue(c.start_ms, c.end_ms, text, c.x, c.y, c.karaoke, c.speaker) for c, text in zip(cues, texts)]

# Gemini translation is explicitly opt-in and transmits subtitle text to Google.
# Keys are sent as request headers, never embedded in URLs or logs.
GEMINI_PRESETS = {
    'film': 'Dịch như biên dịch viên phim chuyên nghiệp: tự nhiên, mạch lạc, đúng tình huống, nhất quán xưng hô. Tránh dịch từng chữ.',
    'lyrics': 'Dịch lời bài hát: giữ hình ảnh, cảm xúc, sắc thái và nhịp diễn đạt; không tự ý thêm nội dung. Không cần ép vần khi mất nghĩa.',
    'historical': 'Dịch phim cổ trang: dùng đại từ nhân xưng, sắc thái lịch sử phù hợp, nhất quán tên nhân vật và chức danh.',
    'documentary': 'Dịch phim tài liệu: chính xác thuật ngữ, dễ hiểu, trung lập, không thêm suy đoán.',
    'fantasy': 'Dịch tiên hiệp, huyền huyễn: giữ nhất quán tên riêng, cảnh giới, công pháp và xưng hô; không lược ý.',
    'dubbing': 'Dịch lời thoại phù hợp lồng tiếng: diễn đạt gọn, tự nhiên, cân đối thời lượng mà không bỏ ý hoặc thêm nội dung.',
    'custom': 'Dịch tự nhiên, đúng nghĩa và ngữ cảnh.'
}


class GeminiQuotaError(RuntimeError):
    """Quota/rate limit exhaustion; do not split the batch or retry indefinitely."""


class GeminiTruncatedError(RuntimeError):
    def __init__(self, partial):
        super().__init__("Gemini MAX_TOKENS: đầu ra bị cắt")
        self.partial = partial


def _gemini_generate(payload, api_key: str, model: str, *, attempts=4, sleeper=None, cancel=None):
    """Bounded retry on transient Gemini errors; never retry invalid credentials."""
    import time
    import random
    from email.utils import parsedate_to_datetime
    from datetime import datetime, timezone
    from urllib.parse import quote
    base_sleep = sleeper or time.sleep
    def check_cancel():
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy dịch Gemini; checkpoint được giữ nguyên.')
    def sleeper(seconds):
        check_cancel()
        if cancel is not None and hasattr(cancel, 'wait'):
            cancel.wait(seconds)
        else:
            base_sleep(seconds)
        check_cancel()
    check_cancel()
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,100}', model):
        raise ValueError('Tên model Gemini không hợp lệ')
    if not api_key.strip():
        raise ValueError('Thiếu Gemini API key')
    url = 'https://generativelanguage.googleapis.com/v1beta/models/' + quote(model, safe='') + ':generateContent'
    request_data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    from .gemini_adaptive import estimate, MODEL_LIMITS
    from .gemini_quota import reserve, finish
    tokens = estimate(request_data.decode())
    if payload.get('systemInstruction'):
        ceiling = MODEL_LIMITS.get(model, {}).get('input') or 32768
        from .gemini_quota import limit
        if tokens > min(ceiling, limit('TPM') or ceiling):
            raise RuntimeError('Gemini MAX_TOKENS: lô đầu vào vượt ngân sách')
    for attempt in range(max(1, attempts)):
        check_cancel()
        row = reserve(api_key, model, tokens, sleeper=sleeper)
        request = Request(url, data=request_data, method='POST', headers={
            'Content-Type': 'application/json', 'x-goog-api-key': api_key.strip()})
        try:
            with urlopen(request, timeout=180) as response:
                data = json.load(response)
            finish(row, data.get('usageMetadata'), 'received')
            candidate = (data.get('candidates') or [{}])[0]
            reason = candidate.get('finishReason')
            parts = candidate.get('content', {}).get('parts', [])
            result = ''.join(part.get('text', '') for part in parts if isinstance(part, dict) and not part.get('thought'))
            if reason == 'MAX_TOKENS':
                raise GeminiTruncatedError(result)
            if reason not in (None, 'STOP', 'FINISH_REASON_UNSPECIFIED'):
                raise RuntimeError(f'Gemini dừng phản hồi ({reason}); kiểm tra bộ lọc và model.')
            if not result.strip():
                raise RuntimeError('Gemini không trả nội dung; kiểm tra model, bộ lọc và hạn mức.')
            return result
        except HTTPError as exc:
            finish(row)
            code = exc.code
            if code == 429:
                try:
                    detail = exc.read().decode('utf-8', errors='replace').lower()
                except Exception:
                    detail = ''
                if any(x in detail for x in ('perday', 'per_day', 'per day', 'daily')):
                    raise GeminiQuotaError('Gemini: hết hạn mức ngày; tiến độ đã lưu, tiếp tục sau khi quota khôi phục.') from exc
            if code in (429, 500, 502, 503, 504) and attempt + 1 < attempts:
                delay = min(90.0, 5.0 * (2 ** attempt) + random.uniform(0, 2))
                retry_after = exc.headers.get('Retry-After') if exc.headers else None
                if retry_after:
                    try:
                        delay = max(0.0, float(retry_after))
                    except ValueError:
                        try:
                            dt = parsedate_to_datetime(retry_after)
                            delay = max(0.0, (dt - datetime.now(timezone.utc)).total_seconds())
                        except (TypeError, ValueError, OverflowError):
                            pass
                if delay > 120:
                    raise RuntimeError('Gemini yêu cầu chờ hơn 120 giây; tiến độ được giữ, hãy thử lại sau.') from exc
                sleeper(delay)
                continue
            if code == 429:
                raise GeminiQuotaError('Gemini HTTP 429: đã hết hạn mức hoặc đang bị giới hạn tốc độ. '
                    'Đã thử lại có giới hạn. Kết quả các lô thành công đã được lưu; '
                    'hãy kiểm tra quota trong Google AI Studio và thử tiếp tục sau.') from exc
            if code in (401, 403):
                raise RuntimeError(f'Gemini HTTP {code}: API key không hợp lệ hoặc không được phép truy cập model.') from exc
            if code == 404:
                raise RuntimeError('Gemini HTTP 404: không tìm thấy model hoặc endpoint; kiểm tra tên model.') from exc
            raise RuntimeError(f'Gemini HTTP {code}: dịch vụ tạm thời không khả dụng; hãy thử lại sau.' if code in (500,502,503,504) else f'Gemini HTTP {code}: yêu cầu thất bại; kiểm tra cấu hình.') from exc
        except (URLError, TimeoutError, ConnectionError, OSError) as exc:
            finish(row)
            if attempt + 1 < attempts:
                sleeper(min(60, 5 * 3 ** attempt))
                continue
            raise RuntimeError('Gemini: kết nối gián đoạn hoặc hết thời gian chờ. Hãy thử lại; các lô đã lưu được giữ nguyên.') from exc


def check_gemini_connection(api_key: str, model: str = 'gemini-2.5-flash'):
    payload = {'contents': [{'role': 'user', 'parts': [{'text': 'Reply with OK only.'}]}],
               'generationConfig': {'temperature': 0, 'maxOutputTokens': 40}}
    from .gemini_adaptive import generation_options
    payload['generationConfig'].update(generation_options(model, 512))
    result = _gemini_generate(payload, api_key, model)
    return 'Gemini đã phản hồi: ' + result[:100]


def _parse_gemini_lines(result: str, expected: int):
    cleaned = result.strip()
    if cleaned.startswith('```'):
        cleaned = re.sub(r'^```(?:json)?\s*|\s*```$', '', cleaned, flags=re.I).strip()
    try:
        obj = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise RuntimeError('Gemini không trả JSON hợp lệ; hãy thử lại với lô nhỏ hơn.') from exc
    if isinstance(obj, dict):
        obj = obj.get('translations', obj.get('lines'))
    if not isinstance(obj, list) or len(obj) != expected:
        raise RuntimeError('Số câu dịch không khớp; từ chối ghi đè phụ đề để tránh lệch dòng.')
    if all(isinstance(x, dict) for x in obj):
        if any(x.get('id') != i for i, x in enumerate(obj)):
            raise RuntimeError('Gemini trả ID câu không đúng thứ tự.')
        obj = [x.get('text') for x in obj]
    if any(not isinstance(x, str) or not x.strip() for x in obj):
        raise RuntimeError('Gemini trả câu dịch trống hoặc sai định dạng.')
    return [x.strip() for x in obj]


def gemini_translate_cues(cues, source: str, target: str, api_key: str,
                          model: str = 'gemini-2.5-flash', preset: str = 'film',
                          custom_prompt: str = '', batch_size: int = 0, *, progress=None, cancel=None, strategy='auto', reuse_completed=False):
    """Global IDs, bounded repair, atomic per-cue checkpoint."""
    from .smart_translation import translate
    def generate(payload, key, model):
        if cancel is not None:
            return _gemini_generate(payload, key, model, cancel=cancel)
        return _gemini_generate(payload, key, model)
    return translate(cues, source, target, api_key, model, preset, custom_prompt,
                     batch_size, progress, cancel, generate, GEMINI_PRESETS, strategy=strategy, reuse_completed=reuse_completed)
