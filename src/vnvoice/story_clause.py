"""Text-only clause evidence, with explicit direction and bounded grammar.
No inferred identity or mere mention becomes an anchor.
"""
import re
from .story_roles import analyze_clause, Roles, _head
from .story_unified import UNKNOWN, check_cancel
from .story_structure import content_type, row_narrative_evidence

# Closed predicates and modifiers: not arbitrary wildcard text between names.
_MOD = r'(?:(?:khẽ|vội|vội vàng|nhàn nhạt|nghi hoặc|lớn tiếng|cố ý|không chút biểu cảm|trực tiếp|thản nhiên|lạnh lùng|kinh ngạc|nghiêm mặt|dứt khoát|bỗng nhiên|bỗng|đột nhiên|lại|liền|mới|tự nhiên|cung kính|ấp úng|thờ ơ|bất đắc dĩ|ngơ ngác|lúng túng|mừng rỡ|bực bội|thuận miệng|hạ giọng|cười như không cười|tức giận|chậm rãi|từ từ|nhẹ nhàng|không khỏi)\s+){0,4}'
_VERB = r'(?:nói giọng quái gở|hừ lạnh nói|lắc đầu nói|mỉm cười nói|truy vấn|kinh hô|khẽ mở lời|mở lời|mở miệng|thốt lên|nhắc nhở|giải thích|phản bác|nói tiếp|buột miệng|cười nói|cười khổ nói|thì thầm|lẩm bẩm|lầm bầm|cảm khái nói|xin tha|quát khẽ|hét lớn|hét lên|thét lên|lên tiếng|cất tiếng|đáp lại|đáp lời|trả lời|hỏi lại|nói|hỏi|đáp|quát)'
_POST = re.compile(rf'^{_MOD}{_VERB}(?:\s+(?:một câu|một tiếng(?: kinh hãi| thất thanh)?|một cách thản nhiên|thẳng|với vẻ không chắc chắn|như một đứa trẻ tò mò))?$',re.I)
_ACTION = re.compile(rf'^{_MOD}(?:gật đầu|lắc đầu|xua tay|phất tay|nhíu mày|cau mày|nhún vai|xoa bụng|thở dài|mỉm cười|quay đầu|cúi người|suy nghĩ một lát|có chút cạn lời|không hề nương tay|gục đầu trên bàn|chắp sau lưng|giơ hai ngón tay)$',re.I)
_LOOK = re.compile(rf'^{_MOD}(?:nhìn|liếc nhìn|quay sang nhìn|quay sang|nhìn về phía|vuốt đầu|xoa đầu)\s+',re.I)
_RECALL = re.compile(r'^(?:nhớ tới|nhớ đến|nghĩ tới|nghĩ đến)\s+',re.I)
_LINK = re.compile(r'\s*[,，]\s*(?:(?:rồi|sau đó|liền)\s+)?|\s+(?:rồi|sau đó)\s+',re.I)
_PREFIX = re.compile(r'^(?:lúc này|sau đó|nghe vậy|thấy vậy|giờ phút này|một lát sau|một bên)\s*[,，]\s*',re.I)


def clause_roles(clause,index):
    """Accept only complete explicit introduction or postposed speech clause."""
    clause=clause.strip()
    if len(clause)>500 or '\n' in clause or not clause.endswith((':','：','.','。')):return None
    body=clause[:-1].strip()
    # Reuse existing exact grammar, including perception and interruption.
    old=analyze_clause(body+':',index)
    if old and (clause.endswith((':','：')) or old.pattern in {'direct','addressed','action-chain'}):return old
    actor,tail=_head(_PREFIX.sub('',body),index)
    if not actor:return None
    parts=_LINK.split(tail)
    if not parts or len(parts)>6 or not _POST.fullmatch(parts[-1]):return None
    listener=None
    for p in parts[:-1]:
        if _ACTION.fullmatch(p):continue
        m=_LOOK.match(p) or _RECALL.match(p)
        if not m:return None
        obj,rest=_head(p[m.end():],index)
        if not obj or rest or obj==actor:return None
        # Gaze is not proof of addressee. Keep it as a mention here.
    return Roles(actor,listener,tuple(sorted(index.mentions(body)-{actor})),pattern='clause-explicit')


def post_roles(body,index):
    # One paragraph break is normal for translated novels. A blank paragraph
    # or a colon before the first sentence end is not a backward anchor.
    if re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',body):return None
    line=body[:501].lstrip(' \t\r\n').split('\n',1)[0]
    m=re.match(r'^([^.!?。！？:：;；]{1,400})[.。]',line)
    if not m:return None
    actor,tail=_head(m[1],index)
    if actor:
        # Recognize a completed response followed by a planned departure.
        # The negated attention predicate does not negate the later speech.
        explicit=re.fullmatch(r'không hề để ý đến (?:gò má ửng hồng của |lời nói của )?(.+?),\s*thản nhiên đáp một tiếng rồi định rời đi',tail,re.I)
        if explicit:
            obj,rest=_head(explicit[1],index)
            if obj and not rest and obj!=actor:return Roles(actor,None,(obj,),pattern='clause-post-response')
    from .story_role_ownership import ownership
    result=clause_roles(m[0],index) or ownership(m[1],index,after=True)
    if result:return result
    # A completed explicit speech predicate can precede a separate reaction
    # or action. Do not use later named mentions as the speech subject.
    for comma in re.finditer(r'[,，]',m[1]):
        prefix=m[1][:comma.start()]
        actor,tail=_head(_PREFIX.sub('',prefix),index)
        if actor and _POST.fullmatch(tail):
            return Roles(actor,None,(),pattern='clause-post-complete')
    from .story_resolution import resolve_after
    return resolve_after(body,index)


def before_roles(body,index):
    line=body.rstrip().rsplit('\n',1)[-1].strip()
    if not line.endswith((':','：')):return None
    clause=re.split(r'[.!?。！？;；]',line)[-1]
    from .story_role_ownership import ownership
    from .story_events import analyze_events
    direct = clause_roles(clause,index) or ownership(clause[:-1],index) or analyze_events(clause,index)[1]
    if direct:return direct
    from .story_lead import lead_roles
    lead=lead_roles(clause,index)
    if lead:return lead
    # Fronted passive gaze is not the agent of the main speech event.
    passive = re.fullmatch(r'Bị (?:đôi mắt|ánh mắt) [^,，:：]{1,100} nhìn chằm chằm[,，]\s*(.+)',clause,re.I)
    if passive:
        actor,tail=_head(passive[1][:-1].strip(),index)
        if actor and _POST.fullmatch(tail):
            return Roles(actor,None,tuple(sorted(index.mentions(clause)-{actor})),pattern='passive-fronted-speech')
    # A subordinate unfinished speech event does not own the new quotation.
    interrupted = re.fullmatch(r'Không đợi (?:nàng|hắn|cô ấy|anh ấy) nói xong[,，]\s*(.+)',clause,re.I)
    if interrupted:
        actor,tail=_head(interrupted[1][:-1].strip(),index)
        if actor and (_POST.fullmatch(tail) or _ACTION.fullmatch(tail)):
            return Roles(actor,pattern='fronted-unfinished-turn')
    from .story_resolution import resolve_before
    return resolve_before(body,index)


# A same-line interrupted quotation with an explicit continuation tag is a
# single speaking turn split by narration, not an alternating conversation.
_CONTINUATION = re.compile(rf'^{_MOD}(?:nói tiếp|tiếp tục nói)$', re.I)

def continuation_roles(rows, j, index):
    if not 0 < j < len(rows)-1 or rows[j].kind != 'narration':return None
    if any(content_type(rows[k]) != 'dialogue' for k in (j-1,j+1)):return None
    body=row_narrative_evidence(rows[j])
    if len(body)>200 or '\n' in body or '\r' in body:return None
    body=body.strip()
    if not body.endswith((',', '，')):return None
    actor,tail=_head(body[:-1].strip(),index)
    if not actor or not _CONTINUATION.fullmatch(tail):return None
    # A continuation is not permission to overrule existing assignments.
    # Independent outer anchors must agree even if the row is still unknown.
    for k in (j-1,j+1):
        row=rows[k]
        if row.method=='conflict' or row.speaker not in (UNKNOWN,actor):return None
        # A direct vocative to the alleged speaker contradicts continuity.
        quoted=row.text.strip('“”「」『』«»\" \t\r\n')
        named,rest=_head(quoted,index)
        if named==actor and rest.startswith((',', '，')):return None
    outer_left=before_roles(row_narrative_evidence(rows[j-2]),index) if j>=2 and rows[j-2].kind=='narration' else None
    outer_right=post_roles(row_narrative_evidence(rows[j+2]),index) if j+2<len(rows) and rows[j+2].kind=='narration' else None
    if any(r and r.speaker!=actor for r in (outer_left,outer_right)):return None
    return Roles(actor,pattern='explicit-continuation')


class ClauseEvidence:
    """Per-parse directional cache of immutable text-only role facts.

    Cache negative results too; never cache speaker decisions or share across
    identity indexes. Rows remain structurally unchanged until final expansion.
    """
    def __init__(self, rows, index):
        self.rows, self.index = rows, index
        self._before, self._after = {}, {}

    def continuation(self, j):
        # Current assignments are vetoes only, so never cache this decision.
        return continuation_roles(self.rows,j,self.index)

    def pair(self, i):
        left = right = None
        if i and self.rows[i-1].kind == 'narration':
            if i-1 not in self._before:
                self._before[i-1] = before_roles(row_narrative_evidence(self.rows[i-1]), self.index)
            left = self._before[i-1] or self.continuation(i-1)
        if i+1 < len(self.rows) and self.rows[i+1].kind == 'narration':
            if i+1 not in self._after:
                self._after[i+1] = post_roles(row_narrative_evidence(self.rows[i+1]), self.index)
            right = self._after[i+1] or self.continuation(i+1)
        return left, right


def enrich_clauses(rows,index,cancel=None,*,evidence=None):
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(r)!='dialogue' or r.review=='confirmed' or r.method in {'manual','conflict'} or r.method.startswith(('external-','structure-')):continue
        if r.speaker!=UNKNOWN or r.method!='unknown':continue
        if evidence is not None:
            left,right=evidence.pair(i)
        else:
            left=before_roles(row_narrative_evidence(rows[i-1]),index) if i and rows[i-1].kind=='narration' else None
            right=post_roles(row_narrative_evidence(rows[i+1]),index) if i+1<len(rows) and rows[i+1].kind=='narration' else None
            left=left or continuation_roles(rows,i-1,index)
            right=right or continuation_roles(rows,i+1,index)
        hits={x.speaker for x in (left,right) if x}
        # Only add new evidence to unknown rows; do not override existing roles.
        if len(hits)==1 and r.speaker==UNKNOWN and r.method=='unknown':
            r.speaker,r.method,r.review=next(iter(hits)),'context-clause-explicit','suggested'
