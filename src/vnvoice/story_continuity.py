"""Conservative event-scoped speaker continuity, independent of inferred roles.
Explicit solitude and explicit thought are distinct anchors. Presence is open-world.
Unparsed narrative suspends inheritance and revokes roster closure.
"""
import re
from dataclasses import dataclass
from .story_unified import UNKNOWN, check_cancel, direct_before, direct_after
from .story_scene_perspective import (ALONE_NAME, ALONE, UNREAL, OTHER, ADDRESS,
    clauses, explicit_thought, mental_owner, narrative_function, PRON_HEAD, MENTAL_HEAD, MENTAL_SWITCH)
from .story_memory import SCENE
from .story_scene_memory import _BREAK
from .story_scene_state import movement_events
from .story_structure import row_narrative_evidence

@dataclass
class SpeakerMemory:
    owner: str | None = None
    alone: bool = False
    thought: bool = False
    anchor: int = -1
    pronoun: str | None = None
    suspended: bool = False
    # A closed roster is established only by explicit solitude, never by
    # counting observed names. None means the scene remains open-world.
    roster: frozenset[str] | None = None

# Limited safe narrative predicates; no arbitrary missing subject inference.
NEUTRAL = re.compile(r'^(?:(?:hắn|nàng|anh ta|cô ta|anh ấy|cô ấy)\s+)?(?:khẽ\s+|chậm rãi\s+|lại\s+)?(?:thở dài|nhíu mày|lắc đầu|gật đầu|xoa trán|nhìn quanh|im lặng|trầm ngâm|đưa tay xoa trán)$',re.I)
TURN = re.compile(r'\b(?:đáp lại|trả lời|nói với|hỏi lại|ngươi|các ngươi|các vị)\b',re.I)

def enrich_continuity(rows,index,cancel=None,*,memory=None):
    state=SpeakerMemory()
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind=='narration':
            body=memory.narrative(i) if memory is not None else row_narrative_evidence(row)
            if not body.strip():continue
            frame=memory.frame(i) if memory is not None else None
            if (frame.boundary if frame is not None else SCENE.search(body) or _BREAK.search(body)):state=SpeakerMemory();continue
            for part in (frame.parts if frame is not None else clauses(body)):
                if UNREAL.search(part):state=SpeakerMemory();continue
                alone=ALONE_NAME.match(part)
                if alone and ALONE.fullmatch(part[alone.end():]):
                    from .character_director import _explicit_name
                    name=_explicit_name(alone[1],index.names)
                    state=SpeakerMemory(name, bool(name),False,i, roster=frozenset({name}) if name else None);continue
                movements=movement_events(part,index)
                if movements:
                    if state.roster is None:
                        state=SpeakerMemory();continue
                    roster=set(state.roster)
                    valid=True
                    for event in movements:
                        if event.state=='departed':
                            if event.actor not in roster:valid=False;break
                            roster.remove(event.actor)
                        else:
                            roster.add(event.actor)
                    if not valid or not roster:
                        state=SpeakerMemory();continue
                    owner=next(iter(roster)) if len(roster)==1 else None
                    state=SpeakerMemory(owner,owner is not None,False,i,roster=frozenset(roster))
                    continue
                thought=explicit_thought(part,index)
                if thought:
                    state=SpeakerMemory(thought,state.alone and state.owner==thought,True,i, roster=state.roster if state.roster is not None and thought in state.roster else None);continue
                if not state.owner:
                    # In a multi-actor closed scene, unparsed narration can
                    # introduce an unseen participant; invalidate closure.
                    if state.roster is not None:
                        tag=direct_before(part,index)
                        mental=mental_owner(part,index)
                        head=index.head(part)
                        match=index.pattern.match(part) if index.pattern else None
                        neutral=bool(match and head in state.roster and NEUTRAL.fullmatch(part[match.end():].strip()))
                        if not ((tag and tag[0] in state.roster and not tag[1]) or mental in state.roster or neutral):
                            state=SpeakerMemory()
                    continue
                # Named mental objects do not create presence or switch owner.
                mental=mental_owner(part,index)
                pron=PRON_HEAD.match(part)
                if pron and state.pronoun and pron[1].casefold()!=state.pronoun:
                    state=SpeakerMemory();continue
                pred=MENTAL_HEAD.match(part[pron.end():]) if pron else None
                tail=part[pron.end()+pred.end():].strip(' :：') if pred else None
                if mental==state.owner or (state.alone and not state.suspended and pred and (not tail or (index.pattern and index.pattern.fullmatch(tail))) and not MENTAL_SWITCH.search(tail)):
                    if pron:state.pronoun=pron[1].casefold()
                    continue
                if OTHER.search(part):state=SpeakerMemory();continue
                head=index.head(part)
                rest=part
                if head==state.owner and index.pattern:
                    m=index.pattern.match(part)
                    if m:rest=part[m.end():].strip()
                if (not (index.mentions(part)-{state.owner}) and (NEUTRAL.fullmatch(rest) or narrative_function(part,index)=='implicit-experience')):
                    if pron:state.pronoun=pron[1].casefold()
                    continue
                tag=direct_before(part,index)
                if tag and tag[0]==state.owner:
                    state.suspended=False;continue
                # An opaque clause is not proof of a new actor. Preserve only
                # the hypothesis, revoke roster closure and prohibit inheritance
                # until a fresh explicit same-owner anchor is observed.
                if not index.mentions(part) and not pron:
                    state.suspended=True;state.alone=False;state.roster=None
                else:state=SpeakerMemory()
            continue
        if row.method.startswith(('structure-','external-')) or row.method in ('conflict','manual'):
            state=SpeakerMemory();continue
        if not state.owner:
            if state.roster is not None:
                # An unattributed turn is not evidence of membership.
                # Keep closure only for independently anchored known speakers.
                tags=memory.tags(i) if memory is not None else (
                    direct_before(row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else '',index),
                    direct_after(row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else '',index))
                owners={t[0] for t in tags if t}
                if len(owners)!=1 or not owners <= state.roster or row.speaker not in owners:
                    state=SpeakerMemory()
            continue
        before=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        body=row.text.strip(' \n\r\t“”"「」『』«»—–')
        tags=memory.tags(i) if memory is not None else (direct_before(before,index),direct_after(after,index))
        # A named vocative contradicts solitude even when the name is
        # not a pronoun in ADDRESS. Ordinary third-person mentions remain safe.
        vocative = index.pattern.match(body) if index.pattern else None
        addressed = bool(vocative and re.match(r'\s*[,，!！]', body[vocative.end():]))
        if (not body or addressed or (row.review=='confirmed' and row.speaker==UNKNOWN) or TURN.search(body) or ADDRESS.search(body) or any(t and t[0]!=state.owner for t in tags)
                or row.speaker not in (UNKNOWN,state.owner)):
            state=SpeakerMemory();continue
        # A thought introduction alone does not prove solitude. In an open
        # scene retain only explicitly self-oriented turns, not arbitrary dialogue.
        if state.suspended:continue
        if not state.alone and (not state.thought or not re.search(r'\b(?:mình|bản thân|tự mình)\b',body,re.I)):
            state=SpeakerMemory();continue
        if row.speaker==UNKNOWN and row.method=='unknown' and row.review!='confirmed':
            row.speaker=state.owner;row.method='context-continuous-speaker';row.review='suggested'
    enrich_owned_episodes(rows,index,cancel,memory=memory)

# A speech episode bounded by two independently stated, agreeing owners.
# Whitespace alone is never evidence of ownership in an open-world scene.
_REPLY = re.compile(r'^(?:vâng|ừ|ờ|dạ|đúng vậy|không sai|tuân lệnh|ta đồng ý|tôi đồng ý|xin lỗi|cảm ơn|được rồi|thật sao|thật vậy|tại sao|vì sao|ai đó|ai vậy|ha ha|hừ)\b', re.I)
_RETRO_BOUND = re.compile(r'^\s*nói (?:đến đây|tới đây|xong)\s*[,，]', re.I)


_ELABORATE = re.compile(r'^(?:ngoài ra|hơn nữa|do đó|cho nên|vì vậy|nói cách khác|không chỉ|thứ nhất|thứ hai|tiếp theo|đặc biệt|tức là|mặt khác)\b',re.I)
_STOP = frozenset('là và của có một những các này đó đã sẽ đang cũng thì mà ta tôi mình hắn nàng được không rất với cho trong'.split())


def _topic_pairs(text):
    words=re.findall(r'[^\W\d_]+',text.casefold())
    return {(a,b) for a,b in zip(words,words[1:]) if a not in _STOP and b not in _STOP}


def enrich_owned_episodes(rows,index,cancel=None,*,memory=None):
    """Recover an uninterrupted statement block with independent opening evidence.

    A missing closing anchor requires stronger discourse evidence.
    Do not infer speaker from a previously inferred speaker. A question, reply,
    special content, contradictory assignment or excessive run vetoes the block.
    Run length is a work budget, not an assumed change of speaker.
    """
    from .story_structure import content_type
    from .story_retrospective import action_intro, completion_owner, retrospective
    def eligible(row):
        return (content_type(row) == 'dialogue' and row.method not in ('conflict','manual')
                and not row.method.startswith(('structure-','external-')))
    def gap(row):
        return row.kind=='narration' and not row.text.strip()
    i=0
    while i<len(rows):
        check_cancel(cancel,i)
        if not eligible(rows[i]):i+=1;continue
        start=i; block=[i]; total=len(rows[i].text); count=1; i+=1
        while i<len(rows):
            check_cancel(cancel,count)
            k=i+1 if gap(rows[i]) else i
            if k>=len(rows) or not eligible(rows[k]):break
            count+=1
            total+=len(rows[k].text)
            if len(block)<33:block.append(k)
            i=k+1
        if len(block)<2 or len(block)>32 or total>6000:continue
        if not any(rows[k].speaker==UNKNOWN and rows[k].method=='unknown' for k in block):continue
        before=rows[start-1].text if start and rows[start-1].kind=='narration' else ''
        end=block[-1]
        after=rows[end+1].text if end+1<len(rows) and rows[end+1].kind=='narration' else ''
        if SCENE.search(before) or _BREAK.search(before) or SCENE.search(after) or _BREAK.search(after):continue
        left=direct_before(before,index)
        owner=left[0] if left and not left[1] else None
        if not left:owner=action_intro(before,index,index.names)
        if not owner:continue
        right=completion_owner(after,index,index.names)
        if not right and _RETRO_BOUND.match(after):right=retrospective(after,index,index.names)
        if right and right!=owner:continue
        # A single explicit opening can license an elaboration, but only with
        # positive local discourse evidence for EVERY transition. An absent
        # closing tag is not a conflicting tag. Never use inferred labels as anchors.
        one_sided=right is None
        valid=True
        bodies=[]
        for k in block:
            row=rows[k]; body=row.text.strip(' \n\r\t“”"「」『』«»—–')
            if (row.speaker not in (UNKNOWN,owner) or row.review=='confirmed' and row.speaker!=owner
                    or not body or re.search(r'[?？]',body) or _REPLY.match(body)
                    or re.search(r'^(?:'+re.escape(owner)+r')\s*[,，!！]',body,re.I)):
                valid=False;break
            bodies.append(body)
        if not valid:continue
        # Agreement at the boundaries alone is insufficient: a second speaker
        # can intervene with a statement. Require topic continuity or an
        # explicit elaboration cue for each interior quote.
        topics=[_topic_pairs(body) for body in bodies]
        if any(not (_ELABORATE.match(bodies[j]) or topics[j] & (topics[j-1] | topics[j+1]))
               for j in range(1,len(block)-1)):continue
        if one_sided:
            if any(not (_ELABORATE.match(bodies[j]) and topics[j] & topics[j-1])
                   for j in range(1,len(block))):continue
            # Direct naming of the owner as addressee rules out continuation.
            if any(owner in index.mentions(b) for b in bodies[1:]):continue
        # Two adjacent quotes require a positive continuity cue too.
        if len(block)==2 and not (_ELABORATE.match(bodies[1]) or topics[0] & topics[1]):continue
        for k in block:
            row=rows[k]
            if row.speaker==UNKNOWN and row.method=='unknown' and row.review!='confirmed':
                row.speaker,row.method,row.review=owner,('context-discourse-continuation' if one_sided else 'context-owned-episode'),'suggested'
