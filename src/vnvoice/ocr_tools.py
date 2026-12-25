"""Optional OCR for scanned PDF; requires pytesseract, pdf2image, Tesseract and Poppler."""
from pathlib import Path

def ocr_pdf(path, *, language='vie+eng', dpi=200, progress=None, cancel=None, page_timeout=120, pages=None, return_pages=False, on_page=None):
    from .task_runtime import TaskCancelled
    def check_cancel():
        if cancel is not None and cancel.is_set():
            raise TaskCancelled("Đã dừng OCR")
    check_cancel()
    if not 72 <= dpi <= 400 or page_timeout <= 0:
        raise ValueError("DPI hoặc thời gian chờ OCR không hợp lệ")
    source=Path(path)
    if not source.is_file() or source.suffix.lower()!='.pdf':
        raise ValueError('OCR yêu cầu một file PDF hợp lệ.')
    from .media_integrity import source_signature, source_unchanged
    signature=source_signature(source)
    try:
        import pytesseract
        from pdf2image import convert_from_path
    except ImportError as exc:
        raise RuntimeError('Cài thêm: uv sync --extra ocr; cần Tesseract OCR và Poppler trên PATH.') from exc
    from .tesseract_runtime import configure_pytesseract
    configure_pytesseract(languages=language)
    from pypdf import PdfReader
    from .poppler_setup import find_poppler
    poppler=find_poppler()
    if poppler is None: raise RuntimeError("Thiếu Poppler; chạy INSTALL_ALL.bat hoặc đặt VNVOICE_POPPLER_BIN.")
    count=len(PdfReader(str(source)).pages)
    selected = list(range(1,count+1)) if pages is None else list(pages)
    if any(not isinstance(i,int) or not 1<=i<=count for i in selected): raise ValueError("Trang PDF không hợp lệ")
    results=[]
    for done, page_number in enumerate(selected,1):
        index=page_number-1
        check_cancel()
        if not source_unchanged(source, signature): raise RuntimeError('PDF đã thay đổi khi OCR')
        images=convert_from_path(str(source),dpi=dpi,first_page=index+1,last_page=index+1,timeout=page_timeout,thread_count=1,poppler_path=str(poppler))
        if not images:raise RuntimeError(f'Không render được trang {index+1}')
        try:
            check_cancel()
            results.append(pytesseract.image_to_string(images[0],lang=language,timeout=page_timeout))
            check_cancel()
            if on_page: on_page(page_number,results[-1])
        finally:
            for image in images:
                image.close()
        if progress:progress(done,len(selected))
    if not source_unchanged(source, signature): raise RuntimeError('PDF đã thay đổi khi OCR')
    if return_pages: return dict(zip(selected,results))
    text='\n\n'.join(results).strip()
    if not text: raise RuntimeError('OCR không tìm thấy văn bản; giữ nội dung hiện có')
    return text


def extract_pdf_text(path, *, auto_ocr=False, allow_missing=False, cancel=None, language='vie+eng', cache_dir=None, progress=None):
    """Use embedded text, OCR only pages without text when explicitly enabled.

    Pages containing both text and images are not classified as scanned.
    Empty OCR pages are reported rather than silently omitted.
    """
    from pypdf import PdfReader
    from .media_integrity import source_signature, source_unchanged
    from .text_tools import normalize_vietnamese
    stamp = source_signature(path)
    parts = []
    for page in PdfReader(str(path)).pages:
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng đọc PDF')
        parts.append(normalize_vietnamese(page.extract_text() or ''))
    missing = [i for i,t in enumerate(parts,1) if not t]
    if auto_ocr and missing:
        recognized = {}
        cache = None
        if cache_dir is not None:
            import hashlib,json
            key = hashlib.sha256(json.dumps([stamp,language,200,'pdf-page-ocr-v1'],ensure_ascii=False).encode()).hexdigest()
            cache = Path(cache_dir)/key
            cache.mkdir(parents=True,exist_ok=True)
            for i in missing:
                try:
                    item = json.loads((cache/f'{i}.json').read_text(encoding='utf-8'))
                    text = item.get('text','')
                    if isinstance(text,str) and text.strip() and item.get('sha256') == hashlib.sha256(text.encode()).hexdigest():
                        recognized[i] = text
                except (OSError,ValueError,AttributeError): pass
        todo = [i for i in missing if i not in recognized]
        if todo:
            # One Tesseract configuration; per-page checkpoint written after each successful page.
            def save_page(i,text):
                if cache is None or not text.strip(): return
                from .book_jobs import _write_manifest
                if source_unchanged(path,stamp):
                    _write_manifest(cache/f'{i}.json',{'text':text,'sha256':hashlib.sha256(text.encode()).hexdigest()})
            recognized.update(ocr_pdf(path, pages=todo, return_pages=True, cancel=cancel, language=language,
                    on_page=save_page, progress=(lambda done,total: progress(done,total,'OCR trang thiếu văn bản')) if progress else None))
        for i in missing: parts[i-1] = normalize_vietnamese(recognized.get(i,'') or '')
        missing = [i for i,t in enumerate(parts,1) if not t]
    if not source_unchanged(path, stamp): raise RuntimeError('PDF đã thay đổi trong lúc đọc')
    if missing and not allow_missing:
        raise ValueError(f'PDF có {len(missing)} trang chưa có văn bản (trang {missing[:12]}). Bật OCR trang thiếu; nếu vẫn trống, kiểm tra hoặc xuất văn bản đã xác minh.')
    return '\n\n'.join(parts), missing


def export_ocr_text(path, destination, *, language='vie+eng', progress=None, cancel=None):
    """Full-page manual OCR -> UTF-8 TXT; import TXT for edited/full reading."""
    from .media_integrity import source_signature, source_unchanged
    from .task_runtime import TaskCancelled
    import os, tempfile
    source, target = Path(path).resolve(), Path(destination).resolve()
    if target==source or target.suffix.lower()!='.txt': raise ValueError('Chọn file TXT khác với nguồn PDF.')
    stamp = source_signature(source)
    text = ocr_pdf(source, language=language, progress=progress, cancel=cancel)
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.ocr-text-',dir=target.parent) as td:
        stage=Path(td)/'result.txt'
        stage.write_text(text,encoding='utf-8-sig')
        if cancel is not None and cancel.is_set(): raise TaskCancelled('Đã dừng OCR')
        if not source_unchanged(source,stamp): raise RuntimeError('PDF đã thay đổi; giữ nguyên file đích')
        os.replace(stage,target)
    return str(target)
