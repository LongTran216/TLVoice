"""Independent postposed speech evidence across paragraph layout boundaries."""
import re
from .story_structure import row_narrative_evidence
from .story_unified import CharacterIndex, check_cancel, UNKNOWN
from .story_local_evidence import MANNER

# Only explicit speech predicates; actions alone are not speech evidence.
_TAG = re.compile(rf'^[ \t]*(?:{MANNER}|cung kính|ấp úng|thờ ơ|thiếu kiên nhẫn|cưng chiều|cười|bất đắc dĩ|cười khổ|tự nhiên|khẽ khàng|bỗng nhiên|vừa cười vừa|run giọng)[ \t]+', re.I)
_VERB = re.compile(r'^(?:trả lời|đáp lại|hỏi lại|lên tiếng|thì thầm|lẩm bẩm|lầm bầm|thốt lên|nói|hỏi|đáp|quát|mắng|hét|kêu lên)(?=\W|$)', re.I)
_SUFFIX = re.compile(r'^[ \t]*(?:một (?:tiếng|câu)|với vẻ không chắc chắn|một cách thản nhiên)?[ \t]*(?:[.!?。！？]|[,，](?!\s*(?:nói|hỏi|đáp)\b))', re.I)

def postposed(body,index):
    # A newline after the quote is common in DOCX novels. Never cross a blank
    # paragraph or read a later sentence as the tag.
    if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body):return None
    line=body.lstrip(' \t\r\n')[:400].split('\n',1)[0]
    m=index.pattern.match(line) if index.pattern else None
    if not m:return None
    rest=line[m.end():]
    if not rest.startswith((' ','\t')):return None
    rest=rest.lstrip()
    for _ in range(6):
        tag=_TAG.match(rest)
        if not tag:break
        rest=rest[tag.end():]
    verb=_VERB.match(rest)
    if not verb:return None
    tail=rest[verb.end():]
    if not _SUFFIX.match(tail):return None
    # A comma followed by a different speech introduction is ambiguous.
    if re.search(r'[:：]',line):return None
    return index.name(m)

def enrich_dialogue_context(rows,known,cancel=None,*,facts=None):
    index=CharacterIndex(rows,known,cancel,facts=facts)
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind!='dialogue' or row.review=='confirmed' or row.method in {'conflict','manual'} or row.method.startswith(('structure-','external-')):continue
        if i+1>=len(rows) or rows[i+1].kind!='narration':continue
        name=postposed(row_narrative_evidence(rows[i+1]),index)
        if not name:continue
        if row.speaker==UNKNOWN and row.method=='unknown':
            row.speaker,row.method,row.review=name,'context-dialogue-post','suggested'
        elif row.speaker!=name:
            row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
