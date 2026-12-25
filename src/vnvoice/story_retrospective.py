"""Independent speech ownership evidence at the boundaries of a quotation.

The retrospective marker binds the subject to the preceding speech event.
A voice description followed by a colon introduces the next turn instead.
No inferred labels or unrestricted turn alternation are used as anchors.
"""
import re
from .story_unified import CharacterIndex, UNKNOWN, check_cancel, other_actor_tag
from .story_evidence_fusion import named_head
from .story_structure import content_type, row_narrative_evidence
from .story_semantic_attribution import MOD

_RETRO = re.compile(r'^nói (?:đến đây|tới đây|xong)\s*[,，]\s*', re.I)
_POSSESSIVE = re.compile(r'^(?:sắc mặt|vẻ mặt|ánh mắt|khuôn mặt|giọng(?: nói)?)\s+(?:của\s+)?', re.I)
# A closed list of overt same-subject predicates, not arbitrary reactions.
_ACTION = re.compile(r'\s+(?:liền |lại |bỗng nhiên |bỗng |đột nhiên |có chút |không hề |lập tức |đã |như ){0,4}(?:ngậm miệng|nhìn về phía|nhìn|quay đầu|đi ra ngoài|tiến vào|cất giọng|hạ giọng|thấp giọng|nói(?: tiếp| thêm)?|do dự|nhớ ra|hiểu ra|thở dài|lặng lẽ|lạnh đi|đỏ lên|hai tay đút túi quần|chậm rãi|chắp tay|có chút tiếc nuối)\b',re.I)
_VOICE = re.compile(r'^giọng(?: nói)?\s+(?:của\s+)?', re.I)
_VOICE_TAIL = re.compile(r'\s+(?:(?:hơi|rất|vẫn|có chút|ngày một|dần dần|trở nên|bỗng nhiên)\s+){0,4}(?:bình thản|lạnh lùng|lạnh nhạt|lãnh đạm|lạnh như băng|lạnh đi|nặng nề|run rẩy|êm dịu|êm tai|sắc nhọn|lí nhí|ỏn ẻn|yếu đi|trầm xuống|cao lên một chút|vang lên|văng vẳng)(?:\s+(?:bên tai|một chút|trong đầu))?\s*(?:[,，.!?。！？]|$)',re.I)
_PRE_VOICE_TAIL = re.compile(r'\s+(?:(?:hơi|rất|vẫn|có chút|ngày một|dần dần|trở nên|bỗng nhiên)\s+){0,4}(?:bình thản|lạnh lùng|lạnh nhạt|lãnh đạm|lạnh như băng|lạnh đi|nặng nề|run rẩy|êm dịu|êm tai|sắc nhọn|lí nhí|ỏn ẻn|yếu đi|trầm xuống|cao lên một chút|vang lên|lạnh như băng, một mảnh sát khí)\s*[:：]\s*$',re.I)

_COMPLETE = re.compile(r'^\s*(?:vừa |mới )?nói xong\s*[.!?。！？]', re.I)
_INTERRUPTED = re.compile(r'^chưa đợi\s+', re.I)

def completion_owner(body,index,known):
    # Explicit completion may follow a layout newline, but not a scene break.
    line=body[:500].lstrip(' \t\r\n').split('\n',1)[0]
    prefix=_INTERRUPTED.match(line)
    rest=line[prefix.end():] if prefix else line
    from .story_registry import _NON_IDENTITY
    if _NON_IDENTITY.match(rest):return None
    name,end=named_head(rest,index,known)
    if not name:return None
    tail=rest[end:]
    if prefix:
        return name if re.match(r'^\s+nói xong\s*[,，]',tail,re.I) else None
    return name if _COMPLETE.match(tail) else None

def retrospective(body,index,known):
    completed=completion_owner(body,index,known)
    if completed:return completed
    if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body): return None
    line=body[:601].lstrip(' \t\r\n').split('\n',1)[0]
    if len(line)>=600:return None
    m=_RETRO.match(line)
    if m:
        rest=line[m.end():]
        # "Nói xong, không đợi X..." does not make X the speaker.
        poss=_POSSESSIVE.match(rest)
        if poss:rest=rest[poss.end():]
        name,end=named_head(rest,index,known)
        if name and _ACTION.match(rest[end:]):return name
    m=_VOICE.match(line)
    if m:
        rest=line[m.end():];name,end=named_head(rest,index,known)
        # A colon before sentence end introduces another quote; no backward inference.
        first=re.split(r'[.!?。！？]',rest,maxsplit=1)[0]
        if name and ':' not in first and '：' not in first and _VOICE_TAIL.match(rest[end:]):return name
    return None

def voice_before(body,index,known):
    line=body[-601:].rstrip(' \t\r\n').rsplit('\n',1)[-1].strip()
    if len(line)>=600:return None
    m=_VOICE.match(line)
    if not m:return None
    rest=line[m.end():];name,end=named_head(rest,index,known)
    if name and _PRE_VOICE_TAIL.fullmatch(rest[end:]):return name
    return None

# Explicit subject + bounded action chain + utterance predicate. Unlike a
# nearest-name heuristic, an object is not allowed to become the subject.
_INTRO = re.compile(r'^(?:lúc này|giờ phút này|sau đó|ba phút sau|một lát sau|nghe vậy|thấy vậy)\s*[,，]\s*',re.I)
_END_SPEECH = re.compile(r'\b(?:nói|hỏi|đáp|trả lời|quát|mắng|giục|thúc giục|lên tiếng|cất giọng|lẩm bẩm|lầm bầm|thốt lên|hét)(?:\s+(?:lớn|mạnh|khẽ|một tiếng|một câu|chói tai một tiếng))?(?:\s+với\s+(?P<recipient>[^:：]{1,80}))?\s*[:：]\s*$',re.I)
_INTRO_MOD = rf'(?:{MOD}|lập tức|trịnh trọng|chân thành|yên lặng|nghi ngờ|nũng nịu|cưng chiều|hoảng sợ|xấu hổ|bán tín bán nghi|nửa đùa nửa thật|hừ lạnh|cười ngọt ngào|cười ha hả|cười cười|giọng trầm thấp|khinh thường|hung hăng|dữ tợn|nặng nề|trong lòng|cũng|mở miệng|mang vẻ mặt hóng chuyện|quát|cười|khẽ|rồi|sau đó|cuối cùng|chỉ|mới|lại|liền|cười làm lành|cười hì hì|yếu ớt|đáng thương|trầm giọng|hạ giọng|phẫn nộ)'
_ONLY_MOD=re.compile(rf'^(?:{_INTRO_MOD}(?:\s+|$))*$',re.I)
# Each comma-delimited action clause must begin with a recognized predicate,
# never a second named person, pronoun, or independent body-part subject.
_ACTION_HEAD=re.compile(rf'^(?:{_INTRO_MOD}\s+)*(?:hít một hơi|gật đầu|lắc đầu|nhíu mày|cau mày|nhún vai|xua tay|phất tay|gãi đầu|bĩu môi|vỗ bàn|vỗ vai|liếc mắt|liếc nhìn|nhìn về phía|nhìn|quay sang|quay đầu|xoa đầu|vuốt đầu|cốc cho|cầm lấy|chỉ vào|thu tay|thu hồi|đảo mắt|đảo qua|ngẩng đầu|đứng dậy|bước ra|bước tới|xoay người|lách ra|đè|đeo|bưng|vung tay|ném|ấn tay|trừng mắt|hờn dỗi|khựng người|do dự|tức đến|hài lòng|có chút|ngồi|suy nghĩ|dậm chân|nở nụ cười|tiến lên|chân phải đạp|chân trái đạp|nhảy vọt|trực tiếp rơi|vẻ mặt giận dữ|miệng toe toét|mắt đỏ hoe|ép mình|vội ho|cười|hừ|thở dài)\b',re.I)
_UNSAFE_CHAIN=re.compile(r'\b(?:nghe|thấy|bảo|khiến|để cho|định|muốn|suýt|giả vờ|chưa|không)\s+(?:[^,，]{0,45}\s)?(?:nói|hỏi|đáp|trả lời|quát|mắng)\b|\b(?:nếu|bởi vì)\b',re.I)
_ACTOR_START=re.compile(r'^(?:hắn|nàng|cô|anh|ông|bà|gã|y|người|đối phương|một người|hai người|chúng|bọn|đám|mọi người)\b',re.I)

# A possessed bodily state can introduce a speech event without a repeated
# grammatical subject: "Sắc mặt X biến đổi, quát lớn:". Require an explicit
# owner, an intransitive state predicate and an immediately following speech
# predicate; never treat an observed person's body as the speaker.
_BODY_OWNER = re.compile(r'^(?:sắc mặt|vẻ mặt|ánh mắt|khóe miệng|thân hình|tinh thần|hai mắt|khuôn mặt|giọng nói)\s+(?:của\s+)?',re.I)
_BODY_STATE = re.compile(r'^(?:biến đổi|chấn động|siết chặt|lóe lên(?: tia [^,，]{1,40})?|nhếch lên|run rẩy|đỏ bừng|trầm xuống|khẽ động|trợn ngược|lạnh đi|tối sầm|sáng lên)$',re.I)
_BODY_SPEECH = re.compile(rf'^(?:{_INTRO_MOD}\s+){{0,5}}(?:nói|hỏi|đáp|trả lời|quát|hét|mắng|lẩm bẩm|lầm bầm|thốt lên|lên tiếng)(?:\s+(?:lớn|mạnh|khẽ|một tiếng|một câu|chói tai một tiếng))?\s*[:：]$',re.I)

def body_owner_intro(clause,index):
    prefix=_BODY_OWNER.match(clause)
    if not prefix or not index.pattern:return None
    rest=clause[prefix.end():]
    actor=index.pattern.match(rest)
    if not actor or not rest[actor.end():].startswith((' ','\t')):return None
    name=index.name(actor)
    parts=[p.strip() for p in re.split(r'[,，]',rest[actor.end():])]
    if len(parts)<2 or len(parts)>5 or not _BODY_STATE.fullmatch(parts[0]) or not _BODY_SPEECH.fullmatch(parts[-1]):return None
    if any(index.mentions(p) or _ACTOR_START.match(p) or _UNSAFE_CHAIN.search(p) for p in parts):return None
    # The middle can contain only a complete same-subject action or a
    # bounded adverbial, not a new independent clause or an unnamed actor.
    if any(not re.fullmatch(r'(?:lập tức|liền|khẽ|vội vàng)?\s*(?:ra hiệu im lặng|hít một hơi|gật đầu|lắc đầu|thở dài|nhíu mày|cười lạnh|hừ lạnh|hạ giọng)',p,re.I) for p in parts[1:-1]):return None
    return name

def action_intro(body,index,known):
    line=body[-601:].rstrip(' \t\r\n').rsplit('\n',1)[-1].strip()
    if len(line)>=600:return None
    # Limit to a complete final sentence, never cross a previous utterance.
    clause=re.split(r'[.!?。！？;；]',line)[-1].strip()
    clause=re.sub(r'^ngay cả\s+','',_INTRO.sub('',clause),flags=re.I)
    if "\ufffc" in clause:return None
    from .story_registry import _NON_IDENTITY
    if _NON_IDENTITY.match(clause):return None
    body_owner=body_owner_intro(clause,index)
    if body_owner:return body_owner
    name,end=named_head(clause,index,known)
    if not name or not clause[end:].startswith((' ','\t')):return None
    tail=clause[end:].strip();speech=_END_SPEECH.search(tail)
    if not speech:return None
    recipient=speech['recipient']
    if recipient:
        from .character_director import _valid_recipient
        if not _valid_recipient(recipient,known):return None
    lead=tail[:speech.start()].strip(' ,，')
    if not lead:return name
    # These idioms describe actual speech, not a negated or prospective one.
    safe_lead=re.sub(r'\b(?:không nhịn được|không khỏi|không yên tâm)\b','',lead,flags=re.I)
    if _UNSAFE_CHAIN.search(safe_lead+' nói') or re.search(r'\b(?:không|chưa|định|muốn|nghe|thấy|suýt)\s*$',safe_lead,re.I):return None
    parts=[part.strip() for part in re.split(r'[,，]',lead)]
    for j,part in enumerate(parts):
        if not part:return None
        if j and (_ACTOR_START.match(part) or (index.pattern and index.pattern.match(part))):return None
        if not (_ONLY_MOD.fullmatch(part) or _ACTION_HEAD.match(part)):return None
        # A conjunction may introduce a second grammatical subject.
        if re.search(r'\b(?:nhưng|còn|trong khi|sau khi|để|mà)\s+(?:hắn|nàng|cô|anh|ông|bà|người)\b',part,re.I):return None
    # A perception verb followed by another named actor and then speech,
    # without an intervening action marker, is grammatically ambiguous.
    last=parts[-1]
    if re.search(r'\b(?:nhìn|liếc nhìn|thấy|nghe)\s+',last,re.I) and index.pattern:
        mentions=list(index.pattern.finditer(last))
        if mentions and not last[mentions[-1].end():].strip():return None
    return name

def voice_bridge(body,index,known):
    if '\n' in body or '\r' in body or len(body)>220:return None
    line=body.strip();m=_VOICE.match(line)
    if not m:return None
    rest=line[m.end():];name,end=named_head(rest,index,known)
    if name and re.fullmatch(_VOICE_TAIL.pattern,rest[end:],re.I):return name
    return None

def enrich_retrospective(rows,known,cancel=None,*,facts=None,index=None):
    index=index if index is not None else CharacterIndex(rows,known,cancel,facts=facts,include_anchors=False)
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(row)!='dialogue' or row.review=='confirmed' or row.method in {'manual','conflict'} or row.method.startswith(('external-','structure-')):continue
        before=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        if other_actor_tag(before):continue
        left=voice_before(before,index,known); method='context-retrospective-voice'
        if not left:
            left=action_intro(before,index,known);method='context-retrospective-intro'
        if not left and i>=2 and content_type(rows[i-2])=='dialogue':
            left=voice_bridge(before,index,known);method='context-retrospective-bridge'
        right=retrospective(after,index,known)
        hits={n for n in (left,right) if n}
        if len(hits)>1 or (hits and row.speaker!=UNKNOWN and row.speaker not in hits):
            row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
        elif hits and row.speaker==UNKNOWN and row.method=='unknown':
            row.speaker,row.method,row.review=next(iter(hits)),method if left else 'context-retrospective-post','suggested'
