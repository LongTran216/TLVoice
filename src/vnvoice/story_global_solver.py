"""RC415 experimental bounded sequence solver. Unknown is a real state.
Only independent textual anchors supply candidate identities. Scores are not probabilities.
"""
from dataclasses import dataclass
import re
from .story_unified import UNKNOWN, check_cancel
from .story_interaction import graph
from .story_dynamic_relationship import relationship_snapshots
from .story_scene_memory import scene_snapshots
from .story_sequence_reasoning import collect_sequence

_REPLY=re.compile(r'^(?:vâng|dạ|ừm|ừ|đúng vậy|chưa|rồi|không biết|không phải|được)(?=\W|$)',re.I)
@dataclass(frozen=True)
class GlobalDecision:
    row:int
    proposal:str|None
    margin:int
    reason:str


def solve_paths(options, links, cancel=None):
    """Exact max-marginals for a bounded-state chain, O(T K²) time, O(T K) space.
    links[j] contains explicit (previous, current) transition bonuses only.
    """
    if not options:return []
    f=[dict(options[0])]
    for j in range(1,len(options)):
        check_cancel(cancel,j)
        f.append({b:w+max(v+links[j].get((a,b),0) for a,v in f[-1].items()) for b,w in options[j].items()})
    back={a:0 for a in options[-1]}; result=[]
    for j in range(len(options)-1,-1,-1):
        check_cancel(cancel,j)
        result.append(sorted(((a,v+back[a]) for a,v in f[j].items()),key=lambda p:-p[1]))
        if j:back={a:max(w+back[b]+links[j].get((a,b),0) for b,w in options[j].items()) for a in options[j-1]}
    return result[::-1]


def collect_global(rows,index,cancel=None,*,turns=None,scenes=None):
    if turns is None: turns=graph(rows,index,cancel)
    if scenes is None: scenes=scene_snapshots(rows,index,cancel,turns=turns)
    relations=relationship_snapshots(rows,index,cancel,turns=turns)
    seq={e.row:e for e in collect_sequence(rows,index,cancel,turns=turns,snapshots=scenes)}
    out=[]; opts=[]; links=[]; meta=[]
    def flush():
        for (i,protected),ranking in zip(meta,solve_paths(opts,links,cancel)):
            actor,score=ranking[0]; margin=score-ranking[1][1] if len(ranking)>1 else 0
            proposal=actor if not protected and actor is not None and margin>=30 else None
            out.append(GlobalDecision(i,proposal,margin,'protected' if protected else 'qualified' if proposal else 'insufficient'))
        opts.clear();links.clear();meta.clear()
    prev=None
    for s,r in zip(scenes,relations):
        check_cancel(cancel,s.row)
        i=s.row; row=rows[i]; t=turns[i]
        protected=row.speaker!=UNKNOWN or row.method!='unknown' or row.review=='confirmed' or s.conflict or t.conflict
        contiguous=prev is not None and prev.scene==s.scene and all(x.kind=='narration' and not x.text.strip() for x in rows[prev.row+1:i])
        if not contiguous:flush()
        weights={None:0}; link={}
        blocked=set(s.blocked)|set(r.departed)
        if not s.conflict and not t.conflict and s.speaker and s.speaker not in blocked:
            if not protected or row.speaker==s.speaker:weights={s.speaker:100} if protected else {None:0,s.speaker:100}
        elif not protected:
            e=seq.get(i)
            if e and e.speaker not in blocked:weights[e.speaker]=45
            if contiguous:
                p=turns[prev.row]; body=row.text.strip('“”「」『』«»" \t\r\n')
                # A question alone is deliberately below the acceptance margin.
                if p.speaker and p.recipient and p.question and not p.conflict and p.recipient not in blocked and _REPLY.match(body) and not body.endswith(('?','？')) and not s.speaker and p.speaker in opts[-1]:
                    weights.setdefault(p.recipient,-25);link[p.speaker,p.recipient]=35
        opts.append(weights);links.append(link);meta.append((i,protected));prev=s
    flush();return tuple(out)


def enrich_global_solver(rows,index,cancel=None,*,experimental=False,turns=None,scenes=None):
    decisions=collect_global(rows,index,cancel,turns=turns,scenes=scenes)
    if experimental:
        for d in decisions:
            check_cancel(cancel,d.row)
            r=rows[d.row]
            if d.proposal and r.speaker==UNKNOWN and r.method=='unknown' and r.review!='confirmed':
                r.speaker,r.method,r.review=d.proposal,'context-global-solver','suggested'
    return decisions
