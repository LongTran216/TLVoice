"""Persistent chapter-oriented audiobook tasks for large DOCX/TXT/EPUB/PDF.

Each chapter uses the existing resumable chunk pipeline; no large text is
pushed into a GUI text editor. Job manifest is written atomically.
"""
import hashlib
import json
import math
import os
import re
from pathlib import Path
from .atomic_storage import write_json
from datetime import datetime
from .text_tools import read_document, split_chapters, split_text
from .pipeline import synthesize_long, Cancelled

from .document_structure import docx_blocks, epub_blocks, chapters_from_blocks


def iter_chapters(path, *, pdf_ocr=False, cancel=None, pdf_language='vie+eng', pdf_cache=None, preparation_progress=None):
    """Use the same ordered structural parser for preview and audiobook."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(str(source))
    suffix = source.suffix.lower()
    if suffix in ('.docx', '.epub'):
        yield from chapters_from_blocks(docx_blocks(source) if suffix == '.docx' else epub_blocks(source), cancel)
        return
    if suffix == '.pdf':
        from .ocr_tools import extract_pdf_text
        text, _ = extract_pdf_text(source, auto_ocr=pdf_ocr, cancel=cancel, language=pdf_language, cache_dir=pdf_cache, progress=preparation_progress)
    else:
        text = read_document(str(source))
    yield from split_chapters(text)

def document_overview(path, preview_chars=12000):
    """Calculate metadata without materializing whole DOCX in the UI."""
    count = 0
    chars = 0
    preview = ''
    display_chars = 0
    titles = []
    missing = []
    if Path(path).suffix.lower() == '.pdf':
        from .ocr_tools import extract_pdf_text
        text, missing = extract_pdf_text(path, allow_missing=True)
        chapters = split_chapters(text)
    else:
        chapters = iter_chapters(path)
    for title, body in chapters:
        count += 1
        chars += len(body)
        display_chars += len(body) + (2 if count>1 else 0)
        if len(titles) < 300:
            titles.append(title)
        if len(preview) < preview_chars:
            preview += ('\n\n' if preview else '') + body[:max(0, preview_chars-len(preview))]
    return {'chapters': count, 'characters': chars, 'preview': preview[:preview_chars], 'titles': titles, 'path': str(path), 'pdf_missing_pages': missing, 'preview_truncated': display_chars>preview_chars}

def _write_manifest(path, payload):
    write_json(path, payload, indent=2, allow_nan=True)

def _read_manifest(path):
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _file_digest(path, cancel=None):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng kiểm tra tệp audiobook')
            digest.update(block)
    return digest.hexdigest()


def _valid_chapter(entry, dest, body_hash, cancel=None):
    from .audio_tools import audio_duration
    from .media_integrity import source_signature, source_unchanged
    try:
        stamp = source_signature(dest)
        if entry.get('body_hash') != body_hash or entry.get('file') != str(dest) or entry.get('digest') != _file_digest(dest, cancel):
            return False
        duration = audio_duration(dest)
        if not math.isfinite(duration) or duration <= 0 or not source_unchanged(dest,stamp):
            return False
        entry['duration_seconds'] = duration
        return True
    except InterruptedError:
        raise
    except (OSError, ValueError, RuntimeError, EOFError):
        return False


def run_audiobook(path, output_dir, *, voice='Mặc định', chunk_size=800,
                  speed=1.0, progress=None, cancel=None, format='wav',
                  pdf_ocr=False, pdf_language='vie+eng', overall_progress=None,
                  semantic=False, pronunciation=False, chapter_selection='', regenerate_selection='', narration_review=False, selective_asr=False, edit_plan_path="", committed_callback=None, content_cache=False, adaptive=False):
    """Plan once per run; keep validated chapters and existing chunk checkpoints."""
    from .media_integrity import source_signature, source_unchanged
    from .production_runtime import ProjectLock
    from .task_runtime import TaskCancelled
    from .db import get_voice
    import tempfile
    from .narration_intelligence import narration_chunks, parse_chapter_selection, narration_policy, ADAPTIVE_POLICY
    from .audiobook_workspace import load_edit_plan, apply_segment_edits
    edit_plan = load_edit_plan(edit_plan_path, path)
    selection = parse_chapter_selection(chapter_selection)
    regeneration = parse_chapter_selection(regenerate_selection)
    if regeneration and (len(selection)!=1 or selection[0][0]!=selection[0][1]):
        raise ValueError('Tạo lại đoạn yêu cầu chọn đúng một chương.')
    source = Path(path).resolve()
    stamp = source_signature(source)
    ref = (get_voice(voice) or {}).get('reference_path') if voice else None
    from .voice_reference_quality import reference_signature, reference_unchanged
    ref_stamp = reference_signature(ref) if ref else None
    from . import narration_content_cache as shared
    profile = shared.local_model_profile() if content_cache and os.environ.get('HF_HUB_OFFLINE') == '1' else None
    cache_identity = [profile, shared.reference_fingerprint(ref, cancel)] if profile else None
    if content_cache and overall_progress:
        overall_progress(0,0,'Cache audio dùng chung · ' + ('đã nhận diện hồ sơ model cục bộ' if profile else 'không đủ hồ sơ offline; dùng checkpoint thông thường'))
    def check_source():
        if cancel is not None and cancel.is_set(): raise Cancelled('Đã dừng; có thể tiếp tục từ checkpoint.')
        if not source_unchanged(source, stamp): raise RuntimeError('Tài liệu nguồn đã thay đổi.')
        if ref and (not reference_unchanged(ref, ref_stamp) or (get_voice(voice) or {}).get('reference_path') != ref):
            raise RuntimeError('Mẫu giọng đã thay đổi; hãy bắt đầu lại với giọng mới.')
        if not ref and voice and (get_voice(voice) or {}).get('reference_path'):
            raise RuntimeError('Giọng đã thay đổi trong khi xuất audiobook.')
    if format not in ('wav', 'mp3') or not 500 <= chunk_size <= 900 or not .5 <= float(speed) <= 2:
        raise ValueError('Định dạng, kích thước đoạn hoặc tốc độ không hợp lệ.')
    signature = _file_digest(source, cancel) if source.stat().st_size < 20_000_000 else f'{source.stat().st_size}-{source.stat().st_mtime_ns}'
    check_source()
    # Keep the RC161 job key when no new settings are enabled, preserving chunk checkpoints.
    settings = [str(source), signature, voice, chunk_size, speed, format]
    if pdf_ocr and source.suffix.lower()=='.pdf': settings += ['pdf_auto_ocr_v1', pdf_language]
    if semantic or pronunciation: settings += [narration_policy(pronunciation), semantic, pronunciation]
    if adaptive: settings += [ADAPTIVE_POLICY]
    if cache_identity: settings += [shared.POLICY, cache_identity]
    key = hashlib.sha256(json.dumps(settings, ensure_ascii=False).encode()).hexdigest()[:16]
    selection_key = hashlib.sha256(json.dumps([key,selection]).encode()).hexdigest()[:16] if selection else key
    # Separate reviewed exports without invalidating raw synthesis checkpoints.
    if narration_review or selective_asr:
        selection_key = hashlib.sha256(json.dumps([selection_key,'quality-v2',bool(selective_asr)]).encode()).hexdigest()[:16]
    if edit_plan:
        selection_key = hashlib.sha256(json.dumps([selection_key, edit_plan], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
    root_key = selection_key if ref_stamp is None else hashlib.sha256(json.dumps([selection_key,ref_stamp]).encode()).hexdigest()[:16]
    root = Path(output_dir).expanduser().resolve() / (source.stem + '_' + root_key)
    root.mkdir(parents=True, exist_ok=True)
    # Different chapter selections share raw chunk checkpoints. Serialize by
    # source/settings key even when output destinations differ.
    from .pipeline import PROJECT_DIR
    lock_dir = PROJECT_DIR / '.book-locks'
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock = ProjectLock(lock_dir / (key + '.lock')); lock.acquire()
    output_lock = ProjectLock(root / '.audiobook.lock')
    try: output_lock.acquire()
    except BaseException:
        lock.release(); raise
    manifest = root / 'audiobook.json'
    previous = _read_manifest(manifest)
    state = {'source': str(source), 'signature': signature, 'voice': voice,
             'reference_signature': list(ref_stamp) if ref_stamp else None,
             'narration_policy': narration_policy(pronunciation) if semantic or pronunciation else 'legacy',
             'adaptive': bool(adaptive), 'semantic': bool(semantic), 'pronunciation': bool(pronunciation), 'chapter_selection': selection,
             'narration_review': bool(narration_review or selective_asr), 'selective_asr': bool(selective_asr),
             'edit_plan': bool(edit_plan), 'content_cache_requested': bool(content_cache), 'content_cache_active': bool(cache_identity),
             'content_cache_profile': profile, 'performance': {'new_chunks':0,'reused_chunks':0,'copied_chunks':0,'content_cache_hits':0,'content_cache_stored':0,'synthesis_seconds':0.0,'review_seconds':0.0,'merge_seconds':0.0,'content_cache_seconds':0.0}, 'status': 'running', 'chapters_done': 0, 'files': [], 'updated_at': datetime.now().isoformat()}
    def collect_perf(perf):
        for name in state['performance']:
            state['performance'][name] += perf.get(name,0)
    def verify_profile():
        if profile and shared.local_model_profile() != profile:
            raise RuntimeError('Hồ sơ model đã thay đổi trong khi xuất audiobook; hãy chạy lại.')
    old_entries = {}
    previous_files = previous.get('files')
    if isinstance(previous_files, list) and previous.get('reference_signature', 'legacy') == state['reference_signature']:
        old_entries = {x['index']: x for x in previous_files
                       if isinstance(x, dict) and type(x.get('index')) is int and x['index']>0}
    # Preserve later valid chapters even if a prior chapter fails on this run.
    state['files'] = list(old_entries.values())
    try:
        _write_manifest(manifest, state)
        with tempfile.TemporaryDirectory(prefix='.book-plan-', dir=root) as temp:
            plan = []
            total = 0
            if overall_progress: overall_progress(0, 0, 'Đang lập kế hoạch tài liệu')
            idx = 0
            for idx, (title, body) in enumerate(iter_chapters(source, pdf_ocr=pdf_ocr, cancel=cancel,
                    pdf_language=pdf_language, pdf_cache=root/'pdf_ocr_cache',
                    preparation_progress=(lambda d,t,stage: overall_progress(0,0,f'{stage} · {d}/{t}')) if overall_progress else None), 1):
                check_source()
                if selection and not any(a<=idx<=b for a,b in selection): continue
                chunks = narration_chunks(body, chunk_size, semantic=semantic, pronunciation=pronunciation, adaptive=adaptive)
                body_hash = hashlib.sha256(body.encode()).hexdigest()
                if idx in edit_plan:
                    if edit_plan[idx]["body_hash"] != body_hash:
                        raise ValueError("Chương gốc đã thay đổi; hãy mở lại và lưu bản sửa.")
                    apply_segment_edits(chunks, edit_plan[idx]["edits"], chunk_size)
                count = len(chunks)
                if not count: continue
                body_path = Path(temp) / f'{idx}.txt'
                body_path.write_text(body, encoding='utf-8')
                plan.append((idx, title, body_path, count, body_hash, len(body)))
                total += count
            if selection and selection[-1][1]>idx: raise ValueError(f'Tài liệu chỉ có {idx} mục chương; phạm vi vượt giới hạn.')
            if set(edit_plan) - {p[0] for p in plan}: raise ValueError('Chương chỉnh sửa nằm ngoài phạm vi xuất.')
            if not plan: raise ValueError('Tài liệu không có nội dung để tạo giọng.')
            if regeneration and regeneration[-1][1] > plan[0][3]:
                raise ValueError('Số đoạn tạo lại vượt phạm vi chương.')
            planned = {p[0] for p in plan}
            old_entries = {i:e for i,e in old_entries.items() if i in planned}
            state['files'] = list(old_entries.values())
            state.update(chapters_total=len(plan), chunks_total=total, chunks_done=0, chapters_reused=0)
            _write_manifest(manifest, state)
            from .narration_performance import ProgressEstimate
            estimate = ProgressEstimate(total)
            done_all = 0
            reused = 0
            for idx, title, body_path, count, body_hash, chars in plan:
                check_source()
                verify_profile()
                dest = root / f'chapter_{idx:04d}.{format}'
                entry = old_entries.get(idx, {})
                if not regeneration and _valid_chapter(entry, dest, body_hash, cancel):
                    result = str(dest)
                    reused += 1
                    estimate.reset(done_all+count)
                    if progress: progress(idx, count, count, title)
                else:
                    def on_chunk(done, local_total, part):
                        if progress: progress(idx, done, local_total, title)
                        reviewing = part == 'Kiểm tra chất lượng đoạn đọc'
                        remaining = None if reviewing else estimate.observe(done_all+done)
                        if overall_progress:
                            label = f'Chương {idx} · {done}/{local_total}: {title}'
                            if reviewing: label += ' · Kiểm tra chất lượng'
                            elif remaining is not None: label += f' · Ước tính theo nhịp hiện tại: {remaining}'
                            overall_progress(min(done_all+done, max(0,total-1)), total, label)
                    if regeneration:
                        # Invalidate this export before changing shared raw chunks.
                        # Existing chapter audio stays on disk until atomic replacement.
                        old_entries.pop(idx, None)
                        state['files'] = list(old_entries.values())
                        _write_manifest(manifest, state)
                    result = synthesize_long(body_path.read_text(encoding='utf-8'), str(dest), voice=voice,
                            chunk_size=chunk_size, speed=speed, cancel=cancel,
                            project_name=f'book_{key}_{idx}', progress=on_chunk, performance_callback=collect_perf,
                            **({'adaptive':True} if adaptive else {}),
                            **({'cache_identity':cache_identity} if cache_identity else {}),
                            **({'committed_callback':committed_callback} if committed_callback is not None else {}),
                            **({'segment_edits':edit_plan[idx]['edits']} if idx in edit_plan else {}),
                            **({'semantic':semantic,'pronunciation':pronunciation} if semantic or pronunciation else {}),
                            **({'narration_review':True,'selective_asr':selective_asr,'verify_signal':True} if narration_review or selective_asr else {}),
                            **({'regenerate_chunks':tuple(i for a,b in regeneration for i in range(a,b+1))} if regeneration else {}))
                    check_source()
                    entry = {'index': idx, 'title': title, 'file': str(dest), 'characters': chars,
                             'body_hash': body_hash, 'digest': _file_digest(dest, cancel)}
                check_source()
                verify_profile()
                old_entries[idx] = entry
                state['files'] = sorted(old_entries.values(), key=lambda x:x['index'])
                state['chapters_done'] += 1
                done_all += count
                estimate.reset(done_all)
                state['chunks_done'] = done_all
                state['chapters_reused'] = reused
                state['updated_at'] = datetime.now().isoformat()
                _write_manifest(manifest, state)
                if overall_progress: overall_progress(min(done_all,total-1), total, f'Đã hoàn thành chương {idx} · {state["chapters_done"]}/{len(plan)}')
            check_source()
            verify_profile()
            # Timeline describes the selected, completed chapter files in play order.
            # No new TTS, concatenation or audio re-encoding is needed.
            from .audio_tools import audio_duration
            timeline = []
            from fractions import Fraction
            import wave
            cursor = Fraction(0)
            try:
                for entry in state['files']:
                    check_source()
                    duration = entry.get('duration_seconds')
                    if duration is None: duration = audio_duration(entry['file'])
                    if not math.isfinite(duration) or duration <= 0:
                        raise ValueError('Thời lượng chương không hợp lệ')
                    entry['duration_seconds'] = duration
                    step=Fraction(str(duration))
                    if format=='wav':
                        try:
                            with wave.open(str(entry['file']),'rb') as wav:
                                rate=wav.getframerate()
                                frames=wav.getnframes()
                                if rate<=0 or frames<=0 or abs(frames/rate-duration)>1/rate:
                                    raise ValueError('Thông tin thời lượng WAV chương không nhất quán')
                                step=Fraction(frames,rate)
                                entry.update(sample_rate=rate,frames=frames)
                        except wave.Error:
                            # Non-PCM WAV metadata was decoded by audio_duration.
                            pass
                    timeline.append(dict(index=entry['index'], title=entry['title'],
                                         file=Path(entry['file']).name, start_ms=round(cursor*1000),
                                         end_ms=round((cursor+step)*1000)))
                    cursor += step
                state['chapter_timeline'] = timeline
                state['duration_seconds'] = float(cursor)
            except (OSError, ValueError, RuntimeError, EOFError) as exc:
                state['timeline_warning'] = str(exc)
            state['status'] = 'completed'
            _write_manifest(manifest, state)
            if overall_progress: overall_progress(total,total,'Đã xuất audiobook')
    except BaseException as exc:
        state['status'] = 'paused' if isinstance(exc, (Cancelled, InterruptedError, TaskCancelled)) else 'failed'
        state['error'] = str(exc)
        raise
    finally:
        try:
            state['updated_at'] = datetime.now().isoformat()
            _write_manifest(manifest, state)
        finally:
            output_lock.release()
            lock.release()
    return str(root)
