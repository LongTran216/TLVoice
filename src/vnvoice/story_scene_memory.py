"""RC404: conservative, text-only scene focus and per-turn evidence.
A mention is not a participant. Unparsed narrative clears focus; no inferred
speaker is reused as evidence. This is a bounded scene memory, not full NLU.
"""
from dataclasses import dataclass
import re
from .story_memory import SCENE
from .story_structure import mask_narrative_text, row_narrative_evidence
from .story_unified import check_cancel

_BREAK = re.compile(r'(?m)^\s*(?:…+|\.{3,}|\*{3,}|-{3,})\s*$')
# A fully parsed intransitive action is positive presence evidence. No names
# from objects, recollections or quote bodies are admitted to the focus.
_ACTION = re.compile(r'\s+(?:(?:khẽ|chợt|bỗng|đột nhiên|lập tức|chậm rãi|vội vàng|liền|lại|hơi|bất đắc dĩ)\s+){0,4}(?:nhíu mày|cau mày|gật đầu|lắc đầu|thở dài|ngẩng đầu|cúi đầu|mở mắt|nhắm mắt|đứng dậy|ngồi xuống|ngẩn ra|ngây người|giật mình|mỉm cười|cười khổ|trầm ngâm|xoa đầu|xua tay|phất tay|quay đầu|dừng bước)\s*$',re.I)
_PRON = re.compile(r'^(hắn|nàng|cô ấy|anh ấy|cô ta|anh ta|gã|cô|anh|bà|ông)\b',re.I)
@dataclass(frozen=True)
class SceneFocus:
    actor: str | None = None
    pronoun: str | None = None
    depth: int = 0


def focus_before(body,index):
    """Scan only final bounded narrative clauses, resetting on ambiguity."""
    body=mask_narrative_text(body)
    if len(body)>1000: body=body[-1000:].partition('\n')[2]
    if SCENE.search(body) or _BREAK.search(body): return SceneFocus()
    parts=[p.strip() for p in re.split(r'[.!?。！？;；\n]',body) if p.strip()]
    state=SceneFocus()
    for p in parts[-4:]:
        m=index.pattern.match(p) if index.pattern else None
        if m and _ACTION.fullmatch(p[m.end():]):
            state=SceneFocus(index.name(m),None,0);continue
        pron=_PRON.match(p)
        if state.actor and pron and _ACTION.fullmatch(p[pron.end():]) and state.depth<2 and state.pronoun in (None,pron[0].casefold()):
            state=SceneFocus(state.actor,pron[0].casefold(),state.depth+1);continue
        state=SceneFocus()
    return state


# A standalone tag between two quotes belongs to the preceding turn by
# default when it ends with a period, not a colon. Never transfer it to the
# next speaker. Use exact clauses, not names in reaction or reported speech.
_POST_NAMED = re.compile(r'\s+(?:(?:khẽ|chậm rãi|thản nhiên|lạnh lùng|bỗng|đột nhiên|vội vàng|cung kính|lại|liền|từ từ)\s+){0,4}(?:lên tiếng|cất tiếng|cất lời|hỏi|nói|đáp|trả lời|thì thầm|lẩm bẩm|quát|hét lên)(?:\s+(?:một tiếng|một câu|lại))?\s*[.。]\s*$',re.I)

def post_turn_anchor(body,index):
    body=mask_narrative_text(body)
    if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body):return None
    line=body.lstrip(' \t\r\n').split('\n',1)[0].strip()
    if SCENE.search(line) or _BREAK.search(line):return None
    m=index.pattern.match(line) if index.pattern else None
    if m and _POST_NAMED.fullmatch(line[m.end():]):return index.name(m)
    return None


@dataclass(frozen=True)
class SceneSnapshot:
    row: int
    scene: int
    speaker: str | None
    recipient: str | None
    active: tuple[str, ...]
    mentioned_only: tuple[str, ...]
    focus: str | None
    blocked: tuple[str, ...]
    conflict: bool


def scene_snapshots(rows,index,cancel=None,*,turn_ttl=6,turns=None):
    """Text-derived scene evidence, with bounded recency and hard resets.

    Active means recent *positive interaction evidence*, not proof of physical
    presence. Mention-only is relative to evidence seen so far. No prediction
    is promoted into this memory. Snapshots do not mutate attribution rows.
    """
    from .story_interaction import graph
    if turns is None:turns=graph(rows,index,cancel)
    from .story_scene_state import narrative_updates
    active={}; mentions={}; departed=set(); scene=0; tick=0; result=[]
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind=='narration':
            for event in narrative_updates(row_narrative_evidence(row),index,row.start):
                if event.state=='reset':
                    scene+=1;active.clear();mentions.clear();departed.clear()
                elif event.state=='departed':
                    departed.add(event.actor);active.pop(event.actor,None)
                elif event.state=='returned':
                    departed.discard(event.actor);active[event.actor]=tick
            continue
        if i not in turns:continue
        tick+=1;t=turns[i]
        before=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        focus=focus_before(before,index).actor
        post=post_turn_anchor(after,index)
        candidates={n for n in (t.speaker,post) if n}
        conflict=t.conflict or len(candidates)>1 or bool(candidates.intersection(t.blocked))
        speaker=next(iter(candidates)) if len(candidates)==1 and not conflict else None
        recipient=t.recipient if speaker and t.speaker==speaker else None
        # Only a new independent speech anchor can supersede a departure;
        # a vocative or inferred focus cannot restore physical presence.
        if speaker:departed.discard(speaker)
        blocked=set(t.blocked)|departed
        if focus in blocked:focus=None
        for n in t.mentioned:mentions[n]=tick
        for n in (speaker,recipient,focus):
            if n and n not in blocked:active[n]=tick
        active={n:k for n,k in active.items() if tick-k<turn_ttl}
        mentions={n:k for n,k in mentions.items() if tick-k<turn_ttl}
        result.append(SceneSnapshot(i,scene,speaker,recipient,tuple(sorted(active)),tuple(sorted(set(mentions)-set(active))),focus,tuple(sorted(blocked)),conflict))
    return tuple(result)
