"""RC405: bounded, independently auditable subject/pronoun evidence.
No previous inferred labels or names inside dialogue are used. Experimental:
caller must opt in to mutation; observer may inspect the candidate records.
"""
from dataclasses import dataclass
import re
from .story_scene_memory import focus_before, _BREAK
from .story_memory import SCENE
from .story_unified import UNKNOWN, check_cancel
from .story_structure import content_type

_PRON = r'(?:hắn|nàng|cô ấy|anh ấy|cô ta|anh ta|bà ấy|ông ấy|gã)'
_MOD = r'(?:(?:khẽ|chậm rãi|thản nhiên|lạnh lùng|vội vàng|bỗng|đột nhiên|lại|liền|từ từ|thấp giọng)\s+){0,4}'
_VERB = r'(?:nói tiếp|tiếp tục nói|trả lời|lên tiếng|cất tiếng|lẩm bẩm|thì thầm|quát|hỏi|đáp|nói|hét lên)'
_POST = re.compile(rf'^({_PRON})\s+{_MOD}{_VERB}(?:\s+(?:một tiếng|một câu|lại))?\s*([,.。])',re.I)
_PRE = re.compile(rf'^({_PRON})\s+{_MOD}{_VERB}\s*[:：]$',re.I)
# A possessive body-part construction followed by a matching subject pronoun
# in the same sentence: Cơ thể A chấn động, hai mắt hắn ... .
_POSSESS = re.compile(r'^(?:cơ thể|thân thể|sắc mặt|khuôn mặt|ánh mắt|hai mắt)\s+',re.I)
_STATE = re.compile(r'\s+(?:chấn động|run lên|biến đổi|cứng đờ|khẽ run|đỏ bừng|tái nhợt)\s*,\s*(?:hai mắt|đôi mắt|ánh mắt|tay phải|tay trái)\s+('+_PRON+r')\s+(?:(?:đột nhiên|bỗng|khẽ|lập tức)\s+){0,2}(?:mở ra|nhắm lại|co rút|run lên|siết chặt)\s*$',re.I)

@dataclass(frozen=True)
class CoreferenceEvidence:
    row: int
    actor: str
    pronoun: str
    direction: str
    basis: str

def antecedent(body,index):
    if not body or len(body)>1500 or SCENE.search(body) or _BREAK.search(body):return None
    # Explicit recent actor, with no competing named identity in the window.
    state=focus_before(body,index)
    if state.actor and index.mentions(body)=={state.actor}:
        return state.actor,state.pronoun,'bounded-action'
    parts=[x.strip() for x in re.split(r'[.!?。！？;；\n]',body) if x.strip()]
    if not parts:return None
    last=parts[-1]; p=_POSSESS.match(last)
    if not p:return None
    m=index.pattern.match(last,p.end()) if index.pattern else None
    if not m:return None
    q=_STATE.fullmatch(last[m.end():]);name=index.name(m)
    if q and index.mentions(body)=={name}:return name,q[1].casefold(),'possessive-chain'
    return None

def collect(rows,index,cancel=None):
    result=[]
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(row)!='dialogue' or not i or rows[i-1].kind!='narration':continue
        before=rows[i-1].text
        if SCENE.search(before) or _BREAK.search(before):continue
        # Preposed pronoun tag: separate the last complete clause from its antecedent.
        line=before.rstrip().rsplit('\n',1)[-1].strip()
        pre=_PRE.fullmatch(line)
        if pre:
            base=before.rstrip()[:-len(line)]
            a=antecedent(base,index); tag=pre; direction='before'
        else:
            if i+1>=len(rows) or rows[i+1].kind!='narration':continue
            after=rows[i+1].text
            if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',after):continue
            tag=_POST.match(after.lstrip(' \t\r\n'))
            if not tag:continue
            a=antecedent(before,index);direction='after'
        if not a:continue
        name,pron,basis=a
        if pron and pron!=tag[1].casefold():continue
        result.append(CoreferenceEvidence(i,name,tag[1].casefold(),direction,basis))
    return tuple(result)

def enrich_context_coreference(rows,index,cancel=None,*,experimental=False,facts=None):
    if facts is None: facts=collect(rows,index,cancel)
    if experimental:
        for fact in facts:
            row=rows[fact.row]
            if row.speaker==UNKNOWN and row.method=='unknown' and row.review!='confirmed':
                row.speaker,row.method,row.review=fact.actor,'context-scoped-coreference','suggested'
    return facts
