"""Explicit speech with a bounded same-subject action chain; no turn-order guessing."""
import re
from .story_structure import row_narrative_evidence
from .story_unified import CharacterIndex, check_cancel, UNKNOWN
from .story_local_evidence import MANNER
from .story_subject import NAME
from .story_unified import PREFIX
from .story_memory import SCENE
from .character_director import _explicit_name

# Speech predicate must belong to the grammatical subject, not an object.
MOD = rf'(?:{MANNER}|cười|cười nói|vui mừng|bất đắc dĩ|ấp úng|thờ ơ|cung kính|tức giận|giận dỗi|tự nhiên|thiếu kiên nhẫn|bỗng nhiên|vừa cười vừa|run giọng|nhẹ nhàng|bình tĩnh|khó tin|kinh ngạc|hài lòng|cảm khái|bất giác|thản nhiên|khẽ khàng|không yên tâm|bỗng|từ từ|bình thản|lạnh nhạt)'
ACTION = r'(?:gật đầu(?: lia lịa)?|lắc đầu|nhíu mày|cau mày|mỉm cười|cười khổ|cười lạnh|nhún vai|xua tay|thở dài|nhếch môi|bĩu môi|gãi đầu|ngẩn ra|ngây người|cười khẽ|cười lớn|bật cười)'
VERB = r'(?:trả lời|đáp lại|đáp lời|hỏi lại|lên tiếng|thì thầm|lẩm bẩm|lầm bầm|thốt lên|quát khẽ|quát lớn|hét lớn|hét lên|thét lên|xin tha|kêu lên|thúc giục|giục|nói|hỏi|đáp|quát|mắng|hét)'
CHAIN = re.compile(rf'^(?:(?:{ACTION})(?:[ \t]*[,，][ \t]*|[ \t]+(?:rồi[ \t]+)?))?(?:{MOD}[ \t]+){{0,5}}(?P<verb>{VERB})(?=\W|$)',re.I)
TAIL = re.compile(r'^[ \t]*(?:(?:một (?:tiếng(?: thất thanh| kinh hãi)?|câu)|một cách (?:thản nhiên|bình thản)|với vẻ (?:không chắc chắn|ngạc nhiên)|lại|tiếp)[ \t]*)?(?:[.!?。！？]|[,，])')

def post_evidence(body,index,known):
    if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body):return None
    line=body.lstrip(' \t\r\n')[:400].split('\n',1)[0]
    if not line or ':' in line or '：' in line or line.rstrip().endswith((',', '，')):return None
    line=PREFIX.sub('',line)
    m=index.pattern.match(line) if index.pattern else None
    # Explicit capitalized names can be introduced once; do not require frequency.
    if m is None:
        m=re.match(NAME,line)
        name=_explicit_name(m.group(),known) if m else None
    else:name=index.name(m)
    if not name or not line[m.end():].startswith((' ','\t')):return None
    rest=line[m.end():].lstrip(); tag=CHAIN.match(rest)
    if not tag or not TAIL.match(rest[tag.end():]):return None
    return name

# A named subject may perform a narrowly enumerated action on another
# person, then explicitly speak. The object is never a speaker candidate.
OBJECT_ACTION = re.compile(r'^(?:vuốt đầu|xoa đầu|liếc nhìn|quay sang nhìn|nhìn về phía|nhìn|gõ nhẹ vào trán)\s+',re.I)
PRE_TAG = re.compile(rf'^(?:{MOD}[ \t]+){{0,5}}(?:{VERB})(?:[ \t]+với[ \t]+(?P<recipient>.+?))?[ \t]*[:：]$',re.I)
TIME_PREFIX = re.compile(r'^(?:[Bb]a|[Hh]ai|[Mm]ột|[Vv]ài|[Nn]ăm|[Mm]ười) (?:phút|giây) sau,\s*')

def named_action(body,index,known,pre=False):
    line=body.strip() if pre else body.lstrip(' \t\r\n')
    if pre:line=line.rsplit('\n',1)[-1].strip()
    else:
        if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body):return None
        line=line.split('\n',1)[0]
        if ':' in line or '：' in line or line.rstrip().endswith((',', '，')):return None
    if len(line)>400 or SCENE.search(line):return None
    line=TIME_PREFIX.sub('',PREFIX.sub('',line))
    m=index.pattern.match(line) if index.pattern else None
    if not m:return None
    if not line[m.end():].startswith((' ','\t')):return None
    name=index.name(m); rest=line[m.end():].lstrip()
    if pre:
        tag=PRE_TAG.fullmatch(rest)
        if tag and (not tag['recipient'] or (index.pattern and index.pattern.fullmatch(tag['recipient']))):return name
        # Permit a complete simple action chain with a following speech tag.
        tag=CHAIN.match(rest)
        if tag and re.fullmatch(r'\s*[:：]',rest[tag.end():]):return name
    action=OBJECT_ACTION.match(rest)
    if not action:return None
    obj=index.pattern.match(rest,action.end()) if index.pattern else None
    if not obj:return None
    tail=rest[obj.end():]
    sep=re.match(r'^[ \t]*[,，][ \t]*(?:rồi[ \t]+)?',tail)
    if not sep:return None
    tail=tail[sep.end():]
    if pre:
        tag=PRE_TAG.fullmatch(tail)
        if tag and (not tag['recipient'] or index.pattern.fullmatch(tag['recipient'])):return name
    else:
        tag=CHAIN.match(tail)
        if tag and TAIL.match(tail[tag.end():]):return name
    return None

def enrich_semantic_attribution(rows,known,cancel=None,*,facts=None):
    index=CharacterIndex(rows,known,cancel,facts=facts)
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind!='dialogue' or row.review=='confirmed' or row.method in {'manual','conflict'} or row.method.startswith(('structure-','external-')):continue
        before=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        # Only inspect bounded edges of the narration; no inferred anchors.
        line=before.rstrip(' \t\r\n').rsplit('\n',1)[-1] if not re.search(r'\n[ \t\r]*\n[ \t\r]*$',before) else ''
        left=named_action(line,index,known,pre=True) if len(line)<=400 else None
        right=post_evidence(after,index,known) or named_action(after[:401],index,known)
        hits={x for x in (left,right) if x}
        if len(hits)>1:
            row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
            continue
        if not hits:continue
        name=hits.pop()
        if row.speaker==UNKNOWN and row.method=='unknown':
            row.speaker,row.method,row.review=name,'context-semantic-action-post','suggested'
        elif row.speaker!=name:
            row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
