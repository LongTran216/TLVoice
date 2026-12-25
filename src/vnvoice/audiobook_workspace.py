"""Chapter inspector, validated edit plans and exact checkpoint playback."""
from .book_jobs import iter_chapters
import hashlib
import json
from pathlib import Path
from .narration_intelligence import narration_chunks
from .media_integrity import source_signature, source_unchanged


def inspect_chapter(path, chapter, *, chunk_size=800, semantic=False, pronunciation=False,
                    pdf_ocr=False, pdf_language='vie+eng', cancel=None, adaptive=False):
    if type(chapter) is not int or chapter < 1 or not 500 <= chunk_size <= 900:
        raise ValueError('Chương hoặc kích thước đoạn không hợp lệ.')
    stamp = source_signature(path)
    for i, (title, text) in enumerate(iter_chapters(path, pdf_ocr=pdf_ocr,
            pdf_language=pdf_language, cancel=cancel), 1):
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng phân tích.')
        if i == chapter:
            chunks = narration_chunks(text, chunk_size, semantic=semantic, pronunciation=pronunciation, adaptive=adaptive)
            if not source_unchanged(path, stamp):
                raise RuntimeError('Tài liệu đã thay đổi.')
            return {'chapter': i, 'title': title, 'chunks': chunks, 'characters': len(text), 'body': text, 'source': str(Path(path).resolve()), 'source_stamp': stamp}
    raise ValueError('Không tìm thấy chương đã chọn.')


def chunk_digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def apply_segment_edits(chunks, edits, limit):
    result = list(chunks)
    seen = set()
    for edit in edits:
        if not isinstance(edit, dict): raise ValueError('Dữ liệu chỉnh sửa không hợp lệ.')
        i = edit.get('index')
        text = edit.get('text')
        if type(i) is not int or not 1 <= i <= len(chunks) or i in seen:
            raise ValueError('Chỉ mục chỉnh sửa không hợp lệ.')
        if edit.get('original') != chunk_digest(chunks[i-1]):
            raise ValueError('Đoạn gốc đã thay đổi; kiểm tra lại cấu hình chia đoạn.')
        if not isinstance(text, str) or not text.strip() or len(text.strip()) > limit:
            raise ValueError('Đoạn sửa phải có nội dung và không vượt giới hạn ký tự.')
        seen.add(i)
        result[i-1] = text.strip()
    return result


def load_edit_plan(path, source):
    if not path: return {}
    p = Path(path)
    if p.stat().st_size > 4_000_000: raise ValueError('Tệp chỉnh sửa quá lớn.')
    data = json.loads(p.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('version') != 1 or data.get('source') != str(Path(source).resolve()):
        raise ValueError('Tệp chỉnh sửa không thuộc tài liệu này.')
    chapter = data.get('chapter'); edits = data.get('edits')
    if type(chapter) is not int or chapter < 1 or not isinstance(edits, list) or not edits:
        raise ValueError('Tệp chỉnh sửa không hợp lệ.')
    body_hash = data.get("body_hash")
    if not isinstance(body_hash, str) or len(body_hash) != 64:
        raise ValueError("Bản sửa thiếu dấu vân tay chương gốc.")
    return {chapter: {"body_hash": body_hash, "edits": edits}}


def checkpoint_audio(info, index, *, voice, chunk_size, semantic, pronunciation, pdf_ocr, pdf_language, format='wav', edits=(), content_cache=False, adaptive=False):
    from . import pipeline
    from .book_jobs import _file_digest
    from .db import get_voice
    source = Path(info['source'])
    if not source_unchanged(source, info['source_stamp']): raise ValueError('Tài liệu đã thay đổi; mở lại chương.')
    if type(index) is not int or not 1 <= index <= len(info["chunks"]): return None
    signature = _file_digest(source) if source.stat().st_size < 20_000_000 else f'{source.stat().st_size}-{source.stat().st_mtime_ns}'
    if not source_unchanged(source, info['source_stamp']): raise ValueError('Tài liệu đã thay đổi; mở lại chương.')
    from .narration_intelligence import narration_policy, ADAPTIVE_POLICY
    settings = [str(source), signature, voice, chunk_size, 1.0, format]
    if pdf_ocr and source.suffix.lower()=='.pdf': settings += ['pdf_auto_ocr_v1', pdf_language]
    if semantic or pronunciation: settings += [narration_policy(pronunciation), semantic, pronunciation]
    row = get_voice(voice) if voice else None
    ref = row['reference_path'] if row else ''
    ref_signature = ''
    ref_stamp = source_signature(ref) if ref else None
    if ref:
        stat = Path(ref).stat()
        ref_signature = f'{Path(ref).resolve()}:{stat.st_size}:{stat.st_mtime_ns}'
    from . import narration_content_cache as shared
    profile = shared.local_model_profile() if content_cache else None
    cache_identity = [profile, shared.reference_fingerprint(ref)] if profile else None
    if adaptive: settings += [ADAPTIVE_POLICY]
    if cache_identity: settings += [shared.POLICY, cache_identity]
    book_key = hashlib.sha256(json.dumps(settings, ensure_ascii=False).encode()).hexdigest()[:16]
    chunks = info['chunks']
    key = pipeline.narration_key(info['body'], '' if row else voice, ref_signature, chunk_size, 1.0, chunks, semantic, pronunciation, cache_identity, adaptive)
    def playable(audio):
        valid = pipeline._valid_wav(audio)
        if not source_unchanged(source, info['source_stamp']) or (ref and not source_unchanged(ref, ref_stamp)):
            raise ValueError('Tài liệu hoặc mẫu giọng đã thay đổi; mở lại chương.')
        return valid
    if edits:
        changed = apply_segment_edits(chunks, edits, chunk_size)
        variant = pipeline._safe_id(json.dumps([key, 'edited-v1', changed], ensure_ascii=False))
        variant_audio = pipeline.PROJECT_DIR / pipeline._safe_id(f"book_{book_key}_{info['chapter']}" + variant) / f'chunk_{index:05d}.wav'
        if playable(variant_audio): return str(variant_audio)
        if changed[index-1] != chunks[index-1]: return None
    folder = pipeline.PROJECT_DIR / pipeline._safe_id(f"book_{book_key}_{info['chapter']}" + key)
    audio = folder / f'chunk_{index:05d}.wav'
    return str(audio) if playable(audio) else None
