"""Local explicit speaker-recipient evidence; never infer from turn order."""
import re
from .story_unified import CharacterIndex, UNKNOWN, check_cancel
from .story_subject import NAME
from .character_director import _explicit_name
from .story_structure import content_type, row_narrative_evidence

# Recipient is an object of the speech predicate, not a second speaker.
_TAG = re.compile(r'\s+(?:(?:khẽ|thản nhiên|lạnh lùng|chậm rãi|cung kính|bất đắc dĩ|vội vàng)\s+){0,3}(?:nói với|hỏi|trả lời|đáp lời)\s+', re.I)
_TIME = re.compile(r'^(?:(?:lúc này|giờ phút này|nghe vậy|thấy vậy|đúng lúc này|ngay khi [^,，.!?\n]{1,65})\s*[,，]\s*)', re.I)
_VOCAL = re.compile(r'\s+(?:(?:bỗng nhiên|bỗng|đột nhiên|khẽ|thấp giọng|lạnh lùng|thản nhiên|chậm rãi)\s+){0,3}((?:thét lên|hét lên|kêu lên|quát khẽ|lên tiếng|thốt lên|lẩm bẩm|thì thầm|đáp lại))(?:\s+(?:một tiếng(?: kinh hãi| thất thanh)?|một câu))?\s*(?:[.!。！](?:\s|$)|[,，]\s*(?:theo bản năng|rồi)\s+(?:vòng tay|vung tay|đứng dậy|ngồi xuống|quay đầu|cất bước)\b)',re.I)
_END = re.compile(r'\s*[.!。！](?:\s|$)')

def recipient_post(body, index, known):
    if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body): return None
    line=body[:401].lstrip(' \t\r\n').split('\n',1)[0]
    line=_TIME.sub("",line)
    m=index.pattern.match(line) if index.pattern else None
    if m: name=index.name(m)
    else:
        m=re.match(NAME,line); name=_explicit_name(m.group(),known) if m else None
    if not name:return None
    if _VOCAL.match(line,m.end()):return name
    tag=_TAG.match(line,m.end())
    if not tag:return None
    recipient=index.pattern.match(line,tag.end()) if index.pattern else None
    if recipient is None:return None
    if index.name(recipient)==name:return None
    if not _END.match(line,recipient.end()):return None
    return name

# A bounded speaker/recipient introduction on the same physical line.
_BEFORE = re.compile(r'\s+(?:(?:gật đầu|lắc đầu|mỉm cười|xua tay|thở dài|nhíu mày|quay đầu)\s*[,，]\s*){0,2}(?:(?:khẽ|thản nhiên|chậm rãi|vội vàng)\s+){0,2}(?:nói với|hỏi|trả lời|đáp lời)\s+',re.I)

def recipient_before(body,index):
    line=body[-501:].rstrip(' \t\r\n').rsplit('\n',1)[-1]
    # Do not use a truncated line as a grammatical beginning.
    if len(line)>=501:return None
    line=_TIME.sub('',line.strip())
    m=index.pattern.match(line) if index.pattern else None
    if not m:return None
    tag=_BEFORE.match(line,m.end())
    if not tag:return None
    target=index.pattern.match(line,tag.end())
    if not target or index.name(m)==index.name(target):return None
    if not re.fullmatch(r'\s*[:：]',line[target.end():]):return None
    return index.name(m)


def enrich_scene_dialogue(rows,known,cancel=None,*,facts=None,index=None):
    index=index if index is not None else CharacterIndex(rows,known,cancel,facts=facts,include_anchors=False)
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(row)!='dialogue' or row.review=='confirmed' or row.method in {'manual','conflict'} or row.method.startswith(('external-','structure-')):continue
        before=recipient_before(row_narrative_evidence(rows[i-1]),index) if i and rows[i-1].kind=='narration' else None
        after=recipient_post(row_narrative_evidence(rows[i+1]),index,known) if i+1<len(rows) and rows[i+1].kind=='narration' else None
        if before and after and before!=after:
            row.speaker,row.method,row.review=UNKNOWN,'conflict','pending';continue
        name=before or after
        if not name:continue
        if row.speaker==UNKNOWN and row.method=='unknown':
            row.speaker,row.method,row.review=name,('context-scene-recipient-pre' if before else 'context-scene-recipient-post'),'suggested'
        elif row.speaker!=name:
            row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
