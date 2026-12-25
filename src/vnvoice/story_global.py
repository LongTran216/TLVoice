"""Document-wide identity index and bounded dialogue-run evidence (offline).
Only independent anchors are used. No inferred-to-inferred propagation.
"""
import re
from .story_subject import SUBJECT
from .story_actor import INTRO, PREFIX, END_TAG
from .story_memory import SCENE, SPECIAL

ANCHORS = {'rule','context-compound','context-thought','context-actor-tag','context-actor-post','context-actor-intro','context-subject-tag','context-memory-tag'}
THOUGHT_END = re.compile(r'\b(?:thầm nghĩ trong lòng|nghĩ trong lòng|thầm nghĩ|nghĩ thầm|tự nhủ|thầm hỏi|tự hỏi)\s*[:：]\s*$',re.I)
TAG_END = re.compile(r"\b(?:nói|hỏi|đáp|quát|mắng|hô|gầm lên|chửi to|kêu to|hét lên|lẩm bẩm|lầm bầm|thầm nghĩ|thầm nghĩ trong lòng|tự nhủ|cười một tiếng|cười cười|nhe răng cười một tiếng)\s*[:：]\s*$",re.I)
POSSESSIVE = re.compile(r"^(?:ánh mắt|sắc mặt|thần sắc|tinh thần|khóe miệng|khóe mắt|thân ảnh|vẻ mặt|nội tâm|lửa giận trong lòng)\s+",re.I)
ACTION_START = re.compile(r'\s+(?:tim|khóe miệng|buông|nhe|mang|ôm|vỗ|kiểm tra|ra khỏi|ngồi|đang|đã|vừa|lại|liền|khẽ|cố|bỗng|đột nhiên|lạnh lùng|trong lòng|nhìn|đứng|ngồi|quay|cười|gật|lắc|đưa|hấp tấp|thở|ngây|đờ|nhíu|trợn|chấn động|tức giận|nói|hỏi|đáp|quát|mắng|thầm|không khỏi|vô thần|hưng phấn|siết|bước|chạy|dùng|một cước)\b',re.I)
PRONOUN_SWITCH = re.compile(r'\b(?:hắn|gã|y|anh ấy|anh ta)\b',re.I)
FEM = re.compile(r'\b(?:nàng|cô ấy|cô ta)\b',re.I)

def enrich_global(text, rows, known, cancel=None, *, facts=None):
    from .character_director import _explicit_name
    def check(i):
        if i%128==0 and cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng phân tích truyện')
    from .story_registry import DiscoveryFacts
    if facts is None: facts = DiscoveryFacts.collect(rows, cancel)
    counts, intros = facts.counts, facts.introductions
    names={n.casefold():_explicit_name(n,known) for n in set(intros)|{n for n,c in counts.items() if c>=2}}
    names.update({r.speaker.casefold():r.speaker for r in rows if r.kind=='dialogue' and r.method in ANCHORS and r.speaker not in SPECIAL})
    names.update(known)
    names={k:v for k,v in names.items() if v and v not in SPECIAL}
    if not names:return
    pat=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(names,key=lambda n:(-len(n),n)))+r')(?!\w)',re.I)
    def canonical(m):return names[m.group().casefold()]
    def actor_at_start(s):
        s=PREFIX.sub('',s.strip()); m=pat.match(s)
        return canonical(m) if m and ACTION_START.match(s[m.end():]) else None
    # Explicit inner monologue after a named subject: do not choose an object.
    for i,r in enumerate(rows):
        check(i)
        if r.kind!='dialogue' or r.method!='unknown':continue
        prev=rows[i-1].text.strip()[-900:] if i and rows[i-1].kind=='narration' else ''
        if not prev or SCENE.search(prev):continue
        clause=re.split(r'[.!?。！？;；\n]',prev)[-1].strip()
        tag=TAG_END.search(clause)
        if not tag:continue
        lead=clause[:tag.start()]; actor=actor_at_start(lead)
        # Possessive body-state at clause start, not arbitrary nearest name.
        if not actor:
            poss=POSSESSIVE.match(lead)
            if poss:
                m=pat.match(lead,poss.end())
                if m and not any(canonical(x)!=canonical(m) for x in pat.finditer(lead)):actor=canonical(m)
        if not actor:continue
        # Do not cross a competing named subject or an anonymous human actor.
        if re.search(r'[,，]\s*(?:cô gái|thiếu niên|người kia|ông lão|một người|nàng ta|hắn ta)\b',lead,re.I):continue
        if re.search(r'\b(?:không nói|chưa nói|định nói|muốn nói|nghe nói|nghe thấy|nếu)\b',lead,re.I):continue
        if any(actor_at_start(p) not in (None,actor) for p in lead.split(',')[1:]):continue
        if PRONOUN_SWITCH.search(lead) and FEM.search(lead):continue
        if re.search(r'\b(?:không|chưa|định|muốn|nếu)\s*$',lead,re.I):continue
        r.speaker,r.method,r.review=actor,('context-global-thought' if THOUGHT_END.search(clause) else 'context-global-tag'),'suggested'
    # Consecutive quotation runs: fill only if independent anchors on both ends
    # agree, no narration, no questions, no system/effect, bounded distance.
    # A single trailing actor tag is insufficient for an entire exchange.
    turns=[i for i,r in enumerate(rows) if r.kind=='dialogue']
    anchors={i:rows[i].speaker for i in turns if rows[i].method in ANCHORS and rows[i].speaker not in SPECIAL}
    for j in range(len(turns)):
        check(j); a=turns[j]
        if a not in anchors:continue
        for k in range(j+1,min(j+6,len(turns))):
            b=turns[k]; prev=turns[k-1]
            gap=text[rows[prev].end:rows[b].start]
            if gap.strip() or rows[b].end-rows[a].start>800 or SCENE.search(gap):break
            if rows[b].method.startswith('structure-') or '?' in rows[prev].text or '?' in rows[b].text:break
            if b in anchors:
                if anchors[b]==anchors[a] and all(rows[t].method=='unknown' for t in turns[j+1:k]):
                    for t in turns[j+1:k]:
                        rows[t].speaker,rows[t].method,rows[t].review=anchors[a],'context-global-run','suggested'
                break
            if rows[b].method!='unknown':break
