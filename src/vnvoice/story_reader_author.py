"""Reader/author evidence ledger. Facts are not inferred from predicted labels.
A mention, an addressee and a physical participant are distinct; absence is
not inferred from silence. Unknown remains a first-class result.
"""
from dataclasses import dataclass, asdict
import re
from .story_unified import UNKNOWN, check_cancel, direct_before, direct_after
from .story_structure import content_type, row_narrative_evidence
from .story_scene_state import narrative_updates
from .story_clause import before_roles, post_roles
from .story_scene_memory import _ACTION
from .story_memory import SCENE

# A completed action in an asserted narrative clause, not a name in a quote,
# recalled incident, wish, hypothetical or reported event.
_UNREAL = re.compile(r'\b(?:nếu|giả sử|nhớ lại|hồi tưởng|tưởng tượng|nghe nói|định|muốn|chưa|không|sẽ|kiếp trước|năm trước|ngày trước)\b', re.I)
_CLAUSE = re.compile(r'[^.!?。！？;；\n]+')

@dataclass(frozen=True)
class Fact:
    actor: str
    role: str
    start: int
    end: int
    pattern: str

@dataclass(frozen=True)
class Reading:
    row: int
    scene: int
    kind: str
    speaker_candidates: tuple[str, ...]
    addressee_candidates: tuple[str, ...]
    named_in_utterance: tuple[str, ...]
    explicit_topics: tuple[str, ...]
    action_evidence: tuple[str, ...]
    departed: tuple[str, ...]
    conflict: bool
    evidence: tuple[Fact, ...]
    explicit_presence: tuple[str, ...] = ()
    location_observations: tuple[tuple[str,str], ...] = ()

    def compact(self):
        return dict(scene=self.scene, kind=self.kind, explicit_speakers=self.speaker_candidates,
                    addressees=self.addressee_candidates, named_in_utterance=self.named_in_utterance,
                    explicit_topics=self.explicit_topics,
                    recent_action_evidence=self.action_evidence, last_departure_evidence=self.departed,
                    last_explicit_presence=self.explicit_presence, last_location_events=self.location_observations, conflict=self.conflict)


def collect(rows,index,cancel=None,*,grounded=False):
    """One forward event ledger, two-sided direct speech tags. No predictions
    create a fact. A departure is last known movement, not absolute absence;
    a new explicit speech anchor may represent remote speech.
    """
    result={}; scene=0; physical={}; departed={}; present={}; locations={}; tick=0
    # Cache masked text once. Offsets remain original, including whitespace.
    narrative={}
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind=='narration':narrative[i]=row_narrative_evidence(row)
    # Presence statements may introduce an otherwise undiscovered name. The
    # identity is recognized only for this ledger, never from an AI proposal.
    from .character_director import _explicit_name
    from .story_registry import _NON_IDENTITY
    from copy import copy
    discovered={}
    for k,(i,body) in enumerate(narrative.items()):
        check_cancel(cancel,k)
        for m in _CLAUSE.finditer(body):
            clause=m.group().strip(); words=clause.split(maxsplit=4)
            for count in range(2,min(4,len(words)-1)+1):
                candidate=' '.join(words[:count]);tail=' '.join(words[count:])
                if not all(w and w[0].isupper() for w in words[:count]):break
                if _UNREAL.search(candidate) or _NON_IDENTITY.match(candidate):break
                if _PRESENT.fullmatch(tail) or _ABSENT.fullmatch(tail):
                    name=_explicit_name(candidate,{})
                    if name and name.casefold() not in index.names:discovered[name.casefold()]=name
    if discovered:
        index=copy(index);index.names={**discovered,**index.names}
        index.pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(index.names,key=lambda n:(-len(n),n)))+r')(?!\w)',re.I)
    grounded_facts={}
    if grounded:
        from .story_discourse_grounding import evidence
        index,_,grounded_facts=evidence(rows,index,cancel,masked=narrative)
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind=='narration':
            body=narrative[i]; events=list(narrative_updates(body,index,row.start))
            from .story_world_identity import location_events
            events.extend(location_events(body,index,row.start))
            for m in _CLAUSE.finditer(body):
                raw=m.group(); p=raw.strip(); n=index.pattern.match(p) if index.pattern else None
                if n:
                    tail=p[n.end():].strip(); state=None
                    if not _UNREAL.search(p) and _ACTION.fullmatch(p[n.end():]):state='action'
                    elif _PRESENT.fullmatch(tail):state='returned'
                    elif _ABSENT.fullmatch(tail):state='departed'
                    if state:
                        from .story_scene_state import Movement
                        a=row.start+m.start()+len(raw)-len(raw.lstrip())
                        events.append(Movement(index.name(n),state,a,a+len(p)))
            for event in sorted(set(events),key=lambda e:(e.start,e.end,e.state,e.actor)):
                if event.state=='reset':scene+=1; physical.clear();departed.clear();present.clear();locations.clear()
                elif event.state.startswith('location:'):
                    locations[event.actor]=Fact(event.actor,'location-observation',event.start,event.end,event.state)
                    if event.state.startswith('location:exit:'):
                        present.pop(event.actor,None);physical.pop(event.actor,None)
                elif event.state=='departed':
                    physical.pop(event.actor,None);present.pop(event.actor,None);locations.pop(event.actor,None);departed[event.actor]=Fact(event.actor,'departed',event.start,event.end,'movement')
                elif event.state in ('returned','action'):
                    # An action is positive local evidence but not necessarily a return.
                    if event.state=='returned':
                        departed.pop(event.actor,None)
                        present[event.actor]=Fact(event.actor,'presence',event.start,event.end,'explicit-presence')
                    if event.actor not in departed:physical[event.actor]=(tick,Fact(event.actor,'action',event.start,event.end,event.state))
            continue
        kind=content_type(row)
        if kind not in ('dialogue','thought'):continue
        tick+=1
        physical={n:v for n,v in physical.items() if tick-v[0]<=8}
        facts=[]; speakers=set(); listeners=set(); topics=set()
        for anchor in grounded_facts.get(i,()):
            if anchor.rule in ('world-identity-intro','world-identity-rename'):
                facts.append(Fact(anchor.actor,'identity',anchor.start,anchor.end,'discourse:'+anchor.rule))
                continue
            speakers.add(anchor.actor)
            facts.append(Fact(anchor.actor,'speaker',anchor.start,anchor.end,'discourse:'+anchor.rule))
            for obj in anchor.objects:
                facts.append(Fact(obj,'action-object',anchor.start,anchor.end,'discourse:'+anchor.rule))
        # Use the original immediate clauses, not speaker suggestions from rows.
        for j,side in ((i-1,'before'),(i+1,'after')):
            body=narrative.get(j,'')
            if not body:continue
            if side=='before':
                clause=body.rstrip().rsplit('\n',1)[-1]; clause=re.split(r'[.!?。！？;；]',clause)[-1]
                role=before_roles(clause,index) if not SCENE.search(clause) else None
                direct=direct_before(clause,index)
                author=_actor_tag(clause,index)
                topical=_topic_tag(clause,index)
                start=rows[j].start+len(body.rstrip())-len(clause); end=rows[j].start+len(body.rstrip())
            else:
                # Only a same-line postposed tag; a following paragraph may be
                # a reaction by a different actor rather than a speech tag.
                if body.startswith(('\n','\r')):continue
                clause=re.match(r'[^.!?。！？;；\n]{1,500}[.!?。！？;；]',body)
                if not clause:continue
                clause=clause.group(); role=post_roles(clause,index);direct=direct_after(clause,index)
                start=rows[j].start;end=start+len(clause);author=None;topical=None
            if topical:
                actor,listener,topic=topical
                speakers.add(actor);topics.add(topic)
                facts.extend((Fact(actor,'speaker',start,end,side+':direct'),Fact(topic,'topic',start,end,'explicit-about')))
                if listener and kind=='dialogue':
                    listeners.add(listener);facts.append(Fact(listener,'addressee',start,end,'explicit-to'))
            if author:
                speakers.add(author);facts.append(Fact(author,'speaker',start,end,side+':direct'))
            if role:
                speakers.add(role.speaker);facts.append(Fact(role.speaker,'speaker',start,end,side+':'+role.pattern))
                if kind=='dialogue' and role.listener and role.pattern in ('direct','addressed','heard-speaker','fronted-perception'):
                    listeners.add(role.listener);facts.append(Fact(role.listener,'addressee',start,end,role.pattern))
            if direct:
                speakers.add(direct[0]);facts.append(Fact(direct[0],'speaker',start,end,side+':direct'))
        named=index.mentions(row.text)
        # A vocative is a possible addressee, never evidence of physical presence.
        if kind=='dialogue' and len(speakers)==1 and index.pattern:
            body=row.text.strip('“”「」『』«»" \t\r\n');m=index.pattern.match(body)
            if m and re.match(r'\s*[,，]',body[m.end():]) and index.name(m) not in speakers:
                listeners.add(index.name(m));facts.append(Fact(index.name(m),'vocative',row.start,row.end,'initial-name-comma'))
        conflict=len(speakers)>1 or len(listeners)>1 or bool(speakers&listeners)
        result[i]=Reading(i,scene,kind,tuple(sorted(speakers)),tuple(sorted(listeners)),tuple(sorted(named)),tuple(sorted(topics)),tuple(sorted(physical)),tuple(sorted(departed)),conflict,tuple(facts+[v[1] for v in physical.values()]+list(departed.values())+list(present.values())+list(locations.values())),tuple(sorted(present)),tuple(sorted((n,f.pattern) for n,f in locations.items())))
    return result


def rejection(reading,name):
    if reading.conflict:return 'conflicting_role_evidence'
    if reading.speaker_candidates and name not in reading.speaker_candidates:return 'different_explicit_speaker'
    if name in reading.addressee_candidates and name not in reading.speaker_candidates:return 'addressee_not_speaker'
    if name in reading.departed and name not in reading.speaker_candidates:return 'departure_without_new_speech_evidence'
    return None


def resolve(rows,index,cancel=None):
    """Only independent, non-conflicting explicit evidence fills pending rows.
    Existing labels are audited separately; no silent overwrite of old roles.
    """
    ledger=collect(rows,index,cancel);changes={}
    for i,r in ledger.items():
        row=rows[i]
        if row.speaker!=UNKNOWN or row.method!='unknown' or row.review!='pending':continue
        if len(r.speaker_candidates)!=1:continue
        name=r.speaker_candidates[0]
        if rejection(r,name) or name in r.departed:continue
        # Require a direct grammar match; post_roles alone has broader heuristics.
        if not any(f.actor==name and f.role=='speaker' and f.pattern.endswith(':direct') for f in r.evidence):continue
        row.speaker,row.method,row.review=name,'context-reader-author','suggested';changes[i]=name
    return changes


def audit(rows,index,cancel=None):
    ledger=collect(rows,index,cancel,grounded=True);out=[]
    for i,r in ledger.items():
        row=rows[i]; reason=rejection(r,row.speaker) if row.speaker!=UNKNOWN else None
        out.append(dict(**asdict(r),start=row.start,end=row.end,text=row.text,proposed_speaker=row.speaker,
                        review=row.review,method=row.method,warning=reason,
                        verification='confirmed_by_user' if row.review=='confirmed' else 'unresolved' if row.speaker==UNKNOWN else 'review_required'))
    return out

# Author grammar: a discourse transition is not a subject; a completed
# finite speech predicate is distinguished from a merely planned utterance.
_DISCOURSE = re.compile(r'^(?:(?:chợt|bỗng|lúc này|sau đó|nghe vậy|thấy vậy|ngược lại|bấy giờ|đột nhiên|lập tức)\s*[,，]\s*){0,2}',re.I)
_SPEAK = re.compile(r'(?:(?:khẽ|lại|liền|vội vàng|lạnh lùng|tức giận|nhẹ giọng|trầm giọng|áy náy|phẫn nộ|lớn tiếng|khinh thường|cười lạnh|cười làm lành|cười khổ|cười nhạt|nhe răng|cười)\s+){0,5}(?:nói|hỏi|đáp|quát|hét|hô|lẩm bẩm|nhắc nhở|thầm nghĩ(?: trong lòng)?|thầm trả lời|tự nhủ|thầm hỏi|cười một tiếng|cười lớn|cười nói)(?:\s+một tiếng)?',re.I)
_ACTION_CHAIN = re.compile(r'(?:(?:nhanh chóng|lập tức|khẽ|chậm rãi|vội vàng|lại|liền)\s+){0,3}(?:nhíu mày|lắc đầu|gật đầu|thở dài|quay người|xoay người|cúi đầu|ngẩng đầu|cười cười|mỉm cười|nhe răng|cởi (?:quần áo|áo khoác|áo ngoài)(?: của mình)? ra|nuốt một ngụm nước bọt|nuốt nước miếng|chắp tay|xua tay|phất tay)',re.I)
# Exact completed/ongoing scene assertions; no extrapolation from mention.
_PRESENT=re.compile(r'(?:đang ở đây|đang có mặt ở đây|có mặt trong phòng|đang ở trong phòng|đã trở lại|đã quay lại|bước vào phòng)',re.I)
_ABSENT=re.compile(r'(?:không có mặt ở đây|không có mặt trong phòng|đã rời khỏi đây|đã rời đi|đã đi khỏi phòng|đã đi rồi)',re.I)

def _topic_tag(clause,index):
    """A nói [với B] về C: semantic roles, not physical presence."""
    clause=_DISCOURSE.sub('',clause.strip())
    if not clause.endswith((':','：')) or _UNREAL.search(clause) or not index.pattern:return None
    m=index.pattern.match(clause)
    if not m:return None
    actor=index.name(m);tail=clause[m.end():-1].strip()
    match=re.fullmatch(r'(?:nói|kể chuyện)(?:\s+với\s+(.+?))?\s+về\s+(.+)',tail,re.I)
    if not match:return None
    topic=index.pattern.fullmatch(match[2].strip());listener=index.pattern.fullmatch(match[1].strip()) if match[1] else None
    if not topic or (match[1] and not listener):return None
    return actor,index.name(listener) if listener else None,index.name(topic)


def _actor_tag(clause,index):
    clause=_DISCOURSE.sub('',clause.strip())
    if not clause.endswith((':','：')) or _UNREAL.search(clause):return None
    m=index.pattern.match(clause) if index.pattern else None
    if not m:return None
    tail=clause[m.end():-1].strip();parts=re.split(r'\s*[,，]\s*',tail)
    if 1<=len(parts)<=5 and _SPEAK.fullmatch(parts[-1]) and all(_ACTION_CHAIN.fullmatch(p) for p in parts[:-1]):return index.name(m)
    return None


def require_confirmed(source, rows):
    """Fail closed for final audiobook: no guessed/omitted dialogue or broken spans.
    Manual confirmation is a workflow gate, not proof of literary correctness.
    """
    cursor=0; unresolved=unreviewed=0
    for r in rows:
        if r.start!=cursor or r.end!=r.start+len(r.text) or source[r.start:r.end]!=r.text:
            raise ValueError('Phân đoạn không khớp nguyên văn; cần phân tích lại trước khi xuất.')
        cursor=r.end
        if r.kind=='dialogue' and content_type(r) in ('dialogue','thought') and r.text.strip():
            if not r.speaker.strip() or r.speaker==UNKNOWN:unresolved+=1
            elif r.review!='confirmed':unreviewed+=1
    if cursor!=len(source):raise ValueError('Phân đoạn chưa bao phủ toàn bộ nguyên văn.')
    if unresolved or unreviewed:raise ValueError(f'Còn {unresolved} câu chưa rõ vai và {unreviewed} câu chưa xác nhận. Hãy duyệt toàn bộ lời thoại/suy nghĩ trước khi xuất chính thức.')
