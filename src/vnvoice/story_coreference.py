"""Bounded textual coreference, independent of inferred speaker labels."""
import re
from .story_unified import UNKNOWN, check_cancel, other_actor_tag
from .story_structure import content_type, row_narrative_evidence
from .story_memory import SCENE

# Only a single explicit grammatical subject with a simple, intransitive
# action is accepted as a possible antecedent. No gender guessed from names.
_FOCUS = re.compile(r'\s+(?:(?:khẽ|chợt|bỗng|đột nhiên|lập tức|chậm rãi|vội vàng|liền|lại|hơi)\s+){0,3}(?:nhíu mày|cau mày|gật đầu|lắc đầu|thở dài|ngẩng đầu|cúi đầu|mở mắt|nhắm mắt|đứng dậy|ngồi xuống|ngẩn ra|ngây người|giật mình|mỉm cười|cười khổ|trầm ngâm)\s*$',re.I)
_PRONOUN = r'(?:hắn|nàng|cô ấy|anh ấy|cô ta|anh ta|bà ấy|ông ấy|cô|anh|bà|ông|gã)'
_TAG = re.compile(rf'^({_PRONOUN})\s+(?:(?:khẽ|lại|liền|chậm rãi|thản nhiên|lạnh lùng|bỗng|đột nhiên|vội vàng|từ từ)\s+){{0,4}}(?:nói|hỏi|đáp|trả lời|quát|hét lên|lên tiếng|thì thầm|lẩm bẩm)(?:\s+(?:một tiếng|một câu|lại))?\s*([.!?。！？:：])',re.I)
_BREAK = re.compile(r'\n\s*\n|(?:^|\n)\s*(?:…+|\.{3,}|\*{3,}|Chương\s+\d+)\s*(?:\n|$)',re.I)

def antecedent(body,index):
    if not body or len(body)>500 or _BREAK.search(body) or SCENE.search(body):return None
    sentences=[p.strip() for p in re.split(r'[.!?。！？;；\n]',body) if p.strip()]
    if not sentences:return None
    last=sentences[-1]
    m=index.pattern.match(last) if index.pattern else None
    if not m or not _FOCUS.fullmatch(last[m.end():]):return None
    name=index.name(m)
    # A competing explicit identity anywhere in this short context vetoes it.
    if index.mentions(body)!={name}:return None
    return name

def enrich_coreference(rows,index,cancel=None):
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(row)!='dialogue' or row.review=='confirmed' or row.method in {'manual','conflict'} or row.method.startswith(('external-','structure-')):continue
        if not i or rows[i-1].kind!='narration':continue
        before=row_narrative_evidence(rows[i-1])
        if other_actor_tag(before):continue
        name=antecedent(before,index)
        if not name or i+1>=len(rows) or rows[i+1].kind!='narration':continue
        after=row_narrative_evidence(rows[i+1])
        if re.match(r'^\s*\n[ \t]*\n',after):continue
        tag=_TAG.match(after.lstrip(' \t\r\n'))
        if not tag or tag[2] in ':：':continue
        # Only fill unknowns: this is weaker evidence than a named speech tag.
        if row.speaker==UNKNOWN and row.method=='unknown':
            row.speaker,row.method,row.review=name,'context-bounded-coreference','suggested'

# An explicit identification is stronger than local pronoun continuity.
_IDENT = re.compile(r'^người (?:vừa )?nói (?:chính )?là\s+',re.I)
_MANNER = re.compile(r'\s+(?:(?:sĩ diện|õng ẹo|không chút lưu tình|châm chọc|do dự|lạnh giọng|thấp giọng|trầm giọng|chậm rãi|thản nhiên|cung kính|khẽ|vội vàng|từ tốn|mỉm cười|hào phóng|lớn tiếng|tức giận|mới|lại|liền)\s+){1,4}(?:nói|hỏi|đáp|trả lời|lên tiếng|quát|hét)(?:\s+(?:một tiếng|một câu|lại))?\s*[.!?。！？]',re.I)

def explicit_post(body,index):
    if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body):return None
    line=body[:500].lstrip(' \t\r\n').split('\n',1)[0]
    tag=_IDENT.match(line)
    if tag:
        rest=line[tag.end():];m=index.pattern.match(rest) if index.pattern else None
        if m and re.match(r'\s*[.!?。！？]',rest[m.end():]):return index.name(m)
        return None
    m=index.pattern.match(line) if index.pattern else None
    if m and _MANNER.match(line[m.end():]):return index.name(m)
    # Reuse the bounded action-chain validator on the first complete
    # postposed sentence, rather than scanning arbitrary later narration.
    first=re.match(r'^([^.!?。！？;；:：]{1,400})[.!?。！？]',line)
    if first:
        from .story_retrospective import action_intro
        clause=first[1]
        if len(index.mentions(clause))==1:
            return action_intro(clause+':',index,index.names)
    return None

def enrich_explicit_post(rows,index,cancel=None):
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(row)!='dialogue' or row.review=='confirmed' or row.method in {'manual','conflict'} or row.method.startswith(('external-','structure-')):continue
        if i+1>=len(rows) or rows[i+1].kind!='narration':continue
        name=explicit_post(row_narrative_evidence(rows[i+1]),index)
        if not name:continue
        if row.speaker==UNKNOWN and row.method=='unknown':row.speaker,row.method,row.review=name,'context-explicit-identification','suggested'
        elif row.speaker!=name:row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
