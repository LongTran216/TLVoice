"""Text-only focal perspective state. Observed presence is not exhaustive presence.
Never promote a predicted dialogue owner into the state. Conservative abstention
at unparsed actor switches; bounded persistence, no whole-document protagonist.
"""
import re
from dataclasses import dataclass, field
from .story_unified import check_cancel, UNKNOWN, direct_after, direct_before
from .story_memory import SCENE
from .story_scene_memory import _BREAK
from .story_scene_state import movement_events
from .story_structure import mask_narrative_text, row_narrative_evidence
from .story_subject import NAME, SUBJECT

WAKE = re.compile(r'\s+(?:chợt |vừa |bỗng |đột nhiên )?(?:ngồi bật dậy từ trên giường|ngồi bật dậy trên giường|bật dậy khỏi giường|tỉnh giấc|tỉnh dậy|mở mắt tỉnh lại)\b', re.I)
WAKE_NAME = re.compile(r'^('+NAME+r'?)(?=\s+(?:chợt |vừa |bỗng |đột nhiên )?(?:ngồi bật dậy|bật dậy|tỉnh giấc|tỉnh dậy|mở mắt))')
ALONE = re.compile(r'\s+(?:(?:đang |vẫn )?ở một mình|(?:đang |vẫn )?ngồi một mình|(?:đang |vẫn )?đứng một mình)(?:\s+trong (?:phòng|căn phòng))?$',re.I)
ALONE_NAME = re.compile(r'^('+NAME+r'?)(?=\s+(?:đang |vẫn )?(?:ở|ngồi|đứng) một mình)')
UNREAL = re.compile(r'\b(?:nếu|giả sử|mơ thấy|tưởng tượng|nghe nói|chưa|sẽ|định|giả vờ)\b', re.I)
PRON = re.compile(r'\b(hắn|nàng|anh ta|cô ta|anh ấy|cô ấy|gã|y)\b', re.I)
COGNITION = re.compile(r'\b(?:sực nhớ|chợt nhớ|nhớ ra|nhận ra|hoang mang|bối rối|ngỡ ngàng|tự hỏi|thầm nghĩ|nghĩ thầm|tự nhủ|chợt hiểu|ý thức được)\b', re.I)
# A bounded grammatical construction: named experiencer + mental predicate.
# The complement is a remembered entity, not evidence of physical presence.
MENTAL_HEAD = re.compile(r'^\s+(?:(?:lại|bỗng|chợt|bất giác|đột nhiên|trong lòng)\s+){0,3}(?:sực nhớ|chợt nhớ|nhớ lại|nhớ tới|nhớ đến|nghĩ tới|nghĩ đến|thầm nghĩ|nghĩ thầm|tự nhủ|tự hỏi)(?=\s|[:,：]|$)',re.I)
EXPLICIT_THOUGHT = re.compile(r'\s+(?:(?:lại|bỗng|chợt|bất giác|đột nhiên|trong lòng|âm thầm)\s+){0,3}(?:thầm nghĩ|nghĩ thầm|tự nhủ|tự hỏi|nghĩ trong lòng|thầm tự hỏi)\s*[:：]\s*$',re.I)


def explicit_thought(part,index):
    # A complete named thought introduction, not an arbitrary nearby name.
    from .character_director import _explicit_name
    tag=EXPLICIT_THOUGHT.search(part)
    if not tag:return None
    head=part[:tag.start()].strip()
    if index.pattern and index.pattern.fullmatch(head):
        return index.name(index.pattern.fullmatch(head))
    if re.fullmatch(NAME,head):return _explicit_name(head,index.names)
    return None

MENTAL_SWITCH = re.compile(r'[,，:]|\b(?:rằng|thì|nhưng|trong khi|còn|và|rồi|nói|hỏi|đáp|kể|nghe|thấy|nhìn|gặp|đứng|ngồi|bước|đến bên|ở cạnh)\b',re.I)


def mental_owner(part,index):
    m=index.pattern.match(part) if index.pattern else None
    if not m:return None
    predicate=MENTAL_HEAD.match(part[m.end():])
    if not predicate:return None
    tail=part[m.end()+predicate.end():].strip(' :：')
    # Only simple complements, never nested clauses or an actor switch.
    if tail and not index.pattern.fullmatch(tail):return None
    if MENTAL_SWITCH.search(tail):return None
    return index.name(m)

# Resolve a pronoun only with an independently established focal actor.
# Temporal introductory phrases do not change the grammatical subject.
PRON_HEAD = re.compile(r'^(?:(?:sau đó|lúc này|ngay lúc đó|một lúc sau|bấy giờ),?\s+)?(hắn|nàng|anh ta|cô ta|anh ấy|cô ấy|gã|y)(?=\s)', re.I)


def pronoun_mental_owner(part,state,index):
    if not state.actor or state.blocked or state.observed != {state.actor}:
        return None
    m=PRON_HEAD.match(part)
    if not m or (state.pronoun and m[1].casefold()!=state.pronoun):return None
    predicate=MENTAL_HEAD.match(part[m.end():])
    if not predicate:return None
    tail=part[m.end()+predicate.end():].strip(' :：')
    if tail and (not index.pattern or not index.pattern.fullmatch(tail)):return None
    if MENTAL_SWITCH.search(tail):return None
    return m[1].casefold()


BODY = re.compile(r'\b(?:ánh mắt|đôi mắt|vẻ mặt|sắc mặt|trong lòng|đầu óc|khiến|làm cho)\s+(?:của\s+)?$', re.I)
ACTION = re.compile(r'\b(?:choáng váng|đưa tay|xoa đầu|vỗ trán|nhìn quanh|ngồi dậy|mở mắt|nhíu mày|thở dài|hoang mang|sực nhớ|chợt nhớ|nhớ ra|nhận ra|tự nhủ|tự hỏi|thầm nghĩ|nghĩ thầm)\b', re.I)
OTHER = re.compile(r'\b(?:một người|người kia|người khác|ai đó|có người|giọng nói|tiếng nói|cô gái|thiếu nữ|nam nhân|nữ nhân|ông lão|bà lão|hai người|mọi người|bên cạnh|đối diện|bước vào|đi vào|xuất hiện|đáp lại|trả lời|hỏi hắn|hỏi nàng)\b', re.I)
SELF_QUESTION = re.compile(r'^(?:đây là đâu|mình đang ở đâu|ta đang ở đâu|tôi đang ở đâu)[?？.!…\s]*$',re.I)
FIRST = re.compile(r'^(?:mình|ta|tôi)\b', re.I)
INTERJECTION = re.compile(r'^(?:ừm|ưm|hửm|hử|ừ|a|ơ|ồ|hả)[.!?…\s]*$', re.I)
ADDRESS = re.compile(r'\b(?:ngươi|các ngươi|cậu|các bạn|các vị|ông|bà|huynh|đệ|tỷ|muội)\b',re.I)
# Narrative functions describe evidence, not the author's unknowable intent.
# Restrict implicit experiencers to grammatical heads, not keywords anywhere.
SENSORY_HEAD = re.compile(r'^(?:đầu (?:đau|nhức)|tim đập|toàn thân (?:đau|run)|cơn đau|cảm giác (?:đau|lạnh|nóng|choáng)|những ký ức|ký ức|một cảm giác|trong đầu|trong lòng)\b', re.I)
SENSORY_EVENT = re.compile(r'\b(?:đau|nhức|run|đập|truyền đến|xuất hiện|hiện lên|dâng lên|tràn vào|ùa về|choáng|khó tin|hoang mang)\b', re.I)
SENSORY_BLOCK = re.compile(r'\b(?:của|nói|hỏi|đáp|kể|nhìn|thấy|nghe|rằng|nhưng|trong khi|còn|người|hắn|nàng|gã|y|anh ta|cô ta)\b', re.I)
SELF_REFLECTION = re.compile(r'^(?:chẳng lẽ (?:mình|ta|tôi)\b|(?:mình|ta|tôi)\b|chuyện gì (?:thế này|đã xảy ra)|không thể nào)[^\n]*$', re.I)

def narrative_function(part,index):
    if SCENE.search(part) or _BREAK.search(part):return 'boundary'
    if UNREAL.search(part):return 'uncertain'
    if OTHER.search(re.sub(r'\bxuất hiện trong đầu\b','',part,flags=re.I)):return 'uncertain'
    if (SENSORY_HEAD.search(part) and SENSORY_EVENT.search(part)
            and not re.search(r"[,，:：]",part) and not SENSORY_BLOCK.search(part) and not index.mentions(part)):
        return 'implicit-experience'
    return 'other'

@dataclass
class Focus:
    actor: str | None = None
    pronoun: str | None = None
    observed: set = field(default_factory=set)
    mentions: set = field(default_factory=set)
    departed: set = field(default_factory=set)
    blocked: bool = False
    depth: int = 0
    cognitive: bool = False
    mental: bool = False
    explicit_thought: bool = False
    thought_turns: int = 0
    experience: bool = False
    experience_turns: int = 0
    def clear_focus(self):
        self.actor=None; self.pronoun=None; self.depth=0; self.cognitive=False; self.mental=False;self.explicit_thought=False;self.thought_turns=0;self.experience=False;self.experience_turns=0


def wake_owner(part,index):
    from .character_director import _explicit_name
    m=index.pattern.match(part) if index.pattern else None
    if m and WAKE.match(part[m.end():]): return index.name(m)
    m=WAKE_NAME.match(part)
    if m and WAKE.match(part[m.end():]): return _explicit_name(m[1],index.names)
    return None


def clauses(body):
    return (p.strip() for p in re.split(r'[.!?。！？;；\n]+',body) if p.strip())


def update(state,body,index,*,frame=None):
    body=mask_narrative_text(body)
    # Large unparsed gaps invalidate the local perspective, but do not prove absence.
    if (frame.boundary if frame is not None else SCENE.search(body) or _BREAK.search(body)):
        frame=None
        state=Focus()
        cuts=[m.end() for pat in (SCENE,_BREAK) for m in pat.finditer(body)]
        body=body[max(cuts):]
    if len(body)>2500:
        state.clear_focus();state.blocked=True;return state
    for part in (frame.parts if frame is not None else clauses(body)):
        state.mental=False;state.explicit_thought=False;state.thought_turns=0;state.experience=False
        state.depth+=1
        if state.depth>12:state.clear_focus()
        if UNREAL.search(part):
            state.clear_focus();state.blocked=True;continue
        movement=movement_events(part,index)
        if movement:
            for event in movement:
                if event.state=='departed':
                    state.observed.discard(event.actor);state.departed.add(event.actor)
                    if state.actor==event.actor:state.clear_focus()
                else:
                    state.observed.add(event.actor);state.departed.discard(event.actor)
                    state.clear_focus()
                state.cognitive=False
            continue
        # Explicit solitude is a new positive scene anchor, not an assumption
        # inferred from one observed actor or the absence of names.
        alone=ALONE_NAME.match(part)
        if alone and ALONE.fullmatch(part[alone.end():]):
            from .character_director import _explicit_name
            name=_explicit_name(alone[1],index.names)
            if name:
                state=Focus(actor=name,observed={name},mentions=set(state.mentions),departed=state.departed-{name});continue
        explicit=explicit_thought(part,index)
        if explicit and explicit not in state.departed:
            state.observed.add(explicit);state.mentions.add(explicit)
            state.actor=explicit;state.pronoun=None;state.depth=0
            state.cognitive=True;state.mental=True;state.explicit_thought=True;state.thought_turns=0
            # Explicit named attribution is local, not proof that other actors are absent.
            continue
        bound=pronoun_mental_owner(part,state,index)
        if bound and not OTHER.search(part):
            state.mentions.update(index.mentions(part))
            state.pronoun=bound;state.depth=0;state.cognitive=True;state.mental=True
            state.explicit_thought=bool(EXPLICIT_THOUGHT.search(part))
            continue
        mental=mental_owner(part,index)
        if mental and mental not in state.departed and not state.blocked and not OTHER.search(part):
            state.mentions.update(index.mentions(part))
            state.observed.add(mental);state.actor=mental;state.pronoun=None
            state.depth=0;state.cognitive=True
            state.mental=bool(re.search(r"\b(?:thầm nghĩ|nghĩ thầm|tự nhủ|tự hỏi)\s*[:：]?\s*$",part,re.I)) or state.observed=={mental}
            continue
        function=narrative_function(part,index) if state.actor and SENSORY_HEAD.search(part) else 'other'
        if OTHER.search(part) and function!='implicit-experience':
            state.clear_focus();state.blocked=True;continue
        owner=wake_owner(part,index)
        head=index.head(part)
        # A previously unseen named grammatical subject is still evidence of
        # another actor. Do not assume all characters are registered already.
        if not head:
            from .character_director import _explicit_name
            candidate=SUBJECT.match(part)
            if candidate:head=_explicit_name(candidate[1],index.names)
        state.mentions.update(index.mentions(part))
        if owner or head:
            name=owner or head
            # A previously departed actor mentioned in narration is not
            # automatically present again: require explicit return or solitude.
            if name in state.departed:
                state.clear_focus();state.blocked=True;continue
            state.observed.add(name)
            if owner or COGNITION.search(part):
                state.actor=name;state.pronoun=None;state.depth=0;state.cognitive=bool(COGNITION.search(part))
            elif state.actor!=name:
                state.clear_focus()
            # Names in object positions are not positive presence, but an
            # ambiguous action involving another named actor blocks attribution.
            if index.mentions(part)-{name}:
                state.clear_focus();state.blocked=True
            continue
        if not state.actor:continue
        mentions=index.mentions(part)-{state.actor}
        if mentions:
            state.clear_focus();state.blocked=True;continue
        pronouns={m[0].casefold() for m in PRON.finditer(part)}
        if len(pronouns)>1 or (pronouns and state.pronoun and state.pronoun not in pronouns):
            state.clear_focus();state.blocked=True;continue
        if pronouns:
            first=PRON.search(part)
            # Pronoun must be subject or possessor/experiencer, not arbitrary object.
            prefix=part[:first.start()].strip()
            if not prefix or BODY.search(part[:first.start()]) or re.search(r'(?:[,，]\s*|bất giác\s+)$',part[:first.start()]):
                if ACTION.search(part):
                    state.pronoun=next(iter(pronouns));state.depth=0
                    state.cognitive=bool(COGNITION.search(part));continue
            state.clear_focus();state.blocked=True;continue
        if (not state.blocked and state.observed=={state.actor}
                and function=='implicit-experience'):
            state.cognitive=True;state.experience=True;state.experience_turns=0
            continue
        state.experience=False
        # Neutral scenery can preserve focus but not establish a cognitive event.
        if not re.match(r'^(?:màn|thảm|căn phòng|trong phòng|trong sương phòng|ánh sáng|xung quanh|trước mắt)\b',part,re.I):
            state.clear_focus()
    return state


@dataclass(frozen=True)
class PerspectiveSnapshot:
    row: int
    focus: str | None
    observed: tuple[str, ...]
    mentioned_only: tuple[str, ...]
    uncertain: bool
    proposal: str | None
    departed: tuple[str, ...] = ()


def enrich_scene_perspective(rows,index,cancel=None,*,observer=None,memory=None):
    state=Focus(); snapshots=[] if observer is not None else None
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind=='narration':
            state=update(state,memory.narrative(i) if memory is not None else row_narrative_evidence(row),index,frame=memory.frame(i) if memory is not None else None);continue
        if row.method.startswith(('structure-','external-')) or row.method in {'manual','conflict'}:
            state.clear_focus();state.blocked=True;continue
        body=row.text.strip().strip('“”"「」‘’—– ').strip()
        after=(memory.narrative(i+1) if memory is not None else row_narrative_evidence(rows[i+1]))[:500] if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        before=(memory.narrative(i-1) if memory is not None else row_narrative_evidence(rows[i-1]))[-500:] if i and rows[i-1].kind=='narration' else ''
        tags=memory.tags(i,bounded=True) if memory is not None else (direct_before(before,index),direct_after(after,index))
        proposal=None
        state.mentions.update(index.mentions(body))
        # Recognize possessive references even if the name is not registered.
        from .character_director import _explicit_name
        for match in re.finditer(r'\bcủa\s+('+NAME+r')',body):
            name=_explicit_name(match[1],index.names)
            if name:state.mentions.add(name)
        if row.speaker==UNKNOWN and row.method=='unknown' and row.review!='confirmed':
            owner=None; method=None
            if not state.blocked and len(state.observed)<=1 and INTERJECTION.fullmatch(body) and not SCENE.search(after) and not _BREAK.search(after):
                first=next(clauses(after),''); candidate=wake_owner(first,index)
                if candidate and not UNREAL.search(first) and not OTHER.search(first) and candidate not in state.departed and not (state.observed-{candidate}):
                    owner=candidate;method='context-perspective-wake'
            if not state.blocked and state.actor and state.observed=={state.actor} and ((state.cognitive and FIRST.match(body)) or SELF_QUESTION.fullmatch(body)) and not ADDRESS.search(body):
                # A possessive name in a thought ("phòng của Y Lam") does not
                # establish an addressee. Other named references are ambiguous.
                other=index.mentions(body)-{state.actor}
                possessive=all(re.search(r'\bcủa\s+'+re.escape(n)+r'\b',body,re.I) for n in other)
                if possessive and not re.search(r'\b(?:nói với|hỏi|đáp lại)\b',body,re.I):
                    owner=state.actor;method='context-perspective-monologue'
            if not state.blocked and state.mental and state.actor and FIRST.match(body) and not ADDRESS.search(body) and not re.search(r"\b(?:nói với|hỏi|đáp lại)\b",body,re.I):
                other=index.mentions(body)-{state.actor}
                if all(re.search(r"\bcủa\s+"+re.escape(n)+r"\b",body,re.I) for n in other):
                    owner=state.actor;method="context-perspective-mental-owner"
            if state.explicit_thought and state.actor and body and not re.search(r'\b(?:nói với|đáp lại|trả lời)\b',body,re.I):
                owner=state.actor;method='context-perspective-explicit-thought'
            if (not owner and not state.blocked and state.experience and state.actor
                    and state.observed=={state.actor} and SELF_REFLECTION.fullmatch(body)
                    and not ADDRESS.search(body) and not (index.mentions(body)-{state.actor})):
                owner=state.actor;method='context-perspective-experience'
            if owner:
                l,r=tags
                if all(x is None or x[0]==owner for x in (l,r)):
                    row.speaker,row.method,row.review=owner,method,'suggested'
                    proposal=owner
                    # Monologue may be spoken or mental; do not invent subtype.
        if snapshots is not None:
            snapshots.append(PerspectiveSnapshot(i,state.actor,tuple(sorted(state.observed)),tuple(sorted(state.mentions-state.observed-state.departed)),state.blocked or len(state.observed)!=1,proposal,tuple(sorted(state.departed))))
        # Do not learn from predictions. Only independent direct tags can
        # contradict the existing focus; unresolved non-monologue turns block.
        direct=tags[0] or tags[1]
        if direct:
            if direct[0] in state.departed:
                state.clear_focus();state.blocked=True
            else:state.observed.add(direct[0])
            if state.actor and direct[0]!=state.actor:
                state.clear_focus();state.blocked=True
        # Carry a text-anchored thought across adjacent quoted turns only.
        # No predicted speaker is used to establish or refresh the anchor.
        continuation = (state.explicit_thought and not state.blocked and state.actor
                        and state.observed == {state.actor} and state.thought_turns < 3
                        and row.speaker in (UNKNOWN, state.actor) and not ADDRESS.search(body)
                        and not re.search(r"[?？]|\b(?:nói với|đáp lại|trả lời)\b",body,re.I)
                        and not (index.mentions(body)-{state.actor})
                        and ((i+1<len(rows) and rows[i+1].kind=='dialogue')
                             or (i+2<len(rows) and rows[i+1].kind=='narration'
                                 and not rows[i+1].text.strip() and rows[i+2].kind=='dialogue')))
        if (state.experience and not state.blocked and state.actor
                and state.observed=={state.actor} and state.experience_turns<2
                and SELF_REFLECTION.fullmatch(body) and not ADDRESS.search(body)
                and not (index.mentions(body)-{state.actor}) and row.speaker==state.actor
                and ((i+1<len(rows) and rows[i+1].kind=='dialogue')
                     or (i+2<len(rows) and rows[i+1].kind=='narration'
                         and not rows[i+1].text.strip() and rows[i+2].kind=='dialogue'))):
            state.experience_turns+=1
            continue
        state.experience=False
        if continuation:
            state.thought_turns+=1
            continue
        if row.speaker==UNKNOWN or (state.actor and row.speaker!=state.actor):
            state.clear_focus();state.blocked=True
        state.cognitive=False;state.mental=False;state.explicit_thought=False
    if observer is not None:observer(tuple(snapshots))
