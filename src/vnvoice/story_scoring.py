"""Unified evidence ranking. Scores are heuristic, not probabilities.
Independent textual facts only; mention/recency cannot nominate a speaker.
"""
from dataclasses import dataclass
from .story_unified import UNKNOWN, check_cancel
from .story_structure import content_type

@dataclass(frozen=True)
class Evidence:
    actor: str
    family: str
    weight: int
    reason: str

@dataclass(frozen=True)
class Decision:
    row: int
    scores: tuple[tuple[str,int], ...]
    evidence: tuple[Evidence,...]
    proposal: str | None
    reason: str


def rank(row, evidence, *, blocked=(), conflict=False, mentioned=(), active=()):
    # One contribution per actor/evidence family, independent of the number
    # of modules that happened to detect the same underlying fact.
    unique={}
    for e in evidence:
        if not e.actor or e.actor==UNKNOWN:continue
        key=(e.actor,e.family)
        if key not in unique or e.weight>unique[key].weight:unique[key]=e
    facts=tuple(sorted(unique.values(),key=lambda e:(e.actor,e.family)))
    totals={}
    for e in facts:
        totals[e.actor]=totals.get(e.actor,0)+e.weight
    # Context cannot create candidates. A mention-only label is not a veto
    # against direct speech (people sometimes refer to themselves by name).
    for name in totals:
        if name in active: totals[name]+=5
        if name in mentioned and not any(e.actor==name and e.family=='direct' for e in facts):totals[name]-=15
    scores=tuple(sorted(totals.items(),key=lambda p:(-p[1],p[0])))
    direct={e.actor for e in facts if e.family=='direct'}
    reason='insufficient'; proposal=None
    if conflict or len(direct)>1 or direct.intersection(blocked):reason='conflict'
    elif scores:
        eligible=[p for p in scores if p[0] not in blocked]
        if eligible:
            actor,score=eligible[0]; runner=eligible[1][1] if len(eligible)>1 else 0
            # Competing evidence must not be masked by additive bonuses.
            if direct and actor not in direct:reason='conflict'
            elif score>=85 and score-runner>=30:
                proposal=actor;reason='qualified'
    return Decision(row,scores,facts,proposal,reason)


def collect_scoring(rows,index,cancel=None,*,turns=None,snapshots=None,coreference=None):
    from .story_scene_memory import scene_snapshots
    from .story_context_coreference import collect
    from .story_sequence_reasoning import collect_sequence
    from .story_interaction import graph
    if turns is None: turns=graph(rows,index,cancel)
    if snapshots is None: snapshots=scene_snapshots(rows,index,cancel,turns=turns)
    buckets={}
    def add(i,e):buckets.setdefault(i,[]).append(e)
    for s in snapshots:
        if s.speaker:add(s.row,Evidence(s.speaker,'direct',100,'scene-explicit-speaker'))
    for e in (collect(rows,index,cancel) if coreference is None else coreference):
        add(e.row,Evidence(e.actor,'coreference',55,e.basis))
    for e in collect_sequence(rows,index,cancel,turns=turns,snapshots=snapshots):
        add(e.row,Evidence(e.speaker,'sequence',65,e.reason))
    result=[]
    for s in snapshots:
        check_cancel(cancel,s.row)
        r=rows[s.row]
        if content_type(r)!='dialogue':continue
        d=rank(s.row,buckets.get(s.row,()),blocked=s.blocked,conflict=s.conflict,mentioned=s.mentioned_only,active=s.active)
        if r.review=='confirmed' or r.method=='manual' or r.method.startswith(('external-','structure-')):
            d=Decision(d.row,d.scores,d.evidence,None,'protected')
        elif r.method=='conflict' or (r.speaker!=UNKNOWN and d.proposal and r.speaker!=d.proposal):
            d=Decision(d.row,d.scores,d.evidence,None,'existing-conflict')
        result.append(d)
    return tuple(result)


def enrich_scoring(rows,index,cancel=None,*,experimental=False,turns=None,snapshots=None,coreference=None):
    decisions=collect_scoring(rows,index,cancel,turns=turns,snapshots=snapshots,coreference=coreference)
    if experimental:
        for d in decisions:
            check_cancel(cancel,d.row)
            r=rows[d.row]
            if d.proposal and r.speaker==UNKNOWN and r.method=='unknown' and r.review!='confirmed':
                r.speaker,r.method,r.review=d.proposal,'context-unified-scoring','suggested'
    return decisions
