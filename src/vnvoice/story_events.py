"""RC411: bounded event chains. Explicit clause heads, not name proximity.
Unsupported clauses abstain; events are not inferred from predicted roles.
"""
from dataclasses import dataclass
import re
from .story_roles import Roles, _head

@dataclass(frozen=True)
class Event:
    actor: str | None
    action: str
    target: str | None
    modality: str
    start: int
    end: int

# The grammar intentionally accepts only complete predicates, not arbitrary
# intervening words or unbounded searches for a final speech verb.
_PREFIX = re.compile(r'^(?:(?:nha hoàn|thiếu niên|thiếu nữ|lão giả|trưởng lão|đại ca|một bên)\s+)',re.I)
_FRONT = re.compile(r'^(?:nhìn bóng lưng|nhìn|thấy|nghe thấy|nghe|không đợi|chưa đợi)\s+',re.I)
_FRONT_TAIL = re.compile(r'(?:càng lúc càng xa|rời đi|đi xa|nói xong|nói gì|nói hết|nói|không nói gì|không lên tiếng|gật đầu|đáp|trả lời)?',re.I)
_ACTION = re.compile(r'(?:(?:khẽ|vội|liền|lại|đột nhiên|bỗng|chậm rãi|từ từ)\s+){0,3}(?:tay nắm chặt chuôi kiếm|nắm chặt chuôi kiếm|hít vào một ngụm khí lạnh|gật đầu|lắc đầu|xua tay|nhíu mày|cau mày|thở dài|mỉm cười|cười|cúi đầu|dừng bước|xoay người lại|dừng bước xoay người lại|mặt biến sắc|sắc mặt tái nhợt|ngẩn ra|sốt ruột|liên tục giậm chân|cười lạnh|không quay đầu lại|hai tay đút túi quần|không nói gì|không lên tiếng|định nói|chưa kịp nói)',re.I)
_SPEECH = re.compile(r'(?:(?:không nhịn được|không khỏi|vội vàng|vội|khẽ|liền|lại|mới|đột nhiên|bỗng|lạnh nhạt|nhàn nhạt|trầm ngâm|thản nhiên|buột miệng|nghiêm mặt|cười như không cười|lớn tiếng|nhẹ giọng|miệng thản nhiên)\s+){0,4}(?:nói ra ba chữ|gắt gỏng|buột miệng|nói tiếp|nói giọng quái gở|trả lời|lên tiếng trước|lên tiếng|mở lời|nói|hỏi|đáp|quát|hét|lẩm bẩm|thầm nghĩ|tự nhủ)(?:\s+(?:một tiếng|một câu|lại|một cách rét buốt))?',re.I)
_TARGET = re.compile(r'^(?:nhìn|liếc nhìn|quay sang|nhớ tới|nhớ đến|nghĩ tới)\s+',re.I)
_LINK = re.compile(r'[,，]\s*(?:(?:rồi|sau đó|nhưng|thì)\s+)?|\s+(?:rồi|sau đó|nhưng|thì)\s+',re.I)

def _actor(text,index):
    a,tail=_head(text,index)
    if a:return a,tail
    return _head(_PREFIX.sub('',text),index)

def analyze_events(body,index):
    """Return event tuple and speech roles for an exact colon-led clause."""
    body=body.strip()
    if len(body)>500 or '\n' in body or not body.endswith((':','：')):return (),None
    text=body[:-1].strip(); parts=[]; start=0
    for m in _LINK.finditer(text):
        parts.append((start,m.start(),text[start:m.start()].strip()));start=m.end()
    parts.append((start,len(text),text[start:].strip()))
    if len(parts)>8:return (),None
    events=[]; actor=None; blocked=set(); mentioned=set(); listener=None
    for i,(start,end,p) in enumerate(parts):
        if not p:return (),None
        if i==0 and p.casefold() in {"một bên","lúc này","sau đó","nghe vậy","thấy vậy"}:continue
        if actor and re.fullmatch(r"người (?:lớn|nhỏ) tuổi hơn một chút",p,re.I):
            events.append(Event(actor,"apposition",None,"description",start,end));continue
        front=_FRONT.match(p) if i==0 else None
        if front:
            obj,tail=_actor(p[front.end():],index)
            if not obj or not _FRONT_TAIL.fullmatch(tail):return (),None
            mentioned.add(obj)
            events.append(Event(None,'fronted-observation',obj,'subordinate',start,end));continue
        # An explicit new head takes precedence over the preceding actor.
        a,tail=_actor(p,index)
        if a:
            actor=a; p=tail
            if not p and i+1<len(parts) and re.fullmatch(r"người (?:lớn|nhỏ) tuổi hơn một chút",parts[i+1][2],re.I):continue
        if not actor:return (),None
        if i==len(parts)-1 and _SPEECH.fullmatch(p):
            if actor in blocked:return (),None
            mode='thought' if re.search(r'\b(?:thầm nghĩ|tự nhủ)\b',p,re.I) else 'actual'
            events.append(Event(actor,p,None,mode,start,end))
            if mode!='actual':return tuple(events),None
            if len(events)<2:return tuple(events),None
            return tuple(events),Roles(actor,listener,tuple(sorted((index.mentions(text)|mentioned)-{actor,listener})),tuple(sorted(blocked-{actor})),pattern='event-explicit')
        if re.fullmatch(r"thấy .+",p,re.I):
            obj,rest=_actor(p[5:],index)
            if obj and _FRONT_TAIL.fullmatch(rest) and obj!=actor:
                events.append(Event(actor,"observe",obj,"actual",start,end));mentioned.add(obj);continue
        if _ACTION.fullmatch(p):
            mode='blocked' if re.fullmatch(r'(?:không nói gì|không lên tiếng|định nói|chưa kịp nói)',p,re.I) else 'actual'
            if mode=='blocked':blocked.add(actor)
            events.append(Event(actor,p,None,mode,start,end));continue
        target=_TARGET.match(p)
        if target:
            obj,rest=_actor(p[target.end():],index)
            if not obj or rest or obj==actor:return (),None
            mode='recalled' if p.casefold().startswith(('nhớ','nghĩ')) else 'actual'
            events.append(Event(actor,p[:target.end()].strip(),obj,mode,start,end));mentioned.add(obj);continue
        return (),None
    return tuple(events),None
