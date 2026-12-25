from pathlib import Path
import re

def normalize_vietnamese(text: str) -> str:
    text = text.replace("\ufeff", "").replace("\r\n", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def split_text(text: str, max_chars: int = 900):
    if not isinstance(max_chars, int) or max_chars < 1:
        raise ValueError("Kích thước đoạn không hợp lệ")
    text = normalize_vietnamese(text)
    if len(text) <= max_chars:
        return [text] if text else []
    chunks, current = [], ""
    # Split by paragraphs, then sentences if a paragraph is too long.
    units = re.split(r"(?<=[.!?…])\s+|\n+", text)
    for unit in units:
        unit = unit.strip()
        if not unit:
            continue
        if len(unit) > max_chars:
            words = unit.split()
            for word in words:
                if len(word) > max_chars:
                    if current:
                        chunks.append(current)
                        current = ''
                    # Long tokens (URLs, OCR strings, CJK) must not bypass the cap.
                    while len(word) > max_chars:
                        cut = max((word.rfind(c,0,max_chars)+1 for c in '，。！？；、'), default=0)
                        if cut < max_chars//2: cut = max_chars
                        chunks.append(word[:cut]); word = word[cut:]
                    current = word
                    continue
                candidate = (current + " " + word).strip()
                if len(candidate) > max_chars and current:
                    chunks.append(current)
                    current = word
                else:
                    current = candidate
            continue
        candidate = (current + " " + unit).strip()
        if len(candidate) > max_chars and current:
            chunks.append(current)
            current = unit
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks

def read_document(path: str) -> str:
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix in (".txt", ".md", ".csv"):
        return normalize_vietnamese(p.read_text(encoding="utf-8-sig"))
    if suffix == ".pdf":
        from pypdf import PdfReader
        return normalize_vietnamese("\n".join(page.extract_text() or "" for page in PdfReader(str(p)).pages))
    if suffix in (".docx", ".epub"):
        from .document_structure import docx_blocks, epub_blocks
        blocks = docx_blocks(p) if suffix == ".docx" else epub_blocks(p)
        return normalize_vietnamese("\n".join(text for text, _ in blocks))
    raise ValueError(f"Định dạng chưa hỗ trợ: {suffix}")

def parse_conversation(text: str):
    turns = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"Dòng hội thoại thiếu 'Tên nhân vật:': {line}")
        speaker, utterance = line.split(":", 1)
        if not utterance.strip():
            continue
        turns.append((speaker.strip(), utterance.strip()))
    return turns

def make_srt(text: str, chars_per_second: float = 13.0):
    """Creates estimated SRT timing, not forced alignment."""
    chunks = [x.strip() for x in re.split(r"(?<=[.!?…])\s+|\n+", text) if x.strip()]
    def stamp(seconds):
        ms = int(seconds * 1000)
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    out, t = [], 0.0
    for i, chunk in enumerate(chunks, 1):
        duration = max(1.0, len(chunk) / chars_per_second)
        out.append(f"{i}\n{stamp(t)} --> {stamp(t + duration)}\n{chunk}\n")
        t += duration + 0.25
    return "\n".join(out)


def srt_stamp(seconds):
    ms=max(0,round(seconds*1000))
    h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);sec,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{sec:02},{ms:03}"

def split_chapters(text):
    """Heuristic headings for Vietnamese/English books; preserves all text."""
    from .document_structure import HEADING
    starts = []
    offset = 0
    for line in text.splitlines(keepends=True):
        if HEADING.match(line): starts.append((offset, line.strip()))
        offset += len(line)
    if not starts: return [('Toàn bộ tài liệu', text.strip())] if text.strip() else []
    result = []
    if text[:starts[0][0]].strip(): result.append(('Mở đầu', text[:starts[0][0]].strip()))
    for i, (start, title) in enumerate(starts):
        end = starts[i+1][0] if i+1 < len(starts) else len(text)
        result.append((title, text[start:end].strip()))
    return result
