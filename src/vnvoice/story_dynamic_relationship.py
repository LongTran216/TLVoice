"""RC412: scoped directed relationship evidence. No inferred speaker is an anchor.
Edges retain source spans; scene resets and bounded turn lifetime prevent global aliases.
A vocative is a recipient hint, not proof of presence or next speaker.
"""
from dataclasses import dataclass
import re
from .story_interaction import graph
from .story_events import analyze_events
from .story_structure import row_narrative_evidence
from .story_scene_state import narrative_updates
from .story_unified import check_cancel, UNKNOWN

@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    relation: str
    start: int
    end: int
    scene: int
    turn: int

@dataclass(frozen=True)
class RelationshipSnapshot:
    row: int
    scene: int
    edges: tuple[Edge,...]
    departed: tuple[str,...]
    candidate: str | None
    reason: str

# Only standalone completed movement, never intentions, reported or negated acts.
_DEPART=re.compile(r'\s+(?:đã\s+)?(?:rời đi|rời khỏi phòng|bước ra khỏi phòng|biến mất khỏi tầm mắt)(?:\s+rồi)?$',re.I)
_ENTER=re.compile(r'\s+(?:đã\s+)?(?:bước vào phòng|quay trở lại|trở về phòng|xuất hiện trở lại)$',re.I)
_REPLY=re.compile(r'^(?:vâng|dạ|ừm|ừ|đúng vậy|chưa|rồi|không biết)(?:[\s,.!?…:;]|$)',re.I)
_REL=re.compile(r'\s+là\s+(?P<relation>cha|mẹ|anh trai|chị gái|em trai|em gái|huynh trưởng|đại tỷ|tỷ tỷ(?: cùng cha khác mẹ)?|đệ đệ|nha hoàn|sư phụ|đệ tử)\s+của\s+',re.I)

def relationship_snapshots(rows,index,cancel=None,*,ttl=8,turns=None):
    if ttl<1:raise ValueError('ttl must be positive')
    if turns is None:turns=graph(rows,index,cancel)
    edges={}; departed=set(); scene=0; tick=0; prev=None; out=[]
    def add(a,b,rel,row):
        if a and b and a!=b:
            edges[a,b,rel]=Edge(a,b,rel,row.start,row.end,scene,tick)
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind=='narration':
            narrative=row_narrative_evidence(row)
            last_reset=0
            for event in narrative_updates(narrative,index,row.start):
                if event.state=="reset":
                    scene+=1; edges.clear();departed.clear();prev=None
                    last_reset=event.end-row.start
                elif event.state=="departed":departed.add(event.actor)
                else:departed.discard(event.actor)
            # bounded tail, complete standalone statements only; no quote body.
            relation_body=narrative[last_reset:]
            for clause in re.split(r'[.!?。！？;；\n]',relation_body if len(relation_body)<=1500 else relation_body[-1500:].partition("\n")[2]):
                p=clause.strip();m=index.pattern.match(p) if index.pattern else None
                if not m:continue
                a=index.name(m); tail=p[m.end():]
                rel=_REL.match(tail)
                if rel:
                    b=index.pattern.fullmatch(tail[rel.end():].strip())
                    if b:add(a,index.name(b),rel['relation'],row)
            continue
        if i not in turns:continue
        tick+=1;t=turns[i]
        edges={k:e for k,e in edges.items() if tick-e.turn<ttl}
        candidate=None;reason='insufficient'
        if t.conflict:reason='conflict'
        elif t.speaker:
            if i and rows[i-1].kind=='narration':
                lead=rows[i-1]
                clause=re.split(r'[.!?。！？;；\n]',row_narrative_evidence(lead).rstrip())[-1]
                events,role=analyze_events(clause,index)
                if role and role.speaker==t.speaker:
                    for event in events:
                        if event.actor and event.target:
                            add(event.actor,event.target,'recalls' if event.modality=='recalled' else 'observes',lead)
            departed.discard(t.speaker) # new direct textual speech supersedes local departure hint
            add(t.speaker,t.recipient,'addresses',row)
            for n in t.mentioned:add(t.speaker,n,'mentions',row)
            reason='anchored'
        elif prev is not None and prev.question and prev.speaker and prev.recipient and not prev.conflict:
            # Only a direct unanswered question followed by an adjacent reply.
            # No reuse of previous predictions, no narrative between turns.
            gap=rows[prev.row+1:i]
            body=row.text.strip('“”「」『』«»" \t\r\n')
            post=rows[i+1] if i+1<len(rows) else None
            if (all(x.kind=='narration' and not x.text.strip() for x in gap)
                and rows[prev.row].method!='conflict'
                and rows[prev.row].speaker in (UNKNOWN,prev.speaker)
                and prev.recipient not in departed and prev.recipient not in t.blocked
                and not t.mentioned and _REPLY.match(body)
                and not (post and post.kind=='narration' and post.text.strip())):
                candidate=prev.recipient;reason='direct-question-reply'
        out.append(RelationshipSnapshot(i,scene,tuple(edges.values()),tuple(sorted(departed)),candidate,reason))
        prev=t
    return tuple(out)

def enrich_dynamic_relationships(rows,index,cancel=None,*,experimental=False,turns=None):
    snapshots=relationship_snapshots(rows,index,cancel,turns=turns)
    if experimental:
        for s in snapshots:
            r=rows[s.row]
            if s.candidate and r.speaker==UNKNOWN and r.method=='unknown' and r.review!='confirmed':
                r.speaker,r.method,r.review=s.candidate,'context-dynamic-relationship','suggested'
    return snapshots
