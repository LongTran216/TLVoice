"""Bounded independent actor evidence for translated Vietnamese fiction.
No inference from a previously inferred speaker; no global protagonist fallback.
"""
import re
from .story_structure import row_narrative_evidence
from .story_subject import SUBJECT, ACTION, BREAK

SPEAK = r'(?:thầm trả lời|thầm nghĩ|nghĩ thầm|tự nhủ|tự hỏi|thầm hỏi|lẩm bẩm|lầm bầm|tán thưởng|trả lời|lên tiếng|cất tiếng|thốt lên|nói|hỏi|đáp|quát|mắng|hét|kêu)'
THOUGHT = re.compile(r'(?:thầm trả lời|thầm nghĩ|nghĩ thầm|tự nhủ|tự hỏi|thầm hỏi)')
END_TAG = re.compile(r'\b('+SPEAK+r')\s*[:：,，]?\s*$')
INTRO = re.compile(r'\b(?:tên là|tên gọi là)\s+([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]+){1,3})(?=[.!?，,;])')
PRONOUN = re.compile(r'^(?:hắn|nàng|y|cô ấy|anh ấy|lão|gã)\b',re.I)
PREFIX = re.compile(r'^(?:(?:chợt|lúc này|sau đó|nghe vậy|thấy vậy|đột nhiên|lập tức|bấy giờ|nghe xong|nói xong|kinh ngạc qua đi|trong lúc này|trong lòng|khóe miệng|khóe mắt|ánh mắt|tinh thần|nội tâm|sắc mặt|thần sắc|vẻ mặt)\s*[,，]?\s+){0,3}',re.I)
POST_ACTION = re.compile(r'^(?:trong lòng\s+)?(?:lắc đầu|gật đầu|ngây người|đờ ra|choáng váng|thở dài|giật mình|sững sờ|vô thần|cười khổ|cười lớn|điên cuồng cười|suýt nữa cười|trong lòng|không khỏi|tức giận|lẩm bẩm|lầm bầm|thầm nghĩ|tự nhủ|thầm hỏi|nói|hỏi|đáp|quát|mắng)\b',re.I)

def enrich_actors(text,rows,known,cancel=None, *, facts=None):
    from .character_director import _explicit_name
    from .story_registry import DiscoveryFacts
    if facts is None: facts = DiscoveryFacts.collect(rows, cancel)
    counts, introduced = facts.counts, facts.introductions
    names={n:n for n,c in counts.items() if c>=2 and _explicit_name(n,{})}
    names.update({n:n for n in introduced if _explicit_name(n,known)})
    names.update({k:v for k,v in known.items() if v})
    names.update({s.speaker:s.speaker for s in rows if s.kind=='dialogue' and s.method in {'rule','context-compound','context-thought'} and s.speaker!='Chưa xác định'})
    names={k:v for k,v in names.items() if known.get(k.casefold(),v) is not None}
    if not names:return
    pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(names,key=lambda n:(-len(n),n)))+r')(?!\w)',re.I)
    canon={k.casefold():v for k,v in names.items()}
    def identity(m):return canon[m.group().casefold()]
    def left(body):
        body=body.strip()[-900:]
        if BREAK.search(body):return None
        tag=END_TAG.search(body)
        if not tag:return None
        # Last sentence first; comma boundaries can introduce a new named actor.
        clause=re.split(r'[.!?。！？;；\n]',body[:tag.start()])[-1].strip()
        candidates=[]
        for part in re.split(r'[,，]',clause):
            part=PREFIX.sub('',part.strip()); m=pattern.match(part)
            if m and re.match(r'\s+(?:'+ACTION+r'|thầm|tán thưởng|lầm bầm|phẫn nộ|hài lòng|bất giác|một|bỗng|lộ|hướng|đưa|há|đờ|sững|loạng|hấp tấp|nhe|nhếch|chăm chú|trầm|nổi|vẻ|sắc|thần|kích động|hoảng|kinh|nặng|nhẹ)\b',part[m.end():],re.I):candidates.append(identity(m))
        if candidates:return candidates[-1], 'context-actor-thought' if THOUGHT.fullmatch(tag[1]) else 'context-actor-tag'
        # A named possessive phrase (e.g. khóe miệng X) is actor evidence only if unique.
        part=PREFIX.sub('',clause); m=pattern.match(part)
        if m and not part[m.end():].strip():return identity(m),'context-actor-thought' if THOUGHT.fullmatch(tag[1]) else 'context-actor-tag'
        return None
    def right(body,followed):
        body=body.lstrip(' \t\r\n,，—–-')[:600]
        if BREAK.search(body):return None
        # Explicit introduction following an anonymous voice.
        if re.match(r'(?:đột nhiên,?\s*)?(?:bên ngoài[^.!?]{0,100})?\s*(?:vang lên|truyền đến)\s+(?:một\s+)?(?:giọng nói|tiếng nói)',body,re.I):
            m=INTRO.search(body[:350]);
            if m and _explicit_name(m[1],known):return _explicit_name(m[1],known),'context-actor-intro'
        m=pattern.match(body)
        if not m:return None
        tail=body[m.end():].lstrip(); first=re.split(r'[.!?。！？;；\n]',tail)[0]
        if not POST_ACTION.match(first):return None
        # A colon/tag introduces the NEXT quotation, not the preceding one.
        if re.search(r'[:：]',first) or (followed and not re.search(r'[.!?。！？;；]',tail)):return None
        if pattern.search(first):return None
        # Do not assume any action following speech identifies the speaker;
        # explicit thought/speech verbs only, or a tightly linked reaction with no next quote.
        if re.search(r'\b'+SPEAK+r'\b',first,re.I):
            return identity(m),'context-actor-thought' if THOUGHT.search(first) else 'context-actor-post'
        return None
    for i,s in enumerate(rows):
        if i%128==0 and cancel is not None and cancel.is_set():raise InterruptedError('Đã dừng phân tích truyện')
        if s.kind!='dialogue' or s.method!='unknown' or s.speaker!='Chưa xác định':continue
        prev=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        nxt=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        l=left(prev); r=right(nxt,i+2<len(rows) and rows[i+2].kind=='dialogue')
        if l and r and l[0]!=r[0]:s.method='conflict';continue
        if l or r:s.speaker,s.method=l or r;s.review='suggested'
