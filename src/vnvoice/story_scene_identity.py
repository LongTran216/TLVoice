"""Revision C: bounded descriptor identity evidence, no global title aliases."""
import re
from bisect import bisect_left
from .story_unified import UNKNOWN, check_cancel
from .story_structure import row_narrative_evidence
from .story_memory import SCENE
from .story_narrative_resolution import _PRE, _POST, _NEG, _MOD, _VERB
from .story_scene_state import movement_events
_PRE_TAIL=re.compile(r"^\s*(?:(?:nhíu mày|gật đầu|lắc đầu|thở dài|cúi đầu|ngẩng đầu|mỉm cười)\s*,\s*)?"+_MOD+_VERB+r"(?:\s+một tiếng)?\s*[:：]$",re.I)

_DESC=r'(?:cô gái(?: áo trắng| yếm trắng)?|thiếu niên(?: tuấn lãng)?|người phụ nữ|thiếu nữ|ông lão|lão giả|nam tử|nữ tử|nha hoàn|quản sự(?: chuồng ngựa)?)'
_INTRO=re.compile(r'(?im)(?:^|[.!?。！？]\s+)(?P<desc>'+_DESC+r')(?:\s+(?:này|kia))?\s+tên là\s+')
_HEAD=re.compile(r'^('+_DESC+r')(?:\s+(?:này|kia))?\b',re.I)
_BREAK=re.compile(r'(?m)^\s*(?:\*{3,}|-{3,}|\.{3,}|…+)\s*$')

def resolve_scene_identity(rows,index,cancel=None):
    """Only exact explicit naming, in a bounded local scene. A descriptor
    without an explicit name stays unresolved; never count it as a named role.
    Reject competing names, scene transitions and ambiguous speech tags.
    """
    if not index.pattern:return {}
    introductions={}; barriers=[]; proposals={}; departures={}
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if r.kind!='narration':continue
        body=row_narrative_evidence(r)
        if SCENE.search(body) or _BREAK.search(body):barriers.append(i)
        for event in movement_events(body,index,r.start):
            if event.state=="departed":departures.setdefault(event.actor,[]).append(i)
        for m in _INTRO.finditer(body):
            name=index.pattern.match(body,m.end())
            if name and re.match(r'\s*(?:[,，.!?。！？]|$)',body[name.end():]):
                introductions.setdefault(m['desc'].casefold(),[]).append((i,r.start+m.start("desc"),index.name(name)))
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if r.kind!='dialogue' or r.speaker!=UNKNOWN or r.method!='unknown' or r.review!='pending' or r.subtype not in ('dialogue','thought'):continue
        hits=[]; unmatched=False
        for direction,j in [('before',i-1),('after',i+1)]:
            if not 0<=j<len(rows) or rows[j].kind!='narration':continue
            body=row_narrative_evidence(rows[j]);
            if SCENE.search(body) or _BREAK.search(body):continue
            if direction=='before':
                clause=re.split(r'[.!?。！？;；\n]',body.rstrip())[-1].strip()
                if not _PRE.search(clause) or _NEG.search(clause):continue
            else:
                if body.startswith(('\n','\r')):continue
                clause=body.lstrip(' ,\t');
            m=_HEAD.match(clause)
            if not m:continue
            if direction=='after' and not _POST.match(clause[m.end():]):continue
            if direction=='before' and (index.mentions(clause) or not _PRE_TAIL.fullmatch(clause[m.end():])):continue
            candidates=set()
            for k,offset,name in introductions.get(m[1].casefold(),[]):
                if abs(offset-r.start)>3500 or abs(k-i)>40:continue
                lo,hi=sorted((i,k)); b=bisect_left(barriers,lo)
                if b<len(barriers) and barriers[b]<=hi:continue
                if any(lo<=d<=hi for d in departures.get(name,())):continue
                candidates.add(name)
            if len(candidates)==1:hits.append(next(iter(candidates)))
            elif len(candidates)>1:hits.extend(candidates)
            else:unmatched=True
        if not unmatched and len(set(hits))==1:proposals[i]=hits[0]
    for i,name in proposals.items():
        rows[i].speaker,rows[i].method,rows[i].review=name,'context-scoped-identity','suggested'
    return proposals

# Explicit addressee syntax: the object of a direction/gesture is not a speaker.
# A closed list of actor actions avoids accepting embedded clauses or reported speech.
_ACTION_PREFIX=re.compile(r'^\s*(?:(?:xoay người|quay người|thu kiếm lại|nhíu mày|chau mày|lắc đầu|gật đầu|nuốt nước miếng|cười cười|ngẩng đầu)\s*,\s*)?\s*(?:(?:lập tức|khẽ|nhẹ nhàng|ngược lại|lén lút)\s+){0,2}(?:hướng|liếc(?: nhìn)?|trừng mắt nhìn|nhìn|chỉ vào|vỗ lưng|đẩy|ngăn)\s+$',re.I)
_OBJECT_TAIL=re.compile(r'^\s*(?:(?:một cái|lại|ra)\s*)?(?:,\s*)?'+_MOD+_VERB+r'(?:\s+một tiếng)?\s*[:：]$',re.I)

def resolve_addressed_subject(rows,index,cancel=None):
    """Resolve a direct named actor + transitive gesture + named object + speech tag."""
    if not index.pattern:return {}
    proposals={}
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if i==0 or r.kind!='dialogue' or r.speaker!=UNKNOWN or r.method!='unknown' or r.review!='pending' or r.subtype not in ('dialogue','thought'):continue
        left=row_narrative_evidence(rows[i-1]); clause=re.split(r'[.!?。！？;；\n]',left.rstrip())[-1].strip()
        if not _PRE.search(clause) or _NEG.search(clause):continue
        names=list(index.pattern.finditer(clause))
        if len(names)!=2 or names[0].start()!=0:continue
        actor,obj=names
        if index.name(actor)==index.name(obj):continue
        if not _ACTION_PREFIX.fullmatch(clause[actor.end():obj.start()]):continue
        tail=clause[obj.end():]
        if not _OBJECT_TAIL.fullmatch(tail):continue
        # "A nhìn B nói" can describe B speaking; require a clause boundary.
        if re.search(r"(?:nhìn|liếc)\s+$",clause[actor.end():obj.start()],re.I) and "," not in tail:continue
        # Reject explicit postposed competing speaker or other ambiguous tag.
        right=row_narrative_evidence(rows[i+1]) if i+1<len(rows) else ''
        if right and not right.startswith(('\n','\r')):
            right=right.lstrip(' ,\t');other=index.pattern.match(right)
            if other and _POST.match(right[other.end():]) and index.name(other)!=index.name(actor):continue
            if _HEAD.match(right):continue
        proposals[i]=index.name(actor)
    for i,name in proposals.items():rows[i].speaker,rows[i].method,rows[i].review=name,'context-addressed-subject','suggested'
    return proposals
