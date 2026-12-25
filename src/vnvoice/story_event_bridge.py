"""Bounded event bridges between independent textual anchors, not predicted roles."""
import re
from .story_structure import row_narrative_evidence
from .story_unified import check_cancel, direct_before, direct_after, UNKNOWN
from .story_memory import SCENE
from .story_scene_memory import _BREAK

THOUGHT = re.compile(r'\b(?:thầm nghĩ|nghĩ thầm|tự nhủ|tự hỏi)\s*[:：]\s*$',re.I)
REACTION = re.compile(r'\s+(?:khẽ |chợt |bỗng |bất giác )?(?:đờ ra|choáng váng|lắc đầu|trợn tròn hai mắt|siết chặt hai nắm đấm|sững sờ|ngẩn người)\b',re.I)
PREFIX = re.compile(r'^(?:(?:trong phút chốc|ngay lúc đó|lúc này|sau đó|chợt),?\s+)?',re.I)
ANON_WAKE = re.compile(r'\bmột (?:thiếu niên|thanh niên|nam nhân|cô gái|thiếu nữ)\b[^.!?\n]{0,180}\b(?:càu nhàu|lẩm bẩm|lầm bầm)\b[^.!?\n]{0,80}\b(?:tỉnh dậy|tỉnh giấc)\s*[.!?]',re.I)
SELF = re.compile(r'\b(?:mình|lão tử|ta|tôi)\b',re.I)
DOUBT = re.compile(r'^chẳng lẽ (?:mình|ta|tôi) nghe lầm[?？.!…\s]*$',re.I)
BLOCK = re.compile(r'\b(?:nếu|giả sử|chưa|sẽ|định|giả vờ|mơ thấy)\b',re.I)

def eligible(row):
    return row.kind=='dialogue' and row.speaker==UNKNOWN and row.method=='unknown' and row.review!='confirmed'

def reaction_owner(body,index):
    part=PREFIX.sub('',body.strip()); m=index.pattern.match(part) if index.pattern else None
    if not m or not REACTION.match(part[m.end():]):return None
    first=re.split(r'[.!?。！？;；\n]',part)[0]
    if index.mentions(first)!={index.name(m)} or BLOCK.search(first.split(',')[0]):return None
    return index.name(m)

SYSTEM_PLAYER = re.compile(r"\bngười chơi\s+['‘’]([^'‘’\n]{1,80})['‘’]", re.I)
SYSTEM_REACTION = re.compile(r"^(?:[áả]ch|cái gì|chuyện gì|tình huống|thăng cấp|lên cấp|không thể nào|hả|ủa|sao lại)\b", re.I)
SYSTEM_PREFIX = re.compile(r"^(?:liên tiếp )?(?:những |các )?(?:âm thanh điện tử|tiếng nhắc nhở)(?: dễ nghe)? vang lên trong đầu[,，]\s*", re.I)
SYSTEM_POST = re.compile(r"\s+(?:(?:trong lòng|chợt|bỗng|khẽ)\s+)?(?:đờ ra|ngây người|kinh hãi|chấn động|kinh ngạc|sững sờ)\b", re.I)

def system_reaction(rows,i,index,body,after):
    if not SYSTEM_REACTION.match(body):return None
    j=i-1
    # Only contiguous notifications, no inferred speaker anchors.
    while j>=0 and i-j<=12 and rows[j].kind=='narration' and not rows[j].text.strip():j-=1
    if j<0 or rows[j].method!='structure-system':return None
    names={index.names.get(m[1].casefold()) for m in SYSTEM_PLAYER.finditer(rows[j].text)}
    if len(names)!=1 or None in names:return None
    owner=next(iter(names))
    part=SYSTEM_PREFIX.sub('',after.strip())
    part=re.sub(r'^(?:tinh thần|nội tâm)\s+','',part,flags=re.I)
    m=index.pattern.match(part) if index.pattern else None
    if not m or index.name(m)!=owner or not SYSTEM_POST.match(part[m.end():]):return None
    first=re.split(r'[.!?。！？;；\n]',part)[0]
    if index.mentions(first)!={owner} or BLOCK.search(first):return None
    return owner

def thought_chain_owner(before, index):
    # Named experiencer + comma-delimited implicit-subject mental clauses.
    # Each clause must retain a mental/body predicate; reject other named actors.
    part = re.split(r'[.!?。！？;；\n]', before.rstrip())[-1].strip()
    m = index.pattern.match(part) if index.pattern else None
    if not m or BLOCK.search(part): return None
    owner = index.name(m)
    if index.mentions(part) != {owner}: return None
    tail = part[m.end():].strip()
    if not re.match(r'(?:trong lòng|nội tâm)\s+', tail, re.I): return None
    chunks = re.split(r'[,，]', tail)
    if len(chunks) < 2 or len(chunks) > 5: return None
    if not re.fullmatch(r'(?:(?:trong lòng|nội tâm)\s+)?(?:nghiến răng nghiến lợi|thầm nghĩ|nghĩ thầm|tự nhủ|tự hỏi)\s*[:：]', chunks[-1].strip(), re.I): return None
    if not all(re.match(r'(?:trong lòng|nội tâm|hàm răng|hai hàm răng|nắm đấm|hai nắm đấm)\b', c.strip(), re.I) for c in chunks[:-1]): return None
    if re.search(r'\b(?:hắn|nàng|gã|y|người kia|đối phương|ai đó|một người)\b', tail, re.I): return None
    return owner


def enrich_event_bridges(rows,index,cancel=None):
    enrich_thought_episodes(rows,index,cancel)
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if not eligible(row):continue
        before=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        after=row_narrative_evidence(rows[i+1])[:1000] if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        if not after or SCENE.search(after) or _BREAK.search(after):continue
        body=row.text.strip().strip('“”"「」').strip()
        owner=system_reaction(rows,i,index,body,after); method="context-event-system-reaction" if owner else None
        # Anonymous murmuring/waking event followed immediately by named reaction.
        match=ANON_WAKE.match(after.strip())
        if not match:match=ANON_WAKE.search(after.strip()[:300])
        if not method and match and match.start()<100 and not BLOCK.search(after.strip()[:match.end()]) and not index.mentions(after.strip()[:match.end()]):
            owner=reaction_owner(after.strip()[match.end():],index)
            if owner and body.endswith(('?','？','!','！')):method='context-event-introduction'
        # A narrowly defined auditory self-question, independently followed by
        # the named hearer's reaction and an earlier sensory event in narration.
        if not method and DOUBT.fullmatch(body):
            candidate=reaction_owner(after,index)
            if candidate:
                for j in range(i-2,max(-1,i-12),-1):
                    prior=rows[j]
                    if prior.kind!='narration':continue
                    evidence=row_narrative_evidence(prior)
                    if SCENE.search(evidence) or _BREAK.search(evidence):break
                    for clause in re.split(r'[.!?。！？;；\n]',evidence[-1200:]):
                        if index.head(clause)==candidate and re.search(r'\b(?:nghe thấy|nghe được|nghe tiếng|nghe được tiếng|trong đầu vang lên một âm thanh)\b',clause,re.I) and not re.search(r"\b(?:nếu|giả sử|chưa|sẽ|giả vờ|mơ thấy)\b",clause,re.I):
                            owner=candidate;method='context-event-auditory';break
                    if method:break
        # Consecutive mental content: explicit thought introduction on the
        # previous quote AND independent named reaction after this quote.
        if not method and i>=3 and not before.strip() and len(before)<=2 and SELF.search(body):
            prior=rows[i-2]; lead=rows[i-3]
            if prior.kind=='dialogue' and not prior.method.startswith(('structure-','external-')) and lead.kind=='narration' and THOUGHT.search(row_narrative_evidence(lead)[-500:]):
                anchor=direct_before(row_narrative_evidence(lead),index)
                if not anchor and index.pattern:
                    clause=re.split(r'[.!?。！？;；\n]',row_narrative_evidence(lead).rstrip())[-1].strip()
                    m=re.match(r'^(?:Giờ phút này,\s*)?(?:nội tâm|trong lòng)\s+',clause,re.I)
                    if m:
                        n=index.pattern.match(clause,m.end())
                        if n and index.mentions(clause)=={index.name(n)} and not BLOCK.search(clause):anchor=(index.name(n),True)
                candidate=reaction_owner(after,index)
                if anchor and anchor[1] and candidate==anchor[0] and prior.speaker in (UNKNOWN,candidate) and not SCENE.search(row_narrative_evidence(lead)[-500:]):
                    owner=candidate;method='context-event-thought-continuity'
        if not method and body and SELF.search(body):
            candidate=thought_chain_owner(before,index)
            if candidate:
                owner=candidate;method='context-event-thought-chain'
        if not method:
            from .story_scoring import rank
            facts=contextual_role_candidates(before,after,body,index)
            if facts:
                decision=rank(i,facts)
                if decision.proposal:
                    owner=decision.proposal;method='context-event-role-ranking'
        if method and owner and all(x is None or x[0]==owner for x in (direct_before(before,index),direct_after(after,index))):
            row.speaker,row.method,row.review=owner,method,'suggested'

# Bounded episode reconstruction: explicit mental opening, uninterrupted quote
# sequence, and an independent closing reaction. Never use inferred owners.
_EPISODE_CLOSE = re.compile(r'\s+(?:(?:trong lòng|chợt|bỗng|vô cùng|khẽ|bất giác)\s+){0,3}(?:vui vẻ|mừng rỡ|hưng phấn|kinh ngạc|hoang mang|bối rối|choáng váng|đờ ra|sững sờ|lắc đầu|thở dài|siết chặt hai nắm đấm)\b',re.I)
_EPISODE_SELF = re.compile(r'\b(?:ta|tôi|mình|lão tử|bản thân)\b',re.I)
_EPISODE_OTHER = re.compile(r'\b(?:ngươi|các ngươi|các vị|ông|bà|huynh|đệ|tỷ|muội|cậu|cô|anh|em)\b',re.I)

def enrich_thought_episodes(rows,index,cancel=None):
    if not index or not index.pattern:return
    i=0
    while i<len(rows):
        check_cancel(cancel,i)
        if rows[i].kind!='dialogue' or i==0 or rows[i-1].kind!='narration':
            i+=1;continue
        lead=row_narrative_evidence(rows[i-1])[-1000:]
        anchor=direct_before(lead,index)
        system = i>=2 and not lead.strip() and rows[i-2].method=="structure-system" and bool(re.search(r"(?:có muốn|có đồng ý)[^?？]{1,100}[?？]",rows[i-2].text,re.I))
        if (not system and (not anchor or not anchor[1])) or SCENE.search(lead) or _BREAK.search(lead):
            i+=1;continue
        owner=anchor[0] if not system else None; group=[i]; j=i+1
        while j+1<len(rows) and len(group)<8 and rows[j].kind=='narration' and not rows[j].text.strip() and rows[j+1].kind=='dialogue':
            group.append(j+1);j+=2
        i=j
        if len(group)<2 or j>=len(rows) or rows[j].kind!='narration':continue
        after=row_narrative_evidence(rows[j])[:500].strip()
        if SCENE.search(after) or _BREAK.search(after):continue
        first=re.split(r'[.!?。！？;；\n]',after)[0]
        m=index.pattern.match(first)
        if not m or (owner and index.name(m)!=owner) or not _EPISODE_CLOSE.match(first[m.end():]):continue
        owner=index.name(m)
        if index.mentions(first)!={owner} or BLOCK.search(first):continue
        if any(rows[k].speaker not in (UNKNOWN,owner) or rows[k].method in ('conflict','manual') or rows[k].method.startswith(('structure-','external-')) for k in group):continue
        bodies=[rows[k].text.strip().strip('“”"「」').strip() for k in group]
        # A quoted exchange or explicit address is not an uninterrupted thought.
        if any(_EPISODE_OTHER.search(b) or not b or len(b)>650 for b in bodies):continue
        if system:
            notice=rows[group[0]-2].text
            recipients={x.casefold() for x in SYSTEM_PLAYER.findall(notice)}
            if recipients and recipients!={owner.casefold()}:continue
            if not re.match(r"^(?:phải |đương nhiên |tất nhiên )?(?:tiếp nhận|chấp nhận|đồng ý|nhận nhiệm vụ)\b",bodies[0],re.I):continue
            reward=re.search(r"\b\d+\s+điểm kinh nghiệm\b",notice,re.I)
            if not reward or not any(reward[0].casefold() in b.casefold() for b in bodies[1:]):continue
        elif not any(_EPISODE_SELF.search(b) for b in bodies):continue
        right=direct_after(row_narrative_evidence(rows[j]),index)
        if right and right[0]!=owner:continue
        for k in group:
            if eligible(rows[k]): rows[k].speaker,rows[k].method,rows[k].review=owner,('context-event-system-episode' if system else 'context-event-thought-episode'),'suggested'

# A bounded role-aware candidate collector. Names in perception objects do not
# compete with a grammatical owner unless they occupy a subject position.
_IDENTITY = re.compile(r'^(hắn|nàng|y|gã)\s+là\s+[^.!?]{1,150}?\btên là\s+',re.I)
_OWNED_SUBJECT = re.compile(r'^(?:vẻ mặt|sắc mặt|khóe miệng|ánh mắt|hai mắt)\s+(hắn|nàng|y|gã)\b',re.I)
_PERCEPTION = re.compile(r'^(?:thấy|nhìn thấy|nghe thấy|khi thấy)\s+',re.I)
_BODY_AFFECT = re.compile(r'\s+(?:tim đập|trái tim đập|nhiệt huyết sôi trào|trong lòng (?:vui vẻ|hưng phấn|kinh ngạc))\b',re.I)
_AFFECT = re.compile(r'^(?:hưng phấn|vui vẻ|mừng rỡ|kinh ngạc|kích động|hoang mang)\b',re.I)

def contextual_role_candidates(before,after,body,index):
    from .story_unified import DIRECT, other_actor_tag
    from .story_scoring import Evidence
    if not index.pattern or not before or SCENE.search(before) or _BREAK.search(before) or other_actor_tag(before):return []
    # Do not start in the middle of a truncated clause.
    parts=re.split(r'[.!?。！？;；\n]',before[-1600:])
    if len(before)>1600: parts=parts[1:]
    sentences=[s.strip() for s in parts if s.strip()]
    if not sentences:return []
    last=sentences[-1]; facts=[]
    tag=DIRECT.search(last)
    if tag and len(sentences)>=2 and not BLOCK.search(last):
        intro=sentences[-2]; identity=_IDENTITY.match(intro)
        if identity:
            m=index.pattern.match(intro,identity.end())
            if m and not intro[m.end():].strip() and index.mentions(intro)=={index.name(m)}:
                chunks=[c.strip() for c in last[:tag.start()].strip(' ,，').split(',')]
                if len(chunks)==2 and _PERCEPTION.match(chunks[0]):
                    poss=_OWNED_SUBJECT.match(chunks[1]); owner=index.name(m)
                    if poss and poss[1].casefold()==identity[1].casefold() and not index.mentions(chunks[1]) and owner not in index.mentions(chunks[0]):
                        facts.extend([Evidence(owner,'identity',55,'explicit-name-introduction'),Evidence(owner,'subject-role',55,'possessive-pronoun-speech-subject')])
    # Explicit experiencer, body state and emotion, with independent subsequent
    # named action. No inference from name frequency or nearest mention.
    m=index.pattern.match(last)
    if m and _BODY_AFFECT.match(last[m.end():]) and SELF.search(body) and last.endswith((',', '，')) and not BLOCK.search(last):
        owner=index.name(m); chunks=[c.strip() for c in last.rstrip(',，').split(',')]
        if len(chunks)==2 and _AFFECT.match(chunks[1]) and index.mentions(last)=={owner} and not re.search(r'\b(?:hắn|nàng|gã|y|người kia|đối phương|một người)\b',last[m.end():],re.I):
            following=PREFIX.sub('',after.strip()); first=re.split(r'[.!?。！？;；\n]',following)[0]
            fm=index.pattern.match(first)
            explicit_action=bool(fm and index.name(fm)==owner and re.match(r'\s+(?:cân nhắc|suy nghĩ|lựa chọn|gật đầu|lắc đầu|thở dài)\b',first[fm.end():],re.I))
            if (index.head(first)==owner or explicit_action) and index.mentions(first)=={owner} and not BLOCK.search(first):
                facts.extend([Evidence(owner,'experiencer',60,'named-body-affect'),Evidence(owner,'following-action',35,'independent-named-action')])
    return facts
