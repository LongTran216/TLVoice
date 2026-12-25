"""One document identity index and an independent attribution/audit pass.

Evidence is local to a bounded clause or an explicit question/answer pair.
No newly suggested role is an anchor, and confirmed roles are immutable.
"""
import re
from .story_structure import row_narrative_evidence
from .story_subject import SUBJECT, ACTION
from .story_actor import INTRO
from .story_memory import SCENE, SPECIAL

DIRECT = re.compile(r'\b(?P<verb>thầm nghĩ(?: trong lòng)?|nghĩ(?: thầm| trong lòng)?|tự nhủ|thầm hỏi|thầm trả lời|lầm bầm|lẩm bẩm|gào thét|gầm lớn(?: nói)?|quát lớn|hét lớn|hét lên|gầm lên|cười nói|nói tiếp|tiếp tục nói|nói|hỏi|đáp|quát|mắng|hét|hô|chửi|trả lời|lên tiếng|thốt lên|tán thưởng)\s*[:：]\s*$',re.I)
POST = re.compile(r'\b(?P<verb>thầm nghĩ|nghĩ thầm|tự nhủ|thầm hỏi|nói|hỏi|đáp|quát|mắng|gào thét|gầm lên|hét lên|lẩm bẩm|lầm bầm|trả lời)\b',re.I)
THINK = re.compile(r'\b(?:nghĩ|tự nhủ|thầm hỏi|thầm trả lời)\b',re.I)
PRED = re.compile(r'\s+(?:'+ACTION+r'|cũng|còn|không|chưa|đã|đang|vừa|bỗng|hơi|mặt|vẻ mặt|sắc mặt|thần sắc|toàn thân|hai mắt|khóe miệng|ngang ngược|ngu ngơ|nhàn nhạt|hưng phấn|bất giác|hấp tấp|rút|móc|lộ|nổi|nặng|nhẹ|trầm|phẫn nộ|kinh|hoảng|cất|gầm|gào|hô|chửi|mắng|hét|thốt|tán thưởng|nghĩ|thầm|tự nhủ|trả lời|buông|mang|đưa|bật|vô cùng|lớn tiếng|thản nhiên|liên tục|nghiêm túc|chăm chú)\b',re.I)
PREFIX = re.compile(r'^(?:(?:chợt|lúc này|sau đó|nghe vậy|thấy vậy|đột nhiên|lập tức|bấy giờ|giờ phút này|trong lúc này|kinh ngạc qua đi|nghe xong)\s*[,，]?\s+){0,3}',re.I)
BLOCK = re.compile(r'\b(?:không|chưa|định|muốn|nghe|giả vờ|suýt)\s+(?:nói|hỏi|đáp|quát|mắng|nghĩ|hét)\b|\b(?:nếu|chẳng lẽ)\b',re.I)
SWITCH = re.compile(r'(?:^|[,，])\s*(?:một người|người kia|cô gái|thiếu niên|ông lão|bà lão|nàng|hắn|gã|y|cô ấy|anh ấy)\b',re.I)
ANCHORS = {'rule','context-compound','context-thought','context-actor-tag','context-actor-post','context-actor-intro','context-subject-tag','context-memory-tag','context-global-tag'}
UNKNOWN='Chưa xác định'

def check_cancel(cancel,i):
    if i%128==0 and cancel is not None and cancel.is_set():
        raise InterruptedError('Đã dừng phân tích truyện')

class CharacterIndex:
    def __init__(self,rows,known,cancel=None, *, facts=None, include_anchors=True):
        from .character_director import _explicit_name
        from .story_registry import DiscoveryFacts
        if facts is None: facts = DiscoveryFacts.collect(rows, cancel)
        counts, introduced = facts.counts, facts.introductions
        names={n.casefold():_explicit_name(n,known) for n in introduced|{n for n,c in counts.items() if c>=2}}
        if include_anchors:
            names.update({r.speaker.casefold():r.speaker for r in rows if r.kind=='dialogue' and r.method in ANCHORS and r.speaker not in SPECIAL})
        names.update(known)
        self.names={k:v for k,v in names.items() if v and v not in SPECIAL}
        self.pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(self.names,key=lambda n:(-len(n),n)))+r')(?!\w)',re.I) if self.names else None
    def name(self,m):return self.names[m.group().casefold()]
    def head(self,part):
        part=PREFIX.sub('',part.strip()); m=self.pattern.match(part) if self.pattern else None
        if m and (not part[m.end():].strip() or PRED.match(part[m.end():])):return self.name(m)
        return None
    def mentions(self,text):
        return {self.name(m) for m in self.pattern.finditer(text)} if self.pattern else set()


def direct_before(body,index):
    clause=re.split(r'[.!?。！？;；\n]',body.strip()[-1000:])[-1].strip()
    tag=DIRECT.search(clause)
    if not tag or BLOCK.search(clause):return None
    lead=clause[:tag.start()].strip(' ,，')
    # Explicit last named subject in a clause, not the last mentioned object.
    parts=re.split(r'[,，]',lead)
    heads=[index.head(p) for p in parts]
    hits={h for h in heads if h}
    if len(hits)!=1:return None
    first=next(i for i,h in enumerate(heads) if h)
    if any(SWITCH.search(p.strip()) for p in parts[first+1:]):return None
    if re.search(r'\b(?:không|chưa|định|muốn|nghe|suýt)\s*$',lead,re.I):return None
    return next(iter(hits)),bool(THINK.search(tag['verb']))


def direct_after(body,index):
    # Same-line postposed explicit speech tag. Never turn a new paragraph or a
    # following quote's introduction into evidence for this quote.
    if not body or body.startswith(('\n','\r')):return None
    first=re.match(r'([^.!?。！？;；\n]{1,480})[.!?。！？;；]',body[:500].lstrip(' ,，\t—–-'))
    if not first:return None
    clause=first[1].strip()
    if not clause or ':' in clause or '：' in clause or BLOCK.search(clause):return None
    m=index.pattern.match(clause) if index.pattern else None
    if not m:return None
    tail=clause[m.end():]; tag=POST.search(tail)
    if not tag or len(index.mentions(clause))!=1:return None
    # Only tightly linked manner/mental modifiers, not an arbitrary reaction.
    modifier=tail[:tag.start()].strip()
    if not re.fullmatch(r'(?:(?:trong lòng|không khỏi|ngang ngược|vô cùng|lạnh lùng|khinh thường|bất giác|tức giận|hưng phấn|cười khổ|cười lạnh|khẽ|chậm rãi|thản nhiên|đột nhiên|lớn tiếng|trầm giọng|thầm|âm thầm)\s*){0,6}',modifier,re.I):return None
    # No new content after the verb unless an unambiguous manner marker.
    if not re.fullmatch(r'\s*(?:một tiếng|lớn|nhỏ|khẽ|lên)?\s*',tail[tag.end():],re.I):return None
    return index.name(m),bool(THINK.search(tag['verb']))


def unify_evidence(text,rows,known,cancel=None, *, facts=None):
    index=CharacterIndex(rows,known,cancel,facts=facts)
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if r.kind!='dialogue' or r.review=='confirmed' or r.method.startswith(('structure-','external-')) or r.method in {'conflict','manual'}:continue
        before=row_narrative_evidence(rows[i-1])[-1000:] if i and rows[i-1].kind=='narration' else ''
        after=row_narrative_evidence(rows[i+1])[:500] if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        left=direct_before(before,index) if not SCENE.search(before) else None
        right=direct_after(after,index) if not SCENE.search(after) else None
        candidates={x[0] for x in (left,right) if x}
        if len(candidates)>1 or (candidates and r.speaker!=UNKNOWN and r.speaker not in candidates):
            r.speaker,r.method,r.review=UNKNOWN,'conflict','pending'
        elif candidates and r.speaker==UNKNOWN and r.method=='unknown':
            r.speaker=next(iter(candidates));r.method='context-unified-thought' if any(x[1] for x in (left,right) if x) else 'context-unified-direct';r.review='suggested'
    # Preserve all original text/spans; evidence changes labels only.


# Explicit change of actor is stronger negative evidence than a nearby name.
# Do not guess the new speaker from gender or turn order.
_OTHER_ACTOR = re.compile(
    r'(?:\A|[,，;；.!?。！？\n])\s*(?:(?:rồi|lúc này|sau đó|nghe vậy|thấy vậy)\s+){0,2}'
    r'(?:người kia|người còn lại|một người khác|một kẻ khác|người đối diện|'
    r'đối phương|người bên cạnh)\s+(?:(?:khẽ|lại|liền|bỗng|đột nhiên|'
    r'lạnh lùng|lạnh giọng|lớn tiếng|trầm giọng|cười|mỉm cười|cười lạnh|'
    r'cười khổ|chậm rãi|thản nhiên|cất tiếng|cất giọng|không|chưa|định|muốn|suýt)\s+){0,6}'
    r'(?:nói(?: tiếp| rằng)?|hỏi(?: lại)?|đáp(?: lời| lại)?|trả lời|quát|hét|'
    r'thốt lên|lên tiếng|lẩm bẩm|lầm bầm|thầm nghĩ|tự nhủ)'
    r'\s*[:：]\s*$', re.I)


def other_actor_tag(body):
    # Include one extra character to distinguish a real clause boundary from
    # a synthetic start created by truncation. No unbounded scan or copy.
    tail = body[-501:]
    match = _OTHER_ACTOR.search(tail)
    return bool(match and (len(body) <= 500 or match.start() > 0
                          or tail[0] in ',，;；.!?。！？\n'))


def guard_actor_switch(rows, cancel=None):
    """Veto inferred roles when a different, unnamed actor explicitly speaks.

    Run after all heuristic passes so later inference cannot undo the veto.
    Confirmed/manual and imported assignments are not changed.
    """
    for i, row in enumerate(rows):
        check_cancel(cancel, i)
        if (not i or row.kind != 'dialogue' or row.review == 'confirmed'
                or row.method.startswith(('structure-', 'external-'))
                or row.method in {'manual', 'conflict'}):
            continue
        prev = rows[i-1]
        if prev.kind == 'narration' and other_actor_tag(row_narrative_evidence(prev)):
            row.speaker, row.method, row.review = UNKNOWN, 'conflict', 'pending'
