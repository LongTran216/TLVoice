"""Independent bounded evidence; never use a newly proposed role as an anchor."""
import re
from .story_structure import row_narrative_evidence
from .story_unified import CharacterIndex, UNKNOWN, check_cancel, PREFIX
from .story_semantic_attribution import CHAIN, TAIL, MOD, VERB
from .story_subject import NAME
from .character_director import _explicit_name

_ADDRESS = re.compile(rf'^(?:{MOD}[ \t]+){{0,5}}(?:nói với|hỏi|đáp lời|trả lời|quát|mắng|hét với)\s+', re.I)
_SEAT = re.compile(r'^(?:ngồi ở ghế lái|ngồi ở ghế sau|đứng bên cạnh|đứng phía sau|đứng trước mặt)\s+', re.I)
# Introductory perception clause: the main subject AFTER the comma speaks.
_PERCEPTION = re.compile(r'^(?:thấy|nghe thấy|nhìn thấy|nghe vậy|thấy vậy)\s+[^,，.!?。！？;；:：\n]{1,120}[,，]\s*',re.I)
_DIRECT = re.compile(rf'^(?:(?:{MOD}|lại|liền|thuận miệng|vẫn|không nhịn được|không khỏi|ngạc nhiên|cưng chiều|điềm nhiên|cất giọng|trầm giọng)[ \t]+){{0,5}}(?:{VERB})(?=\W|$)',re.I)
_END = re.compile(r'^\s*(?:(?:một (?:tiếng(?: kinh hãi| thất thanh)?|câu)|lại|tiếp|lời|như một đứa trẻ(?: tò mò)?)\s*)?(?:[.!?。！？]|[,，]\s*(?:rồi|sau đó|tay|hai tay|đồng thời)\b)',re.I)

_OBJECT_ACTION = re.compile(r'^(?:vuốt đầu|xoa đầu|quay đầu nhìn|liếc nhìn|quay sang nhìn|nhìn về phía|nhìn|gõ nhẹ vào trán)\s+',re.I)
_SIMPLE_ACTION = re.compile(r'^(?:giơ hai ngón tay|xoa bụng|gật đầu(?: lia lịa)?|lắc đầu|thở dài|nhún vai|phất tay|xua tay|mỉm cười|cười khổ)\s*[,，]\s*(?:rồi\s+)?',re.I)
_GENERIC_RECIPIENT = re.compile(r'^(?:cô phục vụ|người phục vụ|cô gái|ông lão|bà lão|người kia|đối phương|con trai|con gái|mẹ hắn|bố hắn|cha hắn|vợ hắn|chồng bà|mọi người|hắn|nàng|cô|anh|bà|ông)\s*[.!?。！？]',re.I)


def named_head(line,index,known):
    m=index.pattern.match(line) if index.pattern else None
    if m:
        return index.name(m),m.end()
    # Only accept capitalized explicit names at grammatical subject position;
    # never infer from the last name in a sentence or from prior role labels.
    m=re.match(NAME,line)
    if m:
        return _explicit_name(m.group(),known),m.end()
    return None,0


def addressed_post(body,index,known):
    if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body): return None
    line=body.lstrip(' \t\r\n').split('\n',1)[0]
    if not line or "\ufffc" in line or len(line)>400 or ':' in line or '：' in line: return None
    perception=_PERCEPTION.match(line)
    if perception:
        tail=line[perception.end():]; name,end=named_head(tail,index,known)
        if name and tail[end:].startswith((' ','\t')):
            rest=tail[end:].lstrip(); tag=_DIRECT.match(rest)
            if tag and _END.match(rest[tag.end():]): return name
        return None
    line=PREFIX.sub('',line)
    name,end=named_head(line,index,known)
    if not name or not line[end:].startswith((' ','\t')): return None
    rest=line[end:].lstrip()
    action=_OBJECT_ACTION.match(rest)
    if action:
        obj,stop=named_head(rest[action.end():],index,known)
        if not obj or obj==name: return None
        sep=re.match(r'^\s*[,，]\s*(?:rồi\s+)?',rest[action.end()+stop:])
        if not sep: return None
        rest=rest[action.end()+stop+sep.end():]
    else:
        action=_SIMPLE_ACTION.match(rest)
        if action: rest=rest[action.end():]
    tag=_ADDRESS.match(rest)
    if tag:
        obj,stop=named_head(rest[tag.end():],index,known)
        if obj and obj!=name and re.match(r'^\s*[.!?。！？]',rest[tag.end()+stop:]): return name
        if _GENERIC_RECIPIENT.match(rest[tag.end():]): return name
    seat=_SEAT.match(rest)
    if seat:
        tag=CHAIN.match(rest[seat.end():])
        if tag and TAIL.match(rest[seat.end()+tag.end():]): return name
    tag=_DIRECT.match(rest)
    if tag and _END.match(rest[tag.end():]): return name
    return None


def enrich_evidence_fusion(rows,known,cancel=None,*,facts=None,index=None):
    index=index if index is not None else CharacterIndex(rows,known,cancel,facts=facts,include_anchors=False)
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind!='dialogue' or row.review=='confirmed' or row.method in {'manual','conflict'} or row.method.startswith(('structure-','external-')): continue
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        name=addressed_post(after,index,known)
        if not name: continue
        if row.speaker==UNKNOWN and row.method=='unknown':
            row.speaker,row.method,row.review=name,'context-fusion-addressed-post','suggested'
        elif row.speaker!=name:
            row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
