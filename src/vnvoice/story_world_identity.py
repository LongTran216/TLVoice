"""Scoped identity links for direct descriptor speech, with source offsets.

Only explicit naming assertions create a link. No global title aliases, no
identity inferred from dialogue text or earlier predicted speakers. A finite
speech frame with a descriptor is parsed using the existing grammatical frame
parser; replacing the head is internal only, source offsets remain unchanged.
"""
from bisect import bisect_left
from dataclasses import dataclass
import re
from .story_unified import check_cancel
from .story_structure import content_type
from .story_memory import SCENE
from .story_scene_memory import _BREAK
from .story_scene_state import movement_events
from .story_semantic_frames import parse_frame

_DESC=r'(?:cô gái(?: áo trắng| áo đen| yếm trắng)?|thiếu niên(?: tuấn lãng)?|người phụ nữ|thiếu nữ|ông lão|lão giả|nam tử|nữ tử|nha hoàn|lão quản gia|quản sự(?: chuồng ngựa)?)'
_HEAD=re.compile(r'^('+_DESC+r')(?:\s+(?:này|kia))?(?=\s|$)',re.I)
_INTRO=re.compile(r'^('+_DESC+r')(?:\s+(?:này|kia))?\s+(?:tên là|có tên là)\s+',re.I)
_NEW=re.compile(r'\b(?:một|hai|ba|vài|những|các|một nhóm)\s+('+_DESC+r')\b',re.I)
# A completed foreground event or perception may precede a new, explicit
# grammatical subject. The fronted event itself is not an identity assertion.
_FRONT=re.compile(r'^(?:(?:nói xong|nghe vậy|thấy vậy|nghe xong|nghe thế|sau đó|chợt|đột nhiên|bỗng nhiên|lúc này|ngược lại)|(?:nhìn|nhìn thấy|nghe thấy)\s+[^,，:：\ufffc]{1,100})\s*[,，]\s*',re.I)
_UNREAL=re.compile(r'\b(?:nếu|giả sử|giả vờ|như thể|tưởng tượng|nhớ lại|định|muốn|chưa|sẽ|nghe nói)\b',re.I)
_CHUNK=re.compile(r'[^.!?。！？;；\r\n]+')
@dataclass(frozen=True)
class Link:
    actor:str
    descriptor:str
    start:int
    end:int
    intro_start:int
    intro_end:int
    rule:str='world-scoped-identity'
    objects:tuple=()
    alias_edges:tuple=()


def collect(rows,index,masked,cancel=None):
    if not index.pattern:return {}
    from .story_identity_graph import IdentityGraph
    graph=IdentityGraph(rows,index,cancel,masked,retrieval=False)
    movement={}
    for i,body in masked.items():
        check_cancel(cancel,i); base=rows[i].start
        for e in movement_events(body,index,base):
            if e.state=='departed':movement.setdefault(e.actor,[]).append(e.start)
    for values in movement.values():values.sort()
    def crosses(values,lo,hi):
        k=bisect_left(values,lo);return k<len(values) and values[k]<=hi
    out={}
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(r) not in ('dialogue','thought'):continue
        for j,side in ((i-1,'before'),(i+1,'after')):
            body=masked.get(j,'');base=rows[j].start if body else 0
            if not body:continue
            if side=='before':
                chunks=list(_CHUNK.finditer(body.rstrip()))
                if not chunks:continue
                m=chunks[-1];p=m[0].strip(); offset=base+m.start()+len(m[0])-len(m[0].lstrip())
                if not p.endswith((':','：')):continue
                p=p[:-1].rstrip()
            else:
                if re.match(r'^[ \t]*[\r\n]',body):continue
                m=re.match(r'[ \t,，—–-]*([^.!?。！？;；\r\n:：]{1,420})[.!?。！？]',body)
                if not m:continue
                p=m[1].strip();offset=base+m.start(1)+len(m[1])-len(m[1].lstrip())
            if side=='before' and (front:=_FRONT.match(p)) and not _UNREAL.search(front[0]):
                main=p[front.end():]
                if f:=parse_frame(main,index):
                    # The explicit finite main clause is evidence. The prefix
                    # is context only, not proof of presence or ownership.
                    out.setdefault(i,[]).append(Link(f[0],'',offset+front.end(),offset+len(p),-1,-1,'world-event-main-clause',f[1]))
            h=_HEAD.match(p)
            if not h:continue
            desc=h[1].casefold()
            # One source of identity truth, including direct naming. The old
            # parallel intro lookup did not enforce family-level barriers.
            all_candidates=[]
            for name,chain in graph.paths(desc,offset):
                lo=min([offset]+[e.start for e in chain]);hi=max([offset]+[e.end for e in chain])
                if crosses(movement.get(name,()),lo,hi):continue
                intro=chain[-1]
                all_candidates.append((intro.start,intro.end,name,tuple(e for e in chain if e.kind=='rename')))
            if len({c[2] for c in all_candidates})!=1:continue
            a,b,name,alias_edges=min(all_candidates,key=lambda c:(len(c[3]),abs(c[0]-offset)))
            f=parse_frame(name+p[h.end():],index)
            if f and f[0]==name:out.setdefault(i,[]).append(Link(name,desc,offset,offset+len(p),a,b,'world-scoped-'+side,f[1],alias_edges))
    return out

# Location observation is not a claim about the current scene's participants.
# Keep a small closed place vocabulary, and only an asserted named subject
# with an actual motion predicate; do not promote mentions to presence.
_PLACE=r'(?:phòng|căn phòng|trong phòng|đại sảnh|sân nhỏ|diễn võ trường|nhà kho|chuồng ngựa|khu vực săn bắn|lôi đài|đấu thú trường|ghế lô)'
_MOTION=re.compile(r'^\s+(?:(?:đã|lập tức|nhanh chóng|chậm rãi|liền)\s+){0,3}(?P<verb>đi vào|bước vào|rời khỏi|đi ra khỏi|bước ra khỏi)\s+(?P<place>'+_PLACE+r')\s*(?=[,，]|$)',re.I)

def location_events(body,index,offset=0):
    from .story_scene_state import Movement
    if not index.pattern:return ()
    out=[]
    for m in _CHUNK.finditer(body):
        p=m[0].lstrip();n=index.pattern.match(p)
        if not n:continue
        hit=_MOTION.match(p[n.end():])
        if not hit:continue
        start=offset+m.start()+len(m[0])-len(p)
        direction='arrival' if hit['verb'].casefold() in ('đi vào','bước vào') else 'exit'
        out.append(Movement(index.name(n),'location:'+direction+':'+hit['place'].casefold(),start,start+n.end()+hit.end()))
    return tuple(out)
