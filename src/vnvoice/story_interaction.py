"""RC403: turn-local interaction graph; only independent text anchors.
Quoted mentions never establish presence or speech. No recursive inference.
"""
from dataclasses import dataclass
import re
from .story_clause import before_roles, post_roles, continuation_roles
from .story_structure import content_type, row_narrative_evidence
from .story_unified import UNKNOWN, check_cancel

@dataclass(frozen=True)
class Turn:
    row: int
    speaker: str | None
    recipient: str | None
    mentioned: tuple[str, ...]
    blocked: tuple[str, ...]
    question: bool
    conflict: bool = False

_BOUNDARY = re.compile(r'[.!?。！？;；]')
_REPLY = re.compile(r'^(?:vâng|dạ|ừm|ừ|đúng vậy|không phải|không biết|chưa|rồi)(?:[\s,.!?…:;]|$)', re.I)

def _vocative(body,index,speaker):
    m=index.pattern.match(body) if speaker and index.pattern else None
    if m and re.match(r'\s*[,，]',body[m.end():]):
        name=index.name(m)
        if name!=speaker:return name
    return None

def graph(rows,index,cancel=None,*,evidence=None):
    """Immutable per-turn facts, including mention-only edges, not a presence graph."""
    from .story_address import AddressContext
    address=AddressContext(index)
    turns={}
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind=='narration':address.narration(row_narrative_evidence(row))
        if content_type(row)!='dialogue':continue
        address.advance()
        if evidence is not None:
            roles,post=evidence.pair(i)
        else:
            roles=None
            if i and rows[i-1].kind=='narration':
                roles=before_roles(row_narrative_evidence(rows[i-1]),index)
            post=post_roles(row_narrative_evidence(rows[i+1]),index) if i+1<len(rows) and rows[i+1].kind=='narration' else None
            roles=roles or continuation_roles(rows,i-1,index)
            post=post or continuation_roles(rows,i+1,index)
        conflict=bool(roles and post and roles.speaker!=post.speaker)
        if not roles:roles=post
        body=row.text.strip('“”「」『』«»" \t\r\n')
        speaker=roles.speaker if roles and not conflict else None
        # Keep all independent recipient evidence until arbitration. A third
        # hint must not resurrect a recipient after two hints disagree.
        candidates={r.listener for r in (roles,post) if speaker and r and r.speaker==speaker and r.pattern in {'addressed','direct'} and r.listener and r.listener!=speaker}
        vocative=_vocative(body,index,speaker)
        if vocative:candidates.add(vocative)
        title_recipient=address.recipient(speaker,body)
        if title_recipient and title_recipient!=speaker:candidates.add(title_recipient)
        conflict=conflict or len(candidates)>1
        recipient=next(iter(candidates)) if len(candidates)==1 and not conflict else None
        mentioned=index.mentions(body) | (set(roles.mentioned) if roles else set())
        turns[i]=Turn(i,speaker,recipient,tuple(sorted(mentioned-{speaker,recipient})),roles.blocked if roles else (),body.endswith(('?','？')),conflict)
    return turns

def enrich_interactions(rows,index,cancel=None,*,experimental=False,turns=None):
    if turns is None: turns=graph(rows,index,cancel)
    if not experimental:return turns
    for i,t in turns.items():
        check_cancel(cancel,i)
        row=rows[i]
        if row.speaker!=UNKNOWN or row.method!='unknown' or row.review=='confirmed':continue
        # Only adjacent turns separated by whitespace, no intervening action,
        # scene marker, or narrative. A direct question plus answer marker.
        p=turns.get(i-2)
        if not p or p.conflict or t.conflict or rows[i-1].kind!='narration' or rows[i-1].text.strip():continue
        if not p.speaker or not p.recipient or not p.question:continue
        prev=rows[p.row]
        if prev.speaker!=p.speaker or prev.method=='conflict':continue
        body=row.text.strip('“”「」『』«»" \t\r\n')
        if not _REPLY.match(body) or t.speaker or t.mentioned:continue
        # Any named or substantial post-narration could contradict the reply.
        if i+1<len(rows) and rows[i+1].kind=='narration' and rows[i+1].text.strip():continue
        row.speaker,row.method,row.review=p.recipient,'context-interaction-reply','suggested'
    return turns


# A named listener's immediate reaction to a directly addressed question is
# independent evidence, unlike automatic turn alternation. Keep the grammar
# bounded; arbitrary narration, third actors and hypothetical reactions abstain.
_REACTION = re.compile(r'^(?:(?:nghe vậy|nghe xong|thấy vậy)[,，]\s*)?(.+?)\s+(?:(?:khẽ|liền|chậm rãi|nhẹ nhàng|lập tức)\s+){0,2}(?:gật đầu|lắc đầu)\s*[.。]$', re.I)
_ANSWER = re.compile(r'^(?:vâng|dạ|đúng vậy|không phải|không biết|chưa|rồi|đúng|không|có)(?:[\s,.!?…:;]|$)', re.I)


def enrich_reaction_replies(rows,index,cancel=None,*,evidence=None):
    """Local two-source evidence: addressed question + named listener reaction."""
    from .story_clause import ClauseEvidence
    from .story_roles import _head
    evidence = evidence or ClauseEvidence(rows,index)
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if i<3 or content_type(row)!='dialogue' or row.speaker!=UNKNOWN or row.method!='unknown' or row.review=='confirmed':continue
        if rows[i-1].kind!='narration' or content_type(rows[i-2])!='dialogue':continue
        gap=rows[i-1].text.strip()
        if len(gap)>180:continue
        m=_REACTION.fullmatch(gap)
        if not m:continue
        actor,tail=_head(m[1],index)
        if not actor or tail:continue
        prev=rows[i-2]
        left,right=evidence.pair(i-2)
        if not left or left.pattern not in {'addressed','direct'} or left.listener!=actor or left.speaker==actor:continue
        if right and right.speaker!=left.speaker:continue
        if prev.speaker!=left.speaker or prev.method=='conflict':continue
        q=prev.text.strip('“”「」『』«»" \t\r\n')
        body=row.text.strip('“”「」『』«»" \t\r\n')
        vocative=_vocative(q,index,left.speaker)
        if vocative and vocative!=actor:continue
        if right and right.pattern in {'addressed','direct'} and right.listener not in (None,actor):continue
        if not q.endswith(('?','？')) or not _ANSWER.match(body) or index.mentions(body):continue
        before,after=evidence.pair(i)
        if any(r and r.speaker!=actor for r in (before,after)):continue
        # Unparsed following narration could introduce a contrary speaker.
        if i+1<len(rows) and rows[i+1].kind=='narration' and rows[i+1].text.strip() and not after:continue
        row.speaker,row.method,row.review=actor,'context-interaction-reaction','suggested'

# RC464: directed discourse edges, inferred from independently anchored turns.
_ACK = re.compile(r'^(?:ừm|ừ|vâng|dạ|được|đúng vậy|hiểu rồi|minh bạch|tuân lệnh|không|có)(?:[.!?…！。？\s]*)$',re.I)
_NOD = re.compile(r'^(?:(?:liền|lập tức|khẽ|chậm rãi|vội vàng)\s+){0,3}(?:gật(?: gật)? đầu|lắc(?: lắc)? đầu)\b',re.I)
_HEARD = re.compile(r'^(?:(?:liền|lập tức|khẽ|chậm rãi)\s+){0,3}(?:nghe vậy|nghe xong|nghe thế)\s*[,，]?\s*(?:(?:liền|lập tức|khẽ)\s+){0,2}(?:gật đầu|lắc đầu)\b',re.I)
_REQUEST = re.compile(r'^(?:(?:mau|hãy|xin|làm ơn)\s+)?(?:đưa|đem|trao)\s+(.{1,70}?)\s+cho\s+(?:ta|tôi|mình)\s*[.!！。]*$',re.I)
_TRANSFER = re.compile(r'^(?:(?:liền|lập tức|vội vàng|nhanh chóng)\s+){0,3}(?:đưa|đem|trao)\s+(.{1,70}?)\s+cho\s+',re.I)
_QUESTION = re.compile(r'(?:\?|？)$')
_ANSWER_IMPERATIVE = re.compile(r'^(?:đi|hãy|mau|cứ|đừng|phải|về|lấy|mang|đưa|đem|làm)\s+',re.I)


RELATIONAL_REVIEWABLE = frozenset({'context-subject-tag', 'context-scene-focus', 'context-global-run', 'context-discourse-continuation', 'context-owned-episode'})

def enrich_relational_turns(rows,index,cancel=None,*,evidence=None,revalidate=False):
    """Independent local events: addressed question/reaction and request/transfer.

    No new labels become anchors. Bare mention, gaze alone, or alternation is
    insufficient. A reaction is evidence only with a compatible speech act.
    """
    from .story_clause import ClauseEvidence
    from .story_roles import _head
    from .story_retrospective import action_intro
    from .story_unified import other_actor_tag
    from .story_memory import SCENE
    from .story_scene_memory import _BREAK
    evidence=evidence or ClauseEvidence(rows,index)
    if index is None or not index.pattern:return
    def body(r):return r.text.strip('“”「」『』«»" \t\r\n')
    def local_turn(j):
        left,right=evidence.pair(j)
        if left and right and left.speaker!=right.speaker:return None
        roles=left or right
        owner=roles.speaker if roles else None
        if not owner and j and rows[j-1].kind=='narration':
            owner=action_intro(rows[j-1].text,index,index.names)
        text=body(rows[j])
        candidates={r.listener for r in (left,right) if owner and r and r.speaker==owner and r.pattern in {'addressed','direct'} and r.listener and r.listener!=owner}
        vocative=_vocative(text,index,owner)
        if vocative:candidates.add(vocative)
        if len(candidates)>1:return None
        recipient=next(iter(candidates)) if candidates else None
        return Turn(j,owner,recipient,(),roles.blocked if roles else (),text.endswith(('?','？')))
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        eligible = (row.speaker == UNKNOWN and row.method == 'unknown') or (revalidate and row.review == 'suggested' and row.method in RELATIONAL_REVIEWABLE)
        if content_type(row)!='dialogue' or not eligible or row.review=='confirmed':continue
        before=rows[i-1].text if i and rows[i-1].kind=='narration' else ''
        after=rows[i+1].text if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        if other_actor_tag(before) or SCENE.search(after[:300]) or _BREAK.search(after[:300]):continue
        if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',after):continue
        turn=local_turn(i)
        if not turn or turn.conflict or turn.speaker:continue
        first=re.split(r'[.!?。！？;；\n]',after.lstrip(),maxsplit=1)[0]
        if ':' in first or '：' in first:continue
        actor,tail=_head(first,index)
        if not actor:continue
        quoted=body(row); candidate=None; method=None
        # Request and actual transfer of the very same object to a named recipient.
        req=_REQUEST.fullmatch(quoted); tr=_TRANSFER.match(tail)
        if req and tr and req[1].casefold()==tr[1].casefold() and not before.strip():
            dest,rest=_head(tail[tr.end():],index)
            if dest and not rest and dest!=actor and index.mentions(first)=={actor,dest}:
                candidate=dest;method='context-relational-transfer'
        # Adjacent turns: an independently anchored previous speaker, a reply
        # particle and a named compatible reaction by a different participant.
        if i>=2 and not before.strip() and content_type(rows[i-2])=='dialogue':
            prev=local_turn(i-2); owner=prev.speaker if prev else None
            if prev and owner and rows[i-2].speaker==owner and rows[i-2].method!='conflict':
                if actor!=owner and _ACK.fullmatch(quoted) and _NOD.match(tail) and index.mentions(first)=={actor} and prev.recipient in (None,actor):
                    # Require question or an explicit instruction/advice in previous turn.
                    prior=body(rows[i-2]);
                    if prev.question or re.search(r'\b(?:hãy|mau|đừng|nghỉ ngơi|nhớ|phải|cần)\b',prior,re.I):
                        candidate=actor;method='context-relational-ack'
                elif actor==owner and prev.question and _ANSWER_IMPERATIVE.match(quoted) and _HEARD.match(tail) and index.mentions(first)=={actor}:
                    recipient=prev.recipient
                    left,_=evidence.pair(i-2)
                    # Gaze alone is insufficient; here it is paired with a
                    # question, compatible answer and the questioner's reaction.
                    if not recipient and left and left.pattern=='action-chain' and left.speaker==owner:
                        recipient=left.listener
                    if recipient and recipient!=owner:
                        candidate=recipient;method='context-relational-answer'
        if candidate and candidate not in turn.blocked and not index.mentions(quoted):
            row.speaker,row.method,row.review=candidate,method,'suggested'
