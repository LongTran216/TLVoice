"""RC406: bounded, non-recursive sequence evidence, diagnostic by default.
Only independently anchored turns participate. Never alternate by parity.
"""
from dataclasses import dataclass
import re
from .story_interaction import graph
from .story_scene_memory import scene_snapshots, _BREAK
from .story_memory import SCENE
from .story_unified import UNKNOWN, check_cancel
from .story_structure import content_type

_REPLY = re.compile(r'^(?:vâng|dạ|ừm|ừ|đúng vậy|chưa|rồi|không biết|không phải)(?=\W|$)', re.I)
_CONTINUE = re.compile(r'\s+(?:nói tiếp|tiếp tục nói)\s*[:：]\s*$',re.I)

@dataclass(frozen=True)
class SequenceEvidence:
    row: int
    speaker: str
    anchors: tuple[int, ...]
    reason: str


def collect_sequence(rows,index,cancel=None,*,turns=None,snapshots=None):
    if turns is None:turns=graph(rows,index,cancel)
    if snapshots is None:snapshots=scene_snapshots(rows,index,cancel,turns=turns)
    snapshots={s.row:s for s in snapshots}
    result=[]
    def gap(a,b):
        if b-a>2:return None
        between=rows[a+1:b]
        if any(r.kind!='narration' for r in between):return None
        text=''.join(r.text for r in between)
        if SCENE.search(text) or _BREAK.search(text):return None
        return text
    ordered=list(turns)
    for j,i in enumerate(ordered):
        check_cancel(cancel,j)
        r=rows[i]; s=snapshots[i]
        if r.speaker!=UNKNOWN or r.method!='unknown' or r.review=='confirmed' or s.conflict or s.speaker:continue
        candidates=[]
        # Explicit same-speaker continuation is evidence for the previous turn.
        if j+1<len(ordered):
            k=ordered[j+1]; t=snapshots[k]; g=gap(i,k)
            if g is not None and len(g)<=240 and t.scene==s.scene and t.speaker and not t.conflict and rows[k].speaker==t.speaker:
                clause=g.strip(); m=index.pattern.match(clause) if index.pattern else None
                if m and index.name(m)==t.speaker and _CONTINUE.fullmatch(clause[m.end():]):
                    candidates.append(SequenceEvidence(i,t.speaker,(k,),'explicit-continuation'))
        # A directed question, answer marker and independent next anchor from
        # the questioner; the middle turn may mention other people.
        if 0<j<len(ordered)-1:
            a,b=ordered[j-1],ordered[j+1]; p=turns[a]; left=snapshots[a]; right=snapshots[b]; g=gap(a,i); h=gap(i,b)
            body=r.text.strip('“”「」『』«»" \t\r\n')
            if (g is not None and not g.strip() and h is not None and len(h)<=240
                and left.scene==s.scene==right.scene and not left.conflict and not right.conflict
                and p.question and p.recipient and left.speaker and right.speaker==left.speaker
                and rows[a].speaker==left.speaker and rows[b].speaker==right.speaker
                and p.recipient!=left.speaker and _REPLY.match(body) and not body.endswith(('?','？'))):
                # Require a complete explicit next-turn introduction, not a post-tag of the reply.
                from .story_roles import analyze_clause
                role=analyze_clause(h.strip(),index)
                if role and role.speaker==right.speaker and p.recipient not in s.blocked:
                    candidates.append(SequenceEvidence(i,p.recipient,(a,b),'directed-question-reply'))
        if candidates and len({c.speaker for c in candidates})==1 and candidates[0].speaker not in s.blocked:
            result.append(candidates[0])
    return tuple(result)


def enrich_sequence(rows,index,cancel=None,*,experimental=False,turns=None,snapshots=None):
    evidence=collect_sequence(rows,index,cancel,turns=turns,snapshots=snapshots)
    if experimental:
        for e in evidence:
            check_cancel(cancel,e.row)
            r=rows[e.row]
            if content_type(r)=='dialogue' and r.speaker==UNKNOWN and r.method=='unknown' and r.review!='confirmed':
                r.speaker,r.method,r.review=e.speaker,'context-sequence-reasoning','suggested'
    return evidence
