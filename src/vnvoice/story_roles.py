"""RC402: bounded semantic roles for explicit Vietnamese interaction clauses.
Only text-derived identities; mentions never become speech anchors by proximity.
Unrecognized constructions abstain. Scores are not probabilities.
"""
from dataclasses import dataclass
import re
from .story_unified import UNKNOWN, check_cancel
from .story_structure import content_type

@dataclass(frozen=True)
class Roles:
    speaker: str
    listener: str | None = None
    mentioned: tuple[str, ...] = ()
    blocked: tuple[str, ...] = ()
    pattern: str = ''

_MOD = r'(?:(?:khẽ|liền|lại|bỗng|đột nhiên|chậm rãi|thản nhiên|lạnh lùng|lạnh giọng|vội vàng|mới|cung kính|thấp giọng|lớn tiếng)\s+){0,4}'
_VERB = r'(?:nói tiếp|tiếp tục nói|trả lời|lên tiếng|cất tiếng|hỏi|đáp|nói|quát|hét|mắng)'
_SPEECH = re.compile(rf'^{_MOD}{_VERB}(?:\s+(?:với|lại với|về phía)\s+(.+))?$',re.I)
_PERCEPTION = re.compile(r'^(?:nghe|nghe thấy)\s+',re.I)
_INTERRUPT = re.compile(r'^(?:chưa kịp nói|định nói|muốn nói|không nói)(?:\s*,)?\s*(?:thì|nhưng)\s+',re.I)
_ACTION = re.compile(r'^(?:nhìn(?: về phía)?|liếc nhìn|quay sang|nhớ tới|nhớ đến|nghĩ tới|nghĩ đến)\s+',re.I)
_LINK = re.compile(r'(?:\s*,\s*|\s+)(?:rồi|sau đó|liền|cuối cùng)\s+',re.I)
_PREFIX = re.compile(r'^(?:lúc này|sau đó|nghe vậy|thấy vậy|giờ phút này)\s*[,，]\s*',re.I)

def _head(text,index):
    m=index.pattern.match(text) if index.pattern else None
    return (index.name(m),text[m.end():].strip()) if m else (None,text)

def _finish(actor,tail,index,mentions,pattern,listener=None,blocked=()):
    m=_SPEECH.fullmatch(tail)
    if not m:return None
    if m[1]:
        listener,rest=_head(m[1],index)
        if not listener or rest:return None
    if actor==listener or actor in blocked:return None
    return Roles(actor,listener,tuple(sorted(mentions-{actor,listener})),tuple(blocked),pattern)

def analyze_clause(clause,index):
    """Parse only complete, bounded clauses, with explicit grammatical heads."""
    clause=clause.strip()
    if len(clause)>500 or '\n' in clause or not clause.endswith((':','：')):return None
    clause=_PREFIX.sub('',clause[:-1].strip())
    mentions=index.mentions(clause)
    # Fronted perception: Nghe A nói, B đáp.
    p=_PERCEPTION.match(clause)
    if p:
        first,sep,second=clause[p.end():].partition(',')
        a,tail=_head(first.strip(),index); b,reply=_head(second.strip(),index)
        if sep and a and b and a!=b and _SPEECH.fullmatch(tail):
            return _finish(b,reply,index,mentions,'fronted-perception',a)
        return None
    a,tail=_head(clause,index)
    if not a:return None
    p=_INTERRUPT.match(tail)
    if p:
        b,reply=_head(tail[p.end():],index)
        return _finish(b,reply,index,mentions,'interruption',blocked=(a,)) if b else None
    p=_PERCEPTION.match(tail)
    if p:
        b,reply=_head(tail[p.end():],index)
        return _finish(b,reply,index,mentions,'heard-speaker',a) if b and b!=a else None
    direct=_finish(a,tail,index,mentions,'direct')
    if direct:return direct
    # A hỏi B / A đáp B: exact named recipient, not a nested clause.
    m=re.fullmatch(rf'{_MOD}(?:hỏi|đáp|trả lời)\s+(.+)',tail,re.I)
    if m:
        b,rest=_head(m[1],index)
        if b and not rest and b!=a:return Roles(a,b,tuple(sorted(mentions-{a,b})),pattern='addressed')
    # Closed action grammar, each object must be exactly one indexed identity.
    # No arbitrary text between a named object and the next predicate.
    parts=re.split(r"[,，]\s*",tail) if re.search(r"[,，]",tail) and not _LINK.search(tail) else _LINK.split(tail)
    if len(parts)<2 or len(parts)>5:return None
    listener=None
    for part in parts[:-1]:
        part=part.strip(' ,，'); p=_ACTION.match(part)
        if not p:return None
        b,rest=_head(part[p.end():],index)
        if not b or rest:return None
        if part.casefold().startswith(('nhìn','liếc','quay')):listener=b
    return _finish(a,parts[-1].strip(),index,mentions,'action-chain',listener)

def enrich_roles(rows,index,cancel=None):
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if not i or content_type(row)!='dialogue' or row.review=='confirmed' or row.method in {'manual','conflict'} or row.method.startswith(('external-','structure-')):continue
        prev=rows[i-1]
        if prev.kind!='narration':continue
        # Complete final physical line only; never use names inside quotation.
        line=prev.text.rstrip().rsplit('\n',1)[-1].strip()
        clause=re.split(r'[.!?。！？;；]',line)[-1].strip()
        roles=analyze_clause(clause,index)
        if not roles or roles.pattern=='direct':continue
        if row.speaker==UNKNOWN and row.method=='unknown':
            row.speaker,row.method,row.review=roles.speaker,'context-semantic-roles','suggested'
        elif row.speaker!=roles.speaker:
            row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
