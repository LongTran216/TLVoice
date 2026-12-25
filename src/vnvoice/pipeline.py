"""Resumable long-form TTS pipeline. No engine-specific assumptions."""
from pathlib import Path
from .atomic_storage import write_json
from hashlib import sha256
from datetime import datetime
import json, os, re, threading, wave, time, tempfile
from .text_tools import split_text
from .paths import output_path
from .config import PROJECT_DIR
from .audio_tools import concat_audio, transcode_audio, audio_duration

class Cancelled(Exception):
    pass

def _write_json(path, data):
    write_json(path, data, indent=2, allow_nan=True)

def _destination_stamp(path):
    # Track both the directory entry and resolved target; missing is distinct.
    def stamp(p, follow):
        try:
            st = p.stat() if follow else p.lstat()
        except FileNotFoundError:
            return None
        return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_mode)
    return (os.path.normcase(str(path.resolve())), stamp(path, False), stamp(path, True))


def _reuse_original_chunk(source, target, acceptable, cancel=None):
    """Copy an unchanged edited-plan chunk under the original project lock.

    A busy or damaged source is a cache miss, not a reason to fail synthesis.
    Validate the staged copy once, rather than scanning source and copy.
    """
    from .production_runtime import ProjectLock
    source, target = Path(source), Path(target)
    if not source.is_file() or source.is_symlink():
        return False
    lock = ProjectLock(source.parent / '.synthesis.lock')
    try:
        lock.acquire()
    except (OSError, RuntimeError):
        return False
    temp = target.with_suffix('.reuse.wav')
    try:
        stamp = _destination_stamp(source)
        if source.is_symlink() or stamp[2] is None:
            return False
        with source.open('rb') as inp, temp.open('wb') as out:
            while True:
                if cancel is not None and cancel.is_set():
                    raise Cancelled('Đã hủy sao chép đoạn đọc')
                block = inp.read(1024 * 1024)
                if not block:
                    break
                out.write(block)
        if not acceptable(temp) or _destination_stamp(source) != stamp:
            return False
        if cancel is not None and cancel.is_set():
            raise Cancelled('Đã hủy trước khi lưu đoạn đọc')
        os.replace(temp, target)
        return True
    except InterruptedError:
        raise
    except (OSError, ValueError):
        return False
    finally:
        try:
            temp.unlink(missing_ok=True)
        finally:
            lock.release()


def _safe_id(text):
    return sha256(text.encode('utf-8')).hexdigest()[:20]

def narration_key(text, preset, ref_signature, chunk_size, speed, chunks, semantic=False, pronunciation=False, cache_identity=None, adaptive=False):
    from .narration_intelligence import narration_policy
    # Raw chunks are synthesized at native speed; speed is applied only at export.
    # Keep the historical 1.0 key so existing native-speed checkpoints survive.
    identity = [text, preset, ref_signature, chunk_size, 1.0]
    # RC162 fixes oversized single tokens; keep old checkpoints for unchanged plans.
    # Old chunk indices cannot be reused after this particular segmentation change.
    if any(len(token)>chunk_size for token in text.split()):
        identity += ['bounded-token-v1', chunks]
    if semantic or pronunciation:
        identity += [narration_policy(pronunciation), semantic, pronunciation, chunks]
    if adaptive:
        from .narration_intelligence import ADAPTIVE_POLICY
        identity += [ADAPTIVE_POLICY, chunks]
    if cache_identity:
        from .narration_content_cache import POLICY as CACHE_POLICY
        identity += [CACHE_POLICY, cache_identity]
    key = _safe_id(json.dumps(identity, ensure_ascii=False))
    return key

def synthesize_long(text, output, voice='', reference_audio='', *, chunk_size=800,
                    progress=None, cancel=None, speed=1.0, project_name='', verify_signal=False, verify_transcript=False, retry_transcript=False, semantic=False, pronunciation=False, regenerate_chunks=(), narration_review=False, selective_asr=False, segment_edits=(), committed_callback=None, cache_identity=None, performance_callback=None, adaptive=False, shared_audio=False):
    """Resume native chunks for the same text, voice and synthesis plan; speed is export-only."""
    speed = float(speed)
    if not 0.5 <= speed <= 2.0:
        raise ValueError('Tốc độ phải từ 0.5 đến 2.0.')
    from .service import engine
    from .engine import InvalidSynthesisAudio, EmptySynthesisAudio
    if not 500 <= chunk_size <= 900:
        raise ValueError('Kích thước đoạn phải trong khoảng 500–900 ký tự.')
    from .narration_intelligence import narration_chunks
    chunks = narration_chunks(text, chunk_size, semantic=semantic, pronunciation=pronunciation, adaptive=adaptive)
    if not chunks:
        raise ValueError('Văn bản trống.')
    regenerate_chunks = frozenset(regenerate_chunks)
    if any(type(i) is not int or not 1 <= i <= len(chunks) for i in regenerate_chunks):
        raise ValueError('Số đoạn tạo lại vượt phạm vi.')
    from .db import get_voice, add_job
    voice_row = get_voice(voice) if voice else None
    ref = reference_audio or (voice_row['reference_path'] if voice_row else '')
    preset = '' if voice_row else voice
    if ref and not Path(ref).is_file():
        raise FileNotFoundError('Không tìm thấy file tham chiếu: ' + str(ref))
    ref_signature = ''
    from .voice_reference_quality import reference_signature, reference_unchanged
    stamp = reference_signature(ref) if ref else None
    def verify_reference():
        if ref and not reference_unchanged(ref, stamp): raise RuntimeError('Mẫu giọng đã thay đổi trong lúc tạo giọng; không sử dụng checkpoint sai')
    if ref:
        # Version the key: old checkpoints cannot prove which reference bytes were used.
        from .narration_content_cache import reference_fingerprint
        ref_digest = reference_fingerprint(ref, cancel)
        verify_reference()
        ref_signature = json.dumps(['reference-v2', stamp, ref_digest], ensure_ascii=False)
    content_cache = None
    # Ordinary tasks may opt into the same raw cache as offline audiobook jobs.
    # Do not change legacy checkpoint identity unless the opt-in is eligible.
    if shared_audio and cache_identity is None and not (verify_transcript or retry_transcript):
        from . import narration_content_cache as shared
        profile = shared.shared_audio_profile()
        if profile:
            cache_identity = [profile, ref_digest if ref else '']
    if cache_identity:
        from . import narration_content_cache as shared
        if verify_transcript or retry_transcript:
            raise ValueError('Cache dùng chung chưa hỗ trợ tự sửa transcript.')
        if (ref_digest if ref else '') != cache_identity[1]:
            raise RuntimeError('Mẫu giọng không còn khớp hồ sơ cache.')
        content_cache = shared.ContentAudioCache(PROJECT_DIR / shared.CACHE_DIRECTORY, evict=True)
    def verify_profile():
        from .narration_content_cache import local_model_profile
        if expected_inventory is not None and local_model_profile() != expected_inventory:
            raise RuntimeError('Hồ sơ model TTS đã thay đổi; giữ checkpoint, hãy chạy lại.')
    from .narration_revision import RevisionReuse, revision_profile, POLICY as REVISION_POLICY
    revision_inventory = revision_profile(project_name, retry_transcript, segment_edits)
    if cache_identity and revision_inventory != cache_identity[0]:
        revision_inventory = None
    expected_inventory = cache_identity[0] if content_cache is not None else revision_inventory
    verify_profile()
    key = narration_key(text, preset, ref_signature, chunk_size, speed, chunks, semantic, pronunciation, cache_identity, adaptive)
    if revision_inventory:
        key = _safe_id(json.dumps([key, REVISION_POLICY, revision_inventory], ensure_ascii=False))
    base_folder = PROJECT_DIR / (key if not project_name else _safe_id(project_name + key))
    original_chunks = chunks
    if segment_edits:
        from .audiobook_workspace import apply_segment_edits
        chunks = apply_segment_edits(chunks, segment_edits, chunk_size)
        key = _safe_id(json.dumps([key, 'edited-v1', chunks], ensure_ascii=False))
    folder = PROJECT_DIR / (key if not project_name else _safe_id(project_name + key))
    dest = output_path(output, '.mp3' if str(output).lower().endswith('.mp3') else '.wav', create_parent=False)
    # Never export over a checkpoint or the source voice sample.
    resolved_dest = dest.resolve()
    root = PROJECT_DIR.resolve()
    reserved = (resolved_dest.relative_to(root).parts if resolved_dest.is_relative_to(root) else ())
    if (any(resolved_dest.is_relative_to(p.resolve()) for p in (folder, base_folder))
            or (reserved and reserved[0].startswith('.'))
            or (len(reserved) > 1 and re.fullmatch(r'[0-9a-f]{20}', reserved[0]))):
        raise ValueError("File xuất không được nằm trong thư mục checkpoint của tác vụ.")
    if ref and (dest.resolve() == Path(ref).resolve() or (dest.exists() and dest.samefile(ref))):
        raise ValueError("File xuất không được trùng mẫu giọng.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    folder.mkdir(parents=True, exist_ok=True)
    # Protect shared chunk/manifest names even for standalone long TTS calls.
    from .production_runtime import ProjectLock
    checkpoint_lock = ProjectLock(folder / '.synthesis.lock')
    # Lock order is destination then checkpoint. Never unlink lock files: another
    # process may already have opened the same inode. Scope is this project store.
    lock_root = root / '.export-locks'
    lock_root.mkdir(parents=True, exist_ok=True)
    destination_lock = ProjectLock(lock_root / (_safe_id(os.path.normcase(str(resolved_dest))) + '.lock'))
    try:
        destination_lock.acquire()
    except RuntimeError as exc:
        raise RuntimeError('Đường dẫn xuất đang được tác vụ khác sử dụng.') from exc
    try:
        initial_destination = _destination_stamp(dest)
        if initial_destination[0] != os.path.normcase(str(resolved_dest)):
            raise RuntimeError('Đường dẫn xuất đã thay đổi; hãy chạy lại.')
        checkpoint_lock.acquire()
        manifest = folder / 'progress.json'
        state = {'version':3, 'key':key, 'voice':voice, 'output':str(dest), 'total':len(chunks),
                 'completed':0, 'export_speed':speed, 'status':'running', 'updated_at':datetime.now().isoformat(), 'chunks':chunks}
        # Preserve existing progress; a rerun must not erase a valid checkpoint.
        if manifest.exists():
            try:
                previous=json.loads(manifest.read_text(encoding='utf-8'))
                if isinstance(previous, dict) and previous.get('key') == key and previous.get('chunks') == chunks:
                    state['completed']=max(0,min(len(chunks),int(previous.get('completed',0))))
            except (OSError, ValueError, TypeError, OverflowError, RecursionError):
                pass
        _write_json(manifest,state)
        files=[]
        revision = RevisionReuse(PROJECT_DIR, [project_name, preset, ref_signature, revision_inventory, cache_identity], folder, cancel) if revision_inventory and not segment_edits else None
        perf = {'new_chunks':0,'reused_chunks':0,'copied_chunks':0,'revision_hits':0,'synthesis_seconds':0.0,'merge_seconds':0.0,'review_seconds':0.0,'content_cache_hits':0,'content_cache_stored':0,'content_cache_seconds':0.0}
        state['performance'] = perf
        last_checkpoint = time.monotonic()
        def acceptable(path):
            if not verify_signal: return _valid_wav(path)
            from .narration_content_cache import acceptable_raw_audio
            return acceptable_raw_audio(path, cancel=cancel)
        try:
            for i, chunk in enumerate(chunks):
                if cancel is not None and cancel.is_set():
                    raise Cancelled('Tác vụ đã được dừng. Có thể chạy lại để tiếp tục.')
                verify_reference()
                path = folder / f'chunk_{i+1:05d}.wav'
                forced = i+1 in regenerate_chunks
                valid = not forced and acceptable(path)
                if segment_edits and not forced and chunk == original_chunks[i] and not valid:
                    # Reuse only the exact original plan, never an unrelated voice or chunk.
                    original = base_folder / path.name
                    if _reuse_original_chunk(original, path, acceptable, cancel):
                        valid = True
                        perf['copied_chunks'] += 1
                if revision is not None and not forced and not valid:
                    verify_profile()
                    valid = revision.fetch(chunk, path)
                    if valid: perf['revision_hits'] += 1
                cache_key = shared.content_key(chunk, preset, cache_identity[1], cache_identity[0]) if content_cache is not None and not forced else None
                if cache_key and not valid:
                    started = time.monotonic()
                    try:
                        valid = content_cache.fetch(cache_key, path, lambda p: shared.acceptable_raw_audio(p, cancel=cancel), cancel=cancel)
                        if valid: perf['content_cache_hits'] += 1
                    finally: perf['content_cache_seconds'] += time.monotonic()-started
                generated = forced or not valid
                if generated:
                    verify_profile()
                    temp = folder / f'chunk_{i+1:05d}.partial.wav'
                    try:
                        for attempt in range(2 if verify_signal else 1):
                            if cancel is not None and cancel.is_set(): raise Cancelled('Đã hủy tạo giọng')
                            temp.unlink(missing_ok=True)
                            started = time.monotonic()
                            try:
                                from .engine import require_tts_inventory
                                from contextlib import nullcontext
                                with (require_tts_inventory(expected_inventory) if expected_inventory is not None else nullcontext()):
                                    engine.synthesize(chunk, str(temp), voice=preset or None, reference_audio=ref or None)
                            except EmptySynthesisAudio as exc:
                                # Engine already made its bounded cold retry.
                                raise EmptySynthesisAudio(f"Đoạn {i+1}/{len(chunks)}: {exc}") from exc
                            except InvalidSynthesisAudio:
                                if not verify_signal or attempt == 1:
                                    raise
                                continue
                            finally:
                                perf['synthesis_seconds'] += time.monotonic()-started
                            if acceptable(temp): break
                        else:
                            raise RuntimeError('Engine không tạo được âm thanh hợp lệ cho đoạn ' + str(i+1))
                        verify_reference()
                        verify_profile()
                        if cancel is not None and cancel.is_set(): raise Cancelled('Đã hủy trước khi lưu đoạn')
                        os.replace(temp, path)
                    finally:
                        temp.unlink(missing_ok=True)
                # The project WAV is already committed. Sharing is best effort; a
                # cache failure cannot invalidate a successful local synthesis.
                if generated and cache_key:
                    started = time.monotonic()
                    try:
                        signal_ok = verify_signal
                        if not signal_ok:
                            signal_ok = shared.acceptable_raw_audio(path, cancel=cancel)
                        if signal_ok and content_cache.publish(cache_key, path, cancel=cancel, acceptable_existing=lambda p: shared.acceptable_raw_audio(p, cancel=cancel)):
                            perf['content_cache_stored'] += 1
                    finally: perf['content_cache_seconds'] += time.monotonic()-started
                perf['new_chunks' if generated else 'reused_chunks'] += 1
                files.append(str(path))
                state['completed']=i+1
                state['updated_at']=datetime.now().isoformat()
                now = time.monotonic()
                # Audio itself is committed after each chunk. The large JSON plan is
                # advisory and can be rebuilt by checking all chunk WAVs on resume.
                if i == 0 or i+1 == len(chunks) or now-last_checkpoint >= 3:
                    _write_json(manifest,state)
                    last_checkpoint = now
                if progress:
                    progress(i+1,len(chunks),str(path))
                if generated and committed_callback is not None:
                    committed_callback()
            if cancel is not None and cancel.is_set():
                raise Cancelled('Tác vụ đã được dừng trước khi ghép âm thanh.')
            report = None
            if verify_transcript:
                from .speech_verification import review_chunks
                report=review_chunks(chunks,files,cancel=cancel,progress=progress,checkpoint_dir=folder)
                if cancel is not None and cancel.is_set(): raise Cancelled('Đã hủy kiểm chứng')
                if retry_transcript:
                    from .speech_verification import retry_reviewed_chunks
                    from .narration_content_cache import acceptable_raw_audio
                    def verify_retry_identity():
                        verify_reference()
                        verify_profile()
                    def synthesize_retry(text, path):
                        verify_retry_identity()
                        engine.synthesize(text,str(path),voice=preset or None,reference_audio=ref or None)
                        verify_retry_identity()
                    from functools import partial
                    report = retry_reviewed_chunks(chunks, files, report,
                        synthesize=synthesize_retry, acceptable=lambda p: acceptable_raw_audio(p, cancel=cancel), cancel=cancel,
                        progress=progress, before_commit=verify_retry_identity,
                        reviewer=partial(review_chunks, checkpoint_dir=folder))
                _write_json(folder/'transcript-review.json',report)
                state['transcript_review']=str(folder/'transcript-review.json')
            if narration_review or selective_asr:
                from .narration_quality import review_narration
                if progress: progress(len(chunks), len(chunks), "Kiểm tra chất lượng đoạn đọc")
                review_start = time.monotonic()
                try:
                    quality = review_narration(chunks, files, selective_asr=selective_asr, cancel=cancel, checkpoint_dir=folder, transcript_report=report)
                finally:
                    perf['review_seconds'] += time.monotonic()-review_start
                _write_json(folder / "narration-quality.json", quality)
                state["narration_quality"] = str(folder / "narration-quality.json")
            from .tts_memory import before_merge
            before_merge()
            verify_reference()
            verify_profile()
            state['signal_validation']=bool(verify_signal)
            state['status']='merging'
            _write_json(manifest,state)
            # Stream straight to the selected format; concat_audio already normalizes
            # heterogeneous inputs, checks duration, and writes atomically.
            with tempfile.TemporaryDirectory(prefix='.vnvoice-export-', dir=dest.parent) as staging_dir:
                staged = Path(staging_dir) / ('output' + dest.suffix)
                merge_start = time.monotonic()
                try:
                    concat_audio(files,str(staged), speed=speed, cancel=cancel)
                finally:
                    perf['merge_seconds'] += time.monotonic()-merge_start
                if not staged.is_file() or staged.stat().st_size < 44 or audio_duration(staged) <= 0:
                    raise RuntimeError('Âm thanh đầu ra không hợp lệ.')
                if cancel is not None and cancel.is_set():
                    raise Cancelled('Tác vụ đã được dừng trước khi lưu.')
                verify_reference()
                verify_profile()
                if _destination_stamp(dest) != initial_destination:
                    raise RuntimeError('File đích đã thay đổi trong lúc xử lý; giữ nguyên file hiện tại.')
                os.replace(staged,dest)
            state['status']='completed'
            state['updated_at']=datetime.now().isoformat()
            _write_json(manifest,state)
            if revision is not None:
                try:
                    revision.publish(chunks, files)
                except InterruptedError:
                    pass  # Output is already committed; index is advisory.
            add_job('long_tts','completed',str(dest))
            if performance_callback is not None: performance_callback(dict(perf))
            return str(dest)
        except BaseException as exc:
            state['status']='paused' if isinstance(exc,(Cancelled, InterruptedError)) else 'failed'
            state['error']=str(exc)
            state['updated_at']=datetime.now().isoformat()
            _write_json(manifest,state)
            raise
    finally:
        checkpoint_lock.release()
        destination_lock.release()


def _valid_wav(path):
    """Reject truncated, empty or malformed chunks before checkpoint reuse."""
    try:
        with wave.open(str(path), 'rb') as wav:
            frames = wav.getnframes()
            if frames <= 0 or wav.getframerate() <= 0 or wav.getnchannels() <= 0:
                return False
            size = wav.getsampwidth() * wav.getnchannels()
            wav.setpos(frames - 1)
            return len(wav.readframes(1)) == size
    except (OSError, EOFError, ValueError, wave.Error):
        return False

def shutil_copy(src,dest):
    import shutil
    if Path(src).resolve()!=Path(dest).resolve():
        shutil.copyfile(src,dest)

def make_audio_srt(chunks, audio_files, output):
    """Exact per-chunk duration boundaries; not word-level forced alignment."""
    if len(chunks)!=len(audio_files):
        raise ValueError('Số đoạn và file âm thanh không khớp.')
    from .text_tools import srt_stamp
    lines=[]; t=0.
    for i,(chunk,path) in enumerate(zip(chunks,audio_files),1):
        duration=audio_duration(path)
        lines.append(f'{i}\n{srt_stamp(t)} --> {srt_stamp(t+duration)}\n{chunk.strip()}\n')
        t+=duration
    target=output_path(output,'.srt')
    target.write_text('\n'.join(lines),encoding='utf-8-sig')
    return str(target)
