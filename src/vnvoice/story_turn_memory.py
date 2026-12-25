"""Bounded retrospective continuation evidence, independent of predicted labels."""
import re
from .story_unified import CharacterIndex, check_cancel, UNKNOWN
from .character_director import _explicit_name
from .story_subject import NAME
from .story_structure import content_type, row_narrative_evidence

_CONT = re.compile(r'(?P<name>'+NAME+r')[ \t]+(?:nói tiếp|tiếp tục nói)[ \t]*[:：]', re.I)
# Closed actions with no alternate grammatical subject; no arbitrary prose.
_ACTION = r'(?:mím môi|cười rạng rỡ|cười cười|cười tủm tỉm|cười khinh thường|ngẩng đầu|hé mắt|nhướng mày|nhướng mắt|nhướng mí mắt|chắp tay sau lưng|hai tay đút túi quần|vỗ trán|mỉm cười|khó hiểu|nhíu mày|lắc đầu|gật đầu|quay đầu lại)'
_MANNER = r'(?:thản nhiên|chậm rãi|tinh nghịch|từ tốn|tùy ý|thuận miệng|phân tích|thấp giọng|lạnh lùng|khẽ|nhẹ nhàng|mở miệng|tự)'
_POST = re.compile(rf'(?:(?:{_ACTION})[ \t]*[,，][ \t]*){{0,2}}(?:(?:{_MANNER})[ \t]+){{0,3}}(?:nói|hỏi|đáp lại|đáp|trả lời)(?:[ \t]+(?:một cách thản nhiên|qua loa|một tiếng))?[ \t]*[.!?。！？]',re.I)

def post_action(body,index,known):
    if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body):return None
    line=body[:401].lstrip(' \t\r\n').split('\n',1)[0]
    if not line or ':' in line or '：' in line:return None
    m=index.pattern.match(line) if index.pattern else None
    if m:name=index.name(m)
    else:
        m=re.match(NAME,line); name=_explicit_name(m.group(),known) if m else None
    if not name or not line[m.end():].startswith((' ','\t')):return None
    return name if _POST.match(line[m.end():].lstrip()) else None


def enrich_turn_memory(rows, known, cancel=None, *, facts=None,index=None):
    index = index if index is not None else CharacterIndex(rows, known, cancel, facts=facts, include_anchors=False)
    for i, row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind!='dialogue' or row.review=='confirmed' or row.method in {'manual','conflict'} or row.method.startswith(('external-','structure-')):continue
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        name=post_action(after,index,known)
        if name:
            if row.speaker==UNKNOWN and row.method=='unknown':
                row.speaker,row.method,row.review=name,'context-memory-action-post','suggested'
            elif row.speaker!=name:
                row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
            continue
        if row.speaker!=UNKNOWN or row.method!='unknown' or row.review!='pending':continue
        if content_type(row)!='dialogue' or row.text.rstrip('”」』»" \t').endswith(('?', '？')): continue
        if i+2>=len(rows) or rows[i+1].kind!='narration' or rows[i+2].kind!='dialogue': continue
        gap=row_narrative_evidence(rows[i+1])
        if len(gap)>120 or re.search(r'\n[ \t\r]*\n',gap): continue
        m=_CONT.fullmatch(gap.strip())
        if not m: continue
        subject=m['name']; name=_explicit_name(subject,index.names)
        if not name: continue
        nxt=rows[i+2]
        if content_type(nxt)!='dialogue' or nxt.method=='conflict' or (nxt.speaker!=UNKNOWN and nxt.speaker!=name): continue
        # A named continuation directly after a statement is evidence for that
        # statement only. Do not propagate across earlier untagged turns.
        row.speaker,row.method,row.review=name,'context-memory-named-continuation','suggested'
