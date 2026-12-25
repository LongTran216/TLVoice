"""Lossless paragraph-local quote recovery and external role alignment."""
import re
from bisect import bisect_left

QUOTES={'“':'”','「':'」','『':'』','«':'»','"':'"'}
SYSTEM=re.compile(r'^(?:chúc mừng người chơi|nhận được nhiệm vụ|hệ thống (?:nhắc nhở|thông báo)|phần thưởng nhiệm vụ|nhiệm vụ thất bại)',re.I)
SOUND=re.compile(r'^(?:lạch cạch|leng keng|choảng|ầm|rầm|bịch|bốp|ầm ầm|rắc|đoàng|phịch|xoẹt|vút)[!.…]*$',re.I)
INFO=re.compile(r'(?im)^\s*(?:Người chơi|Đẳng cấp|Điểm kinh nghiệm(?: \(EXP\))?|Huyền khí|Công pháp|Tất sát kỹ|Đồng hành|Độ thuần thục)\s*:\s*[^\n]+$')

def mask_quoted_evidence(text):
    """Hide quoted material from narration-only rules without shifting offsets.

    A non-whitespace sentinel prevents words on opposite sides of a quote
    from being joined into an apparently valid narrative assertion.
    Unclosed quotes are quarantined to the end of the physical line.
    """
    if not any(c in text for c in QUOTES):
        return text
    chars = list(text)
    stack = []
    for i, c in enumerate(text):
        if c in '\r\n':
            stack.clear()
            continue
        if stack:
            chars[i] = '\ufffc'
            if c == stack[-1]:
                stack.pop()
            elif c in QUOTES:
                stack.append(QUOTES[c])
        elif c in QUOTES:
            stack.append(QUOTES[c])
            chars[i] = '\ufffc'
    # Also cover explicitly introduced multiline quotes recovered by the
    # existing lossless parser, including their closing physical line.
    for start, end in quote_spans(text):
        for i in range(start, end):
            if text[i] not in '\r\n':
                chars[i] = '\ufffc'
    return ''.join(chars)


def mask_narrative_text(text):
    """Keep source offsets, excluding quotes and attribute lines from facts."""
    masked = mask_quoted_evidence(text)
    # INFO is a line grammar; inspect original text even when values are quoted.
    if ':' not in text or not INFO.search(text):
        return masked
    out = []
    offset = 0
    for line in text.splitlines(keepends=True):
        if INFO.fullmatch(line.rstrip('\r\n')):
            out.append(''.join(c if c in '\r\n' else '\ufffc' for c in line))
        else:
            out.append(masked[offset:offset+len(line)])
        offset += len(line)
    return ''.join(out)


def narrative_evidence(entry):
    """Offset-preserving narrative evidence; quoted terms and info are not actors."""
    text = entry['text']
    if entry['kind'] != 'narration' or entry.get('type', 'narration') != 'narration':
        return '\ufffc' * len(text)
    return mask_narrative_text(text)


def row_narrative_evidence(row):
    return narrative_evidence({"kind": row.kind, "type": content_type(row), "text": row.text})


def quote_spans(text, check=lambda i:None):
    """Paragraph-local quotes plus bounded, explicitly introduced typographic continuation."""
    spans=[]; offset=0
    for line in text.splitlines(keepends=True):
        check(offset)
        stack=[]; start=None
        for j,c in enumerate(line.rstrip('\r\n')):
            if j and j % 4096 == 0: check(offset+j)
            if stack and c==stack[-1]:
                stack.pop()
                if not stack: spans.append((start,offset+j+1));start=None
            elif c in QUOTES:
                if not stack:start=offset+j
                stack.append(QUOTES[c])
        # Unmatched quotation is intentionally retained as narration, not guessed.
        offset+=len(line)
    # Recover only explicitly introduced, typographically paired dialogue across
    # consecutive nonempty physical lines. Never carry an ambiguous ASCII quote
    # or cross a chapter, blank line, another opener or an already parsed span.
    lines=text.splitlines(keepends=True); offset=0; pending=None; recovered=[]
    tag=re.compile(r'\b(?:nói|hỏi|đáp|quát|mắng|hét|trả lời|thầm nghĩ|tự nhủ|thốt lên)\s*[:：]\s*$',re.I)
    previous_tag=False
    boundary=re.compile(r'^\s*(?:chương\s+\d+\b|\*{3,}|-{3,})',re.I)
    for line in lines:
        check(offset)
        body=line.rstrip('\r\n')
        introduced=previous_tag
        previous_tag=bool(tag.search(body) and not any(c in QUOTES or c in QUOTES.values() for c in body))
        if pending:
            start,close,age=pending
            # Only one unambiguous closer, at end of line. Nested or competing
            # quotes force fallback to the original paragraph-local parser.
            if not body.strip() or boundary.match(body) or any(c in QUOTES for c in body) or age>=3:
                pending=None
            elif body.count(close)==1 and body.rstrip().endswith(close):
                recovered.append((start,offset+body.index(close)+1));pending=None
                offset+=len(line);continue
            elif close in body: pending=None
            else:
                pending=(start,close,age+1);offset+=len(line);continue
        for opener,close in QUOTES.items():
            if opener=='"' or body.count(opener)!=1 or close in body:continue
            pos=body.index(opener)
            if (tag.search(body[:pos]) or (introduced and not body[:pos].strip())) and body[pos+1:].strip() and not any(c in QUOTES for c in body[pos+1:]):
                pending=(offset+pos,close,1);break
        offset+=len(line)
    # Recovered intervals contain no complete local quotes by construction.
    return sorted(spans+recovered)

# Translated fiction often represents an action's sound with a quoted word.
# Spelling is only a candidate: an explicit local physical event is required.
# Human vocalizations (laughter, screams, interjections, commands) are not SFX.
_EFFECT_TOKEN=re.compile(r'^(?:phanh|oanh|vèo|vút|phốc|ba~|ông|ầm|rầm|rắc|bẹp)(?:[\s,.!…~—–-]+(?:phanh|oanh|vèo|vút|phốc|ba~|ông|ầm|rầm|rắc|bẹp))*[\s,.!…~—–-]*$',re.I)
_EFFECT_SPEECH=re.compile(r'\b(?:nói(?: tiếp| lớn)?|hỏi|đáp(?: lại)?|trả lời|quát|hét(?: lên)?|kêu(?: to| lên)?|gọi|mắng|chửi|lên tiếng|thốt lên|thầm nghĩ|tự nhủ|lẩm bẩm|ra lệnh)(?:\s+(?:lớn|to|lên|khẽ|lại|tiếp|một tiếng)){0,2}\s*[:：,，.。]?\s*$',re.I)
_EFFECT_AFTER_SPEECH=re.compile(r'\b(?:nói|hỏi|đáp|trả lời|quát|hét|kêu|gọi|mắng|thốt lên|lên tiếng|lẩm bẩm|tự nhủ)(?:\s+(?:lớn|nhỏ|lên|một tiếng|lạnh lùng|giận dữ|thật to))?\s*[.!?。！？]$',re.I)
_EFFECT_IMPACT=re.compile(r'\b(?:va chạm|chạm vào nhau|tiếng nổ|tiếng bước chân|tiếng va|oanh kích|trọng kích|oanh tạc|đánh bay|bị đánh trúng|bị đánh nát|đụng vào|đâm vào|đập mạnh|đập nát|vỡ nát|lồng ngực[^.!?\n]{0,40}vỡ|ngực[^.!?\n]{0,40}vỡ|giáng (?:thẳng|mạnh|xuống)|(?:quyền|chưởng|nắm đấm)[^.!?\n]{0,65}(?:đánh ra|đánh xuống|đánh trúng|giáng xuống|bổ vào|oanh ra|oanh kích|trọng kích|tấn công ra|đón đánh|lao bắn ra)|quyền[^.!?\n]{0,40}như (?:pháo|búa tạ)|chưởng[^.!?\n]{0,40}phá tan|phá tan cự chưởng|bị[^.!?\n]{0,40}chụp xuống|một cái tát|dấu ngón tay|chấn động[^.!?\n]{0,40}rung chuyển|cây[^.!?\n]{0,30}đổ sập)\b',re.I)
_EFFECT_MOTION=re.compile(r'\b(?:viên đá[^.!?\n]{0,40}(?:bắn ra|rơi vào)|bóng (?:đen|trắng|áo trắng)[^.!?\n]{0,40}(?:lóe lên|xuyên qua|biến mất)|xuyên qua giữa|trường kiếm hóa thành|bắn ra|bay ra|ném ra|lao ra|nhảy lên cành cây|nhanh chóng xuyên qua|đạo kình phong[^.!?\n]{0,40}(?:xoáy tròn|mà ra))\b',re.I)
_EFFECT_SPURT=re.compile(r'\b(?:máu[^.!?\n]{0,40}(?:phun ra|trào ra|tuôn ra|bắn ra)|phun ra[^.!?\n]{0,40}(?:máu|ngụm nước)|phân loãng văng|bị kình phong chém|kiếm hoa[^.!?\n]{0,40}(?:bão táp|bay lên)|một cái cánh tay bay lên|kiếm đâm ra)\b',re.I)
_EFFECT_ACOUSTIC=re.compile(r'\b(?:tiếng[^.!?\n]{0,40}(?:vang lên|phát ra|nổ mạnh)|âm thanh[^.!?\n]{0,50}(?:vang lên|truyền đến|va chạm)|vù vù vang lên|tiếng nổ|tiếng va chạm|tiếng bước chân)\b',re.I)
_EFFECT_TRAFFIC=re.compile(r'\b(?:xe|tài xế|bàn đạp|chân phanh|phanh xe|tay lái|lái xe|đạp phanh|ô tô|ô-tô|máy bay|tàu hỏa)\b',re.I)

def contextual_effect(body,before,after):
    if not _EFFECT_TOKEN.fullmatch(body) or not re.search(r'[!.…~]',body):return False
    # Keep only contiguous narration. A neighboring quote cannot establish a
    # physical event for this quote. Avoid treating a named call as a noise.
    left=re.split(r'[“”「」『』«»"]',before)[-1]
    right=re.split(r'[“”「」『』«»"]',after)[0]
    left=re.split(r'\n[ \t\r]*\n',left)[-1]
    right=re.split(r'\n[ \t\r]*\n',right)[0]
    if _EFFECT_SPEECH.search(left.rstrip()):return False
    first=re.match(r'\s*[^.!?。！？\n]{1,140}[.!?。！？]',right)
    if first and _EFFECT_AFTER_SPEECH.search(first[0].strip()):return False
    context=left[-180:]+'\n'+right[:200]
    key=re.match(r'[^\s,.!…—–-]+',body)[0].casefold()
    if key=='phanh' and _EFFECT_TRAFFIC.search(context):return False
    if key in ('phanh','oanh','ba~','ầm','rầm','rắc','bẹp'):return bool(_EFFECT_IMPACT.search(context) or _EFFECT_ACOUSTIC.search(context))
    if key in ('vèo','vút'):return bool(_EFFECT_MOTION.search(context) or _EFFECT_ACOUSTIC.search(context))
    if key=='phốc':return bool(_EFFECT_SPURT.search(context))
    if key=='ông':return bool(_EFFECT_ACOUSTIC.search(context))
    return False


def classify_quote(text,start,end):
    body=text[start:end].strip('"“”「」『』«»').strip()
    before=text[max(0,start-150):start];after=text[end:end+100]
    if SYSTEM.match(body) or re.match(r'^đinh[!.…]+\s*(?:chúc mừng (?:người chơi|ký chủ)|nhận được nhiệm vụ|hệ thống (?:nhắc nhở|thông báo))\b',body,re.I):return 'system'
    if re.fullmatch(r'đinh[!.…]*',body,re.I):return 'system'
    if SOUND.fullmatch(body) or re.fullmatch(r'(?:reng(?:\s+reng){1,5}|hộc(?:[.…\s]+hộc){1,5})[.!…\s—–-]*',body,re.I):return 'effect'
    if re.match(r'\s*(?:một tiếng|tiếng vang)',after,re.I):return 'effect'
    if contextual_effect(body,text[max(0,start-200):start],text[end:end+220]):return 'effect'
    # Explicit figurative speech is part of narration, not an actual turn.
    if re.search(r'\b(?:vẻ mặt|ánh mắt|biểu cảm|nét mặt)\s+(?:như thể|tựa như)\s*$',before,re.I):
        return 'narration'
    if re.search(r'\b(?:như thể|như muốn|tựa như)\s+(?:đang\s+)?(?:muốn\s+)?(?:nói|hỏi|quát)\s*[:：]?\s*$',before,re.I):
        return 'narration'
    # Names of techniques/items in a nominal construction (even after a colon).
    if len(body.split())<=8 and not re.search(r'[!?。！？.]',body) and re.search(r'\b(?:công pháp|võ kỹ|bí kíp|kỹ năng|vật phẩm|tuyệt kỹ)\s*[:：]\s*$',before,re.I):
        return 'narration'
    # Explicit metalinguistic usage, not a speech turn.
    if len(body.split())<=8 and not re.search(r'[!?。！？.]$',body) and (re.search(r'\b(?:gọi là|được gọi là|mang tên|thuật ngữ)\s*$',before,re.I) or re.match(r'\s+(?:ở đây|là cách gọi|là tên gọi)\b',after,re.I)):
        return 'narration'
    # A short quoted term followed by an explicit definition question and
    # an immediately following explanatory answer belongs to narration.
    if (len(body.split())<=5 and not re.search(r'[.!?。！？]',body)
            and not before.rsplit('\n',1)[-1].strip()
            and re.match(r'[ \t]+là gì[?？][ \t]*\r?\n[ \t]*Là (?:một |loại |thần thông |công pháp |kỹ năng |tên |vật phẩm )',after,re.I)):
        return 'narration'
    # Inline quoted terminology/ emphasis, not whole-line speech or an explicit tag.
    prefix=before.rsplit('\n',1)[-1].strip()
    if prefix and prefix[-1] not in QUOTES.values() and not re.search(r'[:：,，.!?]$|\b(?:nói|hỏi|đáp|quát|nghĩ|nhủ|mắng|lẩm bẩm)$',prefix,re.I):
        if len(body.split())<=8 and not re.search(r'[!?。！？.]$',body) and not re.match(r'\s*(?:[,，]\s*)?[A-ZÀ-Ỹ][^\n]{0,65}\b(?:nói|hỏi|đáp|quát|nghĩ|nhủ)\b',after):
            return 'narration'
    return 'dialogue'

# Explicitly introduced unquoted interior speech. Classification precedes
# attribution; the introducer stays narration and offsets remain lossless.
_UNQUOTED_THOUGHT = re.compile(
    r'(?m)^[ \t]*(?P<name>[A-ZÀ-Ỹ][a-zà-ỹ]+(?:[ \t]+[A-ZÀ-Ỹ][a-zà-ỹ]+){1,3})'
    r'[ \t]+(?:(?:trong lòng|âm thầm|chợt|bỗng|lại)[ \t]+){0,2}'
    r'(?:thầm nghĩ|nghĩ thầm|tự nhủ|tự hỏi|nghĩ trong lòng)[ \t]*[:：][ \t]*'
    r'(?P<body>[^\r\n]+)(?=\r?$)')
_SELF_THOUGHT = re.compile(r'^(?:chẳng lẽ (?:mình|ta|tôi)\b|(?:mình|ta|tôi)\b|chuyện gì (?:thế này|đã xảy ra)\b|không thể nào\b)',re.I)

def unquoted_thought_spans(text, known, check=lambda i:None):
    """Only a named, explicit thought introduction and one self-oriented sentence.

    No inference from punctuation alone, no cross-paragraph or multi-sentence
    capture, and no quotes (handled by the regular classifier).
    """
    from .character_director import _explicit_name
    for match in _UNQUOTED_THOUGHT.finditer(text):
        check(match.start())
        body=match['body'].rstrip()
        if not body or not _SELF_THOUGHT.match(body):continue
        if any(c in body for c in set(QUOTES)|set(QUOTES.values())):continue
        if not re.fullmatch(r'[^.!?。！？…:：]{1,500}[.!?。！？…]+',body):continue
        if re.search(r'\b(?:ngươi|các vị|đáp lại|trả lời|nói với|hắn nói|nàng nói)\b',body,re.I):continue
        if re.match(r"^(?:Nếu|Giả|Khi|Sau|Trước|Dù|Tuy|Nhưng|Vì|Do|Để|Hễ|Mỗi|Lúc)\b",match["name"]):continue
        name=_explicit_name(match['name'],known)
        if name:yield match.start('body'),match.start('body')+len(body),name


LABELS={'narration':'Dẫn truyện','dialogue':'Lời thoại','thought':'Độc thoại nội tâm','system':'Thông báo hệ thống','effect':'Hiệu ứng âm thanh','info':'Thông tin / thuộc tính'}

def content_type(segment):
    # Explicit type survives manual speaker changes; legacy rows use method fallback.
    explicit=getattr(segment,'subtype','')
    if explicit in LABELS: return explicit
    method=getattr(segment,'method','')
    if method in ('context-thought','context-subject-thought','context-actor-thought','context-memory-thought','context-global-thought','context-scene-thought','context-unified-thought','context-local-thought'):return 'thought'
    if method.startswith('structure-'):return method.split('-',1)[1]
    if segment.kind=='narration' and INFO.fullmatch(segment.text):return 'info'
    return segment.kind

def import_role_docx(source,path,*,cancel=None):
    """Exact ordered non-whitespace alignment, never fuzzy match or trust imported labels."""
    from docx import Document
    from .character_director import Segment
    def check():
        if cancel is not None and cancel.is_set():raise InterruptedError('Đã dừng nhập phân vai')
    check(); doc=Document(str(path)); records=[]
    for table in doc.tables:
        rows=iter(table.rows); header=next(rows,None)
        if header is None:continue
        if [c.text.strip().casefold() for c in header.cells]!=['loại','nội dung','nhân vật']:continue
        for row in rows:
            check(); cells=row.cells
            if len(cells)!=3:raise ValueError('Bảng phân vai phải có 3 cột')
            kind,body,name=(c.text.strip() for c in cells)
            if kind not in ('Dẫn truyện','Lời thoại'):raise ValueError('Loại phân đoạn không hỗ trợ: '+kind)
            if body:records.append((kind,body,name))
    if not records:raise ValueError('Không tìm thấy bảng Loại / Nội dung / Nhân vật')
    positions=[i for i,c in enumerate(source) if not c.isspace()]; compact=''.join(source[i] for i in positions)
    result=[]; cursor=0; index=0
    for kind,body,name in records:
        check(); value=''.join(body.split()); stop=index+len(value)
        if compact[index:stop]!=value:raise ValueError(f'Nội dung không khớp nguồn tại dòng {len(result)+1}; không nhập một phần.')
        end=positions[stop-1]+1 if value else cursor
        dialogue=kind=='Lời thoại'; speaker=(name or 'Chưa xác định') if dialogue else 'Người kể chuyện'
        result.append(Segment(cursor,end,source[cursor:end],'dialogue' if dialogue else 'narration',speaker,'external-import' if dialogue else 'rule','suggested' if dialogue and speaker!='Chưa xác định' else 'pending' if dialogue else 'confirmed'))
        cursor=end; index=stop
    if index!=len(compact):raise ValueError('Bảng phân vai thiếu nội dung cuối truyện')
    if cursor<len(source):result.append(Segment(cursor,len(source),source[cursor:],'narration','Người kể chuyện','rule','confirmed'))
    return result

def import_role_project(source,path,project,chapter_id,*,cancel=None):
    from contextlib import closing
    from .character_director import project_db,parse_story
    with closing(project_db(project)) as db:
        if db.execute("SELECT 1 FROM segments WHERE chapter_id=? AND kind='dialogue' AND review='confirmed' LIMIT 1",(chapter_id,)).fetchone():
            raise ValueError('Chương đã có vai xác nhận. Hãy dùng mã chương mới để nhập Word.')
    rows=import_role_docx(source,path,cancel=cancel)
    local=parse_story(source,cancel=cancel)
    # Compare only exact trimmed source intervals, no fuzzy match of recurring dialogue.
    def bounds(s):
        return s.start+len(s.text)-len(s.text.lstrip()),s.end-len(s.text)+len(s.text.rstrip())
    evidence={bounds(s):s for s in local if s.kind=='dialogue' and s.speaker!='Chưa xác định'}
    for row in rows:
        if cancel is not None and cancel.is_set():raise InterruptedError('Đã dừng nhập phân vai')
        other=evidence.get(bounds(row))
        if row.kind=='dialogue' and other and other.speaker!=row.speaker:
            row.method='external-conflict'
    return rows
