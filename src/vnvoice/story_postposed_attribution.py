"""Completed postposed attribution, literal source only.

A postposed clause may terminate at a comma before another event, rather
than the whole sentence. A colon by itself introduces the NEXT quote; only
explicit continuation of speech licenses the previous one. Never use an
unverified previous role as evidence, or project names from quote content.
"""
import re
from .story_structure import row_narrative_evidence,content_type
from .story_unified import UNKNOWN,check_cancel,direct_before,direct_after
from .story_clause import before_roles,post_roles
from .story_source_ownership import expand_source_index
from .story_utterance_frame import frame,action,_OBJECT,_OBJECT_END,_POSSESS,_TAIL,_PRON,_STOP,_BLOCK
from .story_quote_continuity import speech_body

_END=re.compile(r'^[ \t,，—–-]*([^.!?。！？;；:\r\n]{1,420})([.!?。！？;；:：])')
_CONT=re.compile(r'\b(?:lại nói|nói tiếp|tiếp tục nói|lại hỏi|tiếp tục hỏi)\s*$',re.I)
_MANNER=re.compile(r'^(?:(?:rất|hơi|khẽ|vô cùng|cực kỳ|thật sự|thực sự|liền|lại|cũng|vẫn|lập tức|nặng nề|thấp giọng|trầm tư|trịnh trọng|nghiêm túc|nghiêm nghị|thẳng thắn|thản nhiên|âm lãnh|âm u|u ám|lạnh nhạt|lạnh lùng|giận dữ|tức giận|không vui|đau lòng|tự tin|hưng phấn|ngây ngô|ngây ngất|ngây ngốc|khinh thường|nhẹ nhàng|đáng yêu|cẩn thận|vui vẻ|cuồng vọng|hung hăng|không chút kiêng dè|không có ý tốt|không tốt|không giận dữ|bình tĩnh tự nhiên|tùy tiện|nhắc nhở|nhịn không được|cười(?: cười| khổ| lạnh| một tiếng| ha hả)?|mỉm cười|nịnh nọt|làm bộ (?=đau lòng|không vui|nghiêm túc)|giả bộ (?=đau lòng|không vui|tự tin|nghiêm túc))\s*)+$',re.I)
_EXTRA_ACTION=re.compile(r'^(?:(?:lại|liền|vừa|cũng|lập tức|trực tiếp|khẽ|vội vàng|rất)\s+)*(?:dừng lại|bịt mũi|duỗi|bước ra|tiến lên|vác|ngoáy|gãi|ngáp|ngửa mặt|vừa ăn|ăn|tính toán|mỉm cười|lông mày|hai mắt|đôi mắt|khóe miệng|trong ánh mắt|mặt đầy|khí thế|thần sắc|trong lòng|nội tâm|giọng|cất tiếng cười|hạ thấp giọng)\b',re.I)
_TAG_END=re.compile(r'\b(?:nói(?: thẳng| tiếp)?|hỏi(?: lại| rất nghiêm túc)?|dò hỏi|đáp(?: lại| lời)?|trả lời|quát(?: lớn)?|hét(?: lên| lớn)?|cự tuyệt)\s*$',re.I)
_CONFLICT_HEAD=re.compile(r'^(?:nhưng|tuy nhiên|thế nhưng|còn|bọn họ|mọi người|hai người|mấy người|người kia|đối phương|hắn|nàng|y|gã|cô ta|anh ta)\b',re.I)

def _completed(clause,index,names):
    actor=frame(clause,index,names)
    if actor:return actor
    s=clause.strip()
    if not 0<len(s)<=320 or _STOP.search(s) or _BLOCK.search(s):return None
    possess=_POSSESS.match(s)
    if possess:s=s[possess.end():]
    h=index.pattern.match(s)
    if not h:return None
    actor=index.name(h)
    if actor not in names:return None
    tail=s[h.end():].strip()
    tag=_TAG_END.search(tail)
    if not tag:return None
    middle=tail[:tag.start()].strip(' ,，')
    if _PRON.search(middle):return None
    if possess and not middle:return None
    # Every comma component must belong to the same grammatical head.
    # Other named participants require explicit object binding; never accept
    # a new head merely because a speech verb appears later in the sentence.
    for part in re.split(r'[,，]',middle) if middle else []:
        part=part.strip()
        if not part or _CONFLICT_HEAD.match(part) or index.pattern.match(part):return None
        if not (action(part) or _EXTRA_ACTION.match(part) or _MANNER.fullmatch(part)):return None
        for m in index.pattern.finditer(part):
            if index.name(m)==actor:continue
            if not _OBJECT.search(part[:m.start()]) or not _OBJECT_END.fullmatch(part[m.end():]):return None
    return actor

def resolve_postposed(rows,index,source_facts,cancel=None,*,blocked=()):
    index,_=expand_source_index(index,source_facts,blocked=blocked)
    if not index.pattern:return {}
    names={n for n in index.names.values() if n.casefold() not in blocked}
    proposals={}
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if (r.speaker,r.method,r.review)!=(UNKNOWN,'unknown','pending') or content_type(r) not in ('dialogue','thought'):continue
        if i+1>=len(rows) or rows[i+1].kind!='narration':continue
        right=row_narrative_evidence(rows[i+1]);left=row_narrative_evidence(rows[i-1]) if i else ''
        m=_END.match(right)
        if not m:continue
        # Candidate at each comma and at sentence end. On colon-ended text
        # a completed quoted speech clause before a comma is admissible, or
        # explicit repetition/continuation at the colon itself.
        spans=[(c.start(),'post-completed-prefix') for c in re.finditer(r'[,，]',m[1])]
        if m[2] not in ':：':spans.append((len(m[1]),'post-completed-clause'))
        elif _CONT.search(m[1]):spans.append((len(m[1]),'post-explicit-continuation'))
        hits=[]
        for end,rule in spans:
            cl=m[1][:end]
            actor=_completed(cl,index,names)
            if not actor:continue
            # Explicit action after a colon can be a new speaker; only
            # continuation with no extra actor may bind the previous quote.
            if rule=='post-explicit-continuation' and i+2<len(rows) and rows[i+2].speaker not in (UNKNOWN,actor):continue
            body=speech_body(r)
            if re.match(r'^'+re.escape(actor)+r'(?:\s+(?:ơi|à|hả|ca ca|huynh|muội))?\s*[,，!！:：?？]',body,re.I):continue
            left_role=before_roles(left,index)
            right_role=post_roles(right,index)
            if any(x and x[0]!=actor for x in (direct_before(left,index),direct_after(right,index))):continue
            if any(x and x.speaker!=actor for x in (left_role,right_role)):continue
            if i in source_facts and source_facts[i].actor!=actor:continue
            a=m.start(1);b=a+end+(1 if end==len(m[1]) else 0)
            hits.append(dict(actor=actor,rule=rule,witnesses=[dict(row=i+1,start=rows[i+1].start+a,end=rows[i+1].start+b,quote=rows[i+1].text[a:b])]))
        if hits and len({h['actor'] for h in hits})==1:proposals[i]=hits[0]
    for i,p in proposals.items():
        rows[i].speaker,rows[i].method,rows[i].review=p['actor'],'context-source-postposed-'+p['rule'],'suggested'
    return proposals

# A colon following an explicitly private mental state is an introduction
# to the character's internal utterance, not merely a nearby emotion/name.
_MIND=re.compile(r'^(?:trong lòng|nội tâm|trong tâm)\s+(?:(?:âm thầm|thầm|đang|cực kỳ|vô cùng|rất|có chút|càng|lại|một trận|một lần lại một lần|một hồi)\s+)*(?:hưng phấn(?: rối tinh rối mù)?|kích động(?: rối tinh rối mù)?|sảng khoái|chấn động(?: mạnh| một hồi)?|cuồng hỉ|cuồng tiếu|khó chịu|kiên định|lạnh|chửi rủa|mắng|thở dài một tiếng|rít gào|quát(?: mạnh| lớn)?(?: một tiếng)?|lẩm bẩm|thầm nghĩ|thì nói|nghĩ|tự nhủ)$',re.I)
_MIND_PRE=re.compile(r'(?:^|[.!?。！？;；\r\n])([^.!?。！？;；\r\n]{1,420})[:：]\s*$')
_MIND_POS=re.compile(r'^(?:trong lòng|trong tâm|nội tâm)\s+',re.I)

def resolve_private_thoughts(rows,index,source_facts,cancel=None,*,blocked=()):
    index,_=expand_source_index(index,source_facts,blocked=blocked)
    if not index.pattern:return {}
    names={n for n in index.names.values() if n.casefold() not in blocked}
    proposals={}
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if not i or (r.speaker,r.method,r.review)!=(UNKNOWN,'unknown','pending') or content_type(r) not in ('dialogue','thought'):continue
        left=row_narrative_evidence(rows[i-1]);m=_MIND_PRE.search(left)
        if not m:continue
        clause=m[1].strip()
        if _STOP.search(clause) or _BLOCK.search(clause):continue
        # Only an explicit name as the subject or possessor of private mind.
        pos=_MIND_POS.match(clause)
        s=clause[pos.end():] if pos else clause
        h=index.pattern.match(s)
        if not h:continue
        actor=index.name(h);tail=s[h.end():].strip()
        if actor not in names or _PRON.search(tail):continue
        parts=[p.strip() for p in re.split(r'[,，]',tail)]
        mental=(('trong lòng '+parts[-1]) if pos and len(parts)==1 else parts[-1])
        if not _MIND.fullmatch(mental):continue
        # Earlier components must be independent actions of the named head;
        # another actor or a named object without explicit role vetoes.
        if any(not p or _CONFLICT_HEAD.match(p) or index.pattern.match(p)
               or not (action(p) or _EXTRA_ACTION.match(p)) or
               any(index.name(x)!=actor for x in index.pattern.finditer(p))
               for p in parts[:-1]):continue
        right=row_narrative_evidence(rows[i+1]) if i+1<len(rows) else ''
        tags=[v[0] for v in (direct_before(left,index),direct_after(right,index)) if v]
        roles=[v.speaker for v in (before_roles(left,index),post_roles(right,index) if right and not re.match(r'^[ \t]*[\r\n]',right) else None) if v]
        if any(v!=actor for v in tags+roles) or (i in source_facts and source_facts[i].actor!=actor):continue
        # A direct vocative to alleged thinker is contradictory.
        if re.match(r'^'+re.escape(actor)+r'(?:\s+(?:ơi|à|hả|ca ca|huynh|muội))?\s*[,，!！:：?？]',speech_body(r),re.I):continue
        a,b=m.start(1),m.end()
        proposals[i]=dict(actor=actor,rule='explicit-private-state',witnesses=[dict(row=i-1,start=rows[i-1].start+a,end=rows[i-1].start+b,quote=rows[i-1].text[a:b])])
    for i,p in proposals.items():
        r=rows[i];r.speaker,r.method,r.review=p['actor'],'context-source-postposed-private-state','suggested';r.subtype='thought'
    return proposals
