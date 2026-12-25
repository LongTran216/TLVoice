"""RC414: bounded, source-grounded movement events, independent of predicted roles."""
from dataclasses import dataclass
import re
from .story_memory import SCENE
from .story_structure import mask_narrative_text
from .story_scene_memory import _BREAK

@dataclass(frozen=True)
class Movement:
    actor: str
    state: str
    start: int
    end: int

_ADV=r'(?:(?:đã|liền|lập tức|nhanh chóng|ung dung|lặng lẽ|chậm rãi|vội vàng|sau đó)\s+){0,3}'
_EXIT=re.compile(rf'^\s+{_ADV}(?:rời đi|rời khỏi (?:phòng|căn phòng|đại sảnh|nơi này)|bước (?:nhanh )?rời đi|bước ra khỏi phòng|biến mất khỏi tầm mắt|nghênh ngang rời đi)(?:\s+(?:rồi|của họ|của nàng|của hắn))?$',re.I)
_ENTER=re.compile(rf'^\s+{_ADV}(?:bước vào (?:phòng|căn phòng|đại sảnh)|quay trở lại|trở về phòng|xuất hiện trở lại)$',re.I)
# Coordinated movement with a known explicit actor, no intervening names.
_CHAIN=re.compile(r'^\s+(?:đã\s+)?(?:rẽ qua hành lang dài|đi qua bên cạnh họ|xoay người|quay người|dừng bước)\s*,\s*(.*)$',re.I)
_PREFIX=re.compile(r'^(?:không đợi [^,]{1,100} phản ứng lại|sau khi [^,]{1,100}),\s*',re.I)
_UNREAL=re.compile(r'\b(?:nếu|giả sử|định|muốn|chưa|không|nhớ|tưởng tượng|nghe nói|sợ|mong|sẽ|dường như)\b',re.I)

def movement_events(body,index,offset=0):
    """Only explicit completed movement; offsets refer to original text."""
    if not index.pattern:return ()
    body=mask_narrative_text(body)
    out=[]
    for m in re.finditer(r'[^.!?。！？;；\n]+',body):
        raw=m.group(); p=raw.strip(); start=offset+m.start()+len(raw)-len(raw.lstrip())
        prefix=_PREFIX.match(p)
        if prefix and prefix[0].casefold().startswith('không đợi'):
            start+=prefix.end();p=p[prefix.end():]
        if _UNREAL.search(p) or any(c in p for c in '“”"「」'):continue
        n=index.pattern.match(p)
        if not n:continue
        tail=p[n.end():]; chain=_CHAIN.fullmatch(tail)
        if chain:tail=' '+chain[1]
        state='departed' if _EXIT.fullmatch(tail) else 'returned' if _ENTER.fullmatch(tail) else None
        if state:out.append(Movement(index.name(n),state,start,start+len(p)))
    return tuple(out)

def narrative_updates(body,index,offset=0):
    """Order reset and movement evidence by source position."""
    body=mask_narrative_text(body)
    resets=sorted({(m.start(),m.end()) for pat in (SCENE,_BREAK) for m in pat.finditer(body)})
    cursor=0
    for a,b in resets:
        if a<cursor:continue
        yield from movement_events(body[cursor:a],index,offset+cursor)
        yield Movement('', 'reset',offset+a,offset+b)
        cursor=b
        # A temporal reset often introduces the next clause with a comma.
        separator=re.match(r"[ \t]*[,，][ \t]*",body[cursor:])
        if separator:cursor+=separator.end()
    yield from movement_events(body[cursor:],index,offset+cursor)
