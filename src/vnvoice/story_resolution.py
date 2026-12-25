"""Bounded identity resolution: explicit titled names and local subject continuity.
No global alias creation, gender guesses or dialogue-body evidence.
"""
import re
from .story_roles import Roles, _head
from .story_scene_memory import focus_before, _BREAK
from .story_memory import SCENE

_TITLE = re.compile(r'^(?:nha hoàn|tiểu nha đầu|thiếu nữ|thiếu niên|nam tử|nữ tử|lão giả|ông lão|đại tỷ|sư huynh|sư tỷ)\s+', re.I)
_NAMED_DESC = re.compile(r'^(?:nha hoàn|thiếu nữ|thiếu niên|nam tử|nữ tử|lão giả|ông lão|tiểu thư|công tử)\s+(?:tên là|có tên là|tên gọi là)\s+',re.I)
_PRON = re.compile(r'^(hắn|nàng|cô ấy|anh ấy|cô ta|anh ta|gã)\s+', re.I)
# Only unambiguous named subject plus a closed speech/action grammar.
def resolve_before(body,index):
    from .story_clause import clause_roles
    from .story_lead import lead_roles
    from .story_events import analyze_events
    line=body.rstrip().rsplit('\n',1)[-1].strip()
    if not line.endswith((':','：')) or len(line)>500 or SCENE.search(line):return None
    parts=re.split(r'[.!?。！？;；]',line)
    clause=parts[-1].strip()
    title=_NAMED_DESC.match(clause) or _TITLE.match(clause)
    if title:
        actor,tail=_head(clause[title.end():],index)
        if actor and tail:
            parsed=clause_roles(clause[title.end():],index) or lead_roles(clause[title.end():],index) or analyze_events(clause[title.end():],index)[1]
            if parsed and parsed.speaker==actor:
                return Roles(actor,parsed.listener,parsed.mentioned,parsed.blocked,'explicit-titled-name')
    # Same physical line, immediately preceding completed intransitive action.
    # A different name, ambiguous pronoun, or scene break vetoes resolution.
    p=_PRON.match(clause)
    if not p or len(parts)<2:return None
    prior='.'.join(parts[:-1]).strip()
    if _BREAK.search(prior) or SCENE.search(prior):return None
    state=focus_before(prior,index)
    if not state.actor or state.pronoun not in (None,p[1].casefold()):return None
    if index.mentions(prior)!={state.actor}:return None
    # Substitute only the indexed explicit subject, not a guessed identity.
    synthetic=state.actor+' '+clause[p.end():]
    parsed=clause_roles(synthetic,index) or lead_roles(synthetic,index)
    if parsed and parsed.speaker==state.actor and not parsed.mentioned and not parsed.listener:
        return Roles(state.actor,pattern='local-pronoun-continuity')
    return None

_DEICTIC = re.compile(r'^(?:lời nói này|lời này|câu nói này|câu trả lời này) của\s+',re.I)
_EVAL = re.compile(r'^(?:là thật lòng|là lời thật lòng|hoàn toàn là thật|không phải nói đùa|rất chân thành)$',re.I)
def resolve_after(body,index):
    """Explicit ownership of THIS utterance, not generic mention of speech."""
    if re.match(r'^\s*\n[ \t]*\n',body):return None
    line=body.lstrip(' \t\r\n').split('\n',1)[0]
    m=re.match(r'^([^.!?。！？;；:：]{1,400})[.。]',line)
    if not m:return None
    p=_DEICTIC.match(m[1])
    if not p:return None
    actor,tail=_head(m[1][p.end():],index)
    if actor and _EVAL.fullmatch(tail):return Roles(actor,pattern='explicit-current-utterance-owner')
    return None
