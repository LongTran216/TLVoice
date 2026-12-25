"""Source-backed finite utterance frames; never learn from proposed roles.

Parse the grammatical head, coordinated action clauses and terminal utterance
predicate independently. Object names remain objects. Unknown or competing
subjects invalidate the frame. Literal source spans survive for diagnostics.
"""
import re
from .story_unified import UNKNOWN, check_cancel, direct_before, direct_after
from .story_structure import row_narrative_evidence, content_type
from .story_source_ownership import (
    _ACTION, _STATE_ACTION, _STATE_POSSESS, _STATE_PART, _STATE_OBJECT,
    _ADJUNCT, _state_names, _BLOCK, _OTHER,
)
from .story_clause import before_roles, post_roles
from .story_quote_continuity import speech_body

# Explicit speech/thought, not laughter or a nonverbal reaction.
_VERB = r'(?:nói(?: ngay| tiếp| ra| lớn| một câu)?|hỏi(?: lại)?|đáp(?: lại| lời)?|trả lời|mắng|trách mắng|quát(?: lớn| lên)?|hét(?: lớn| lên)?|hô(?: lên)?|lẩm bẩm|lầm bầm|dò hỏi|mặc niệm|tự nhủ|thầm nghĩ|tự hỏi|cầu xin|nhắc nhở|cười nói|cười nhạo)'
_TAIL = re.compile(r'\b'+_VERB+r'(?:\s+(?:một tiếng|một câu|ra|lớn|nhỏ|khẽ|lên|với giọng (?:lạnh lùng|nghiêm túc|run rẩy)|rất (?:nhẹ|nhỏ|chân thành|nghiêm túc)))?$',re.I)
_MANNER = re.compile(r'^(?:(?:âm thầm|trong lòng|trong miệng|cố sức|cố ý|cũng|lại|liền|vẫn|vừa|mà|thì|rồi|ngược lại|lập tức|không khỏi|khẽ|hơi|lạnh lùng|trầm giọng|nhẹ giọng|lớn tiếng|yếu ớt|giận dữ|cuồng nộ|phẫn nộ|tức giận|hăng hái|châm chọc|châm châm chọc|cười lạnh|cười cười|cười khổ|cười nhạt|nhạt cười|ha ha|hì hì|khặc khặc|nhe răng|âm hiểm|cười|gầm lên|lẩm bẩm|lầm bầm|khinh thường|thản nhiên|ôn nhu|ngây ngô|đắc ý|cầu xin|khóc lóc|vội vàng|chậm rãi|nghiêm túc|bình tĩnh|hưng phấn|điên cuồng|khiêu khích|đột nhiên|cuồng vọng|không chút kiêng dè|nặng nề|thực sự|cao giọng|thấp giọng|lạnh nhạt)\s*)+$',re.I)
_POSSESS = re.compile(r'^(?:(?:ánh mắt|mi tâm|nước mắt|mày|lông mày|sắc mặt|vẻ mặt|thân ảnh|thân hình|thân thể|khóe miệng|hai mắt|đôi mắt|tinh thần|nội tâm|trong lòng|trên mặt|trên tay|hai gò má|gò má|giọng nói|cổ họng|lửa giận)\s+(?:của\s+)?)',re.I)
_ACT = re.compile(r'^(?:còn|lại|vẫn|liền|vừa|ngược lại|thì|đột nhiên|chợt|lập tức|trực tiếp|khẽ|hơi|cũng|sau đó|một lần nữa|lần nữa|chậm rãi|cố sức|cố ý|không khỏi|điên cuồng|nhanh chóng|tiếp tục)\s+',re.I)
_MORE_ACT = re.compile(r'^(?:dẫn đầu|ngửa mặt|gãi đầu|nhạt cười|hăng hái|cười|nước mắt|thân hình|cánh tay|tinh thần|mi tâm|mày|lông mày|trên mặt|trên tay|trong miệng|khóe miệng|đôi môi|hàn quang|một cước|một quyền|một tay|hai tay|quyền trái|quyền phải|tay phải|tay trái|lửa giận|thần sắc|sắc mặt|khẽ|nước miếng|cổ họng|hít sâu|chắp tay|ôm quyền|quan sát|mở miệng|mở hệ thống|dốc hết sức|mặc niệm|khó chịu|dữ tợn|đắc ý|nịnh nọt|châm chọc)\b',re.I)
# Conflicting finite subject, hypothetical or quoted speech must not be flattened.
_STOP = re.compile(r'\b(?:nếu|giả sử|giả như|giả vờ|như thể|phảng phất|tưởng tượng|hồi tưởng|nghe nói|nghe thấy|khiến|bảo|yêu cầu|ra lệnh|định|muốn|chưa kịp|suýt|trong khi|nhưng|thế nhưng|tuy nhiên|mặc dù|bởi vì)\b|\ufffc',re.I)
_PRON = re.compile(r'\b(?:hắn|nàng(?: ta)?|gã|y|cô ta|anh ta|bọn họ|chúng|mọi người|đối phương|người kia|người khác)\b',re.I)
_FRONT = re.compile(r'^(?:nhìn|thấy|nghe|khi|sau khi|lời còn chưa dứt|chưa đợi|không đợi|bên cạnh|theo đó|xa xa|lần này|lúc này|cũng đúng lúc này|chợt|đột nhiên|lập tức|ngược lại)\b[^,，]{0,110}[,，]\s*',re.I)
_PLACE = re.compile(r'^(?:bên cạnh|xa xa|lần này|theo đó|lúc này|lập tức|chợt|đột nhiên|ngược lại)\s+',re.I)
_OBJECT = re.compile(r'\b(?:nhìn|liếc|trừng(?: mắt)?|chỉ vào|chĩa về phía|đối với|về phía|trước mặt|bên cạnh|đặt lên vai|đá(?: đá)?|đá vào người|đưa cho|hướng|hướng về|nghĩ đến|nhìn xem|nhìn thoáng qua|rơi vào trước mặt|rơi xuống bên cạnh|tấn công|gác trên cổ|ném vào mắt|đè lên|né tránh|đẩy|ôm|vuốt|đối diện|chặn|ngăn|bỏ qua)\s*(?:[^,;.!?]{0,35}\s)?$',re.I)
# Only a small, unambiguous object complement is permitted after an object name.
_OBJECT_END = re.compile(r'^(?:\s*(?:một cái|lấy một cái|cách đó không xa|chật vật|đang nằm trên mặt đất|mệt mỏi như lợn chết|ra phía trước|trừng mắt|bằng ánh mắt lạnh lùng|nằm bất tỉnh trên mặt đất))*\s*$',re.I)

def action(part):
    p=part.strip()
    if not p:return False
    for _ in range(5):
        a=_ACT.match(p)
        if not a:break
        p=p[a.end():]
    return bool(_ACTION.match(p) or _STATE_ACTION.match(p) or _MORE_ACT.match(p) or _MANNER.fullmatch(p))

def frame(clause,index,names):
    """Return the one explicit actor of a terminal actual utterance."""
    s=clause.strip(' \t,，')
    if not 0<len(s)<=420 or _STOP.search(s) or _BLOCK.search(s):return None
    # A discourse prefix may be an adjunct, never choose a name inside it.
    while (m:=_FRONT.match(s)) and not index.pattern.match(s):
        s=s[m.end():]
    s=_PLACE.sub('',_ADJUNCT.sub('',s))
    possess=_POSSESS.match(s)
    if possess:s=s[possess.end():]
    m=index.pattern.match(s)
    if not m:return None
    actor=index.name(m)
    if actor not in names:return None
    tail=s[m.end():].strip()
    tag=_TAIL.search(tail)
    if not tag:return None
    before=tail[:tag.start()].strip(' ,，')
    # A named object is admitted only when a local relation explicitly governs it.
    # It may not have an independent predicate (A looks at B who says...).
    if _PRON.search(before):return None
    for part in re.split(r'[,，]',before) if before else []:
        part=part.strip()
        if not part or _OTHER.match(part) or index.pattern.match(part) or not action(part):return None
        others=[(a,b,n) for a,b,n in _state_names(part,names) if n!=actor]
        if len(others)>1:return None
        for a,b,n in others:
            if not _OBJECT.search(part[:a]) or not _OBJECT_END.fullmatch(part[b:]):return None
    # A bare possessive body part does not literally speak. The adjective/
    # action chain and explicit utterance predicate together license it.
    if possess and not before:return None
    return actor

def resolve_utterance_frames(rows,index,cancel=None,*,blocked=()):
    if not index.pattern:return {}
    names={n for n in index.names.values() if n.casefold() not in blocked}
    proposals={}
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(r) not in ('dialogue','thought') or (r.speaker,r.method,r.review)!=(UNKNOWN,'unknown','pending'):continue
        left=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        right=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        candidates=[]
        pre=re.search(r'(?:^|[.!?。！？;；\r\n])([^.!?。！？;；\r\n]{1,420})[:：]\s*$',left)
        post=re.match(r'^[ \t,，—–-]*([^.!?。！？;；:\r\n]{1,420})[.!?。！？;；]',right)
        for j,m,mode in ((i-1,pre,'pre-frame'),(i+1,post,'post-frame')):
            if not m:continue
            actor=frame(m[1],index,names)
            if not actor or re.match(r'^'+re.escape(actor)+r'(?:\s+(?:ơi|à|hả))?\s*[,，!！:：?？]',speech_body(r),re.I):continue
            tags=[x[0] for x in (direct_before(left,index),direct_after(right,index)) if x]
            roles=[x.speaker for x in (before_roles(left,index),post_roles(right,index) if right and not re.match(r'^[ \t]*[\r\n]',right) else None) if x]
            if any(x!=actor for x in tags+roles):continue
            a,b=m.start(1),m.end()
            candidates.append(dict(actor=actor,rule=mode,witnesses=[dict(row=j,start=rows[j].start+a,end=rows[j].start+b,quote=rows[j].text[a:b])]))
        if candidates and len({p['actor'] for p in candidates})==1:proposals[i]=candidates[0]
    for i,p in proposals.items():
        rows[i].speaker,rows[i].method,rows[i].review=p['actor'],'context-source-utterance-'+p['rule'],'suggested'
    return proposals

# Distinguish actual game-system output from someone discussing the system.
# Formulaic machine notifications and anchored notification runs are kept
# separate from character voices. First-person, questions and direct speech
# tags are not evidence of a machine notification.
_NOTICE = re.compile(r'^(?:đạt được nhiệm vụ,\s*.+\bnhiệm vụ ban thưởng\s+[\d][\d.,]*\s*(?:vạn\s+)?điểm\s+kinh nghiệm|người chơi\s+[\'‘][^\'’]{1,45}[\'’]\s+(?:đã\s+)?đánh chết\s+.+?\bđạt được\s+(?:cộng\s+)?\d[\d.,]*\s*điểm\s+kinh nghiệm|chúc mừng\s+.+\bthăng cấp,\s*cấp độ hiện tại\s+.+)',re.I)
_SHORT_NOTICE = re.compile(r'^(?:chúc mừng\s*[.…]+|đinh(?:\s*[,，.!…]+\s*đinh){1,6}[.!… ]*|(?:bất bại giá trị|độ thuần thục|kinh nghiệm|huyền khí)\s*(?:cộng|\+)\s*\d+[.!… ]*)$',re.I)

def resolve_system_notices(rows,index,cancel=None):
    # Use only notifications established by the original classifier, not
    # newly inferred candidates. No propagation through prose or scene breaks.
    anchors={i for i,r in enumerate(rows) if content_type(r)=='system' and r.method=='structure-system'}
    out={}
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if (r.speaker,r.method,r.review)!=(UNKNOWN,'unknown','pending') or content_type(r)!='dialogue':continue
        body=speech_body(r)
        left=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        right=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        if direct_before(left,index) or direct_after(right,index) or re.search(r'\b(?:nói|hỏi|quát|mắng|thầm nghĩ|tự nhủ|cười)\s*[:：]\s*$',left,re.I):continue
        if re.search(r'\b(?:ta|tôi|mình|ngươi|chúng ta)\b|[?？]',body,re.I):continue
        m=_NOTICE.match(body)
        witnesses=[dict(row=i,start=r.start,end=r.end,quote=r.text)]
        rule='notification-template'
        if not m:
            if not _SHORT_NOTICE.fullmatch(body):continue
            ref=None
            for step in (-1,1):
                for j in range(i+step,i+step*7,step):
                    if not 0<=j<len(rows):break
                    q=rows[j]
                    if j in anchors:ref=j;break
                    if q.kind=='narration':
                        if q.text.strip() not in ('','...','…') or q.text.count('\n')>1:break
                    elif not _NOTICE.match(speech_body(q)) and not _SHORT_NOTICE.fullmatch(speech_body(q)):break
                if ref is not None:break
            if ref is None:continue
            w=rows[ref];witnesses.append(dict(row=ref,start=w.start,end=w.end,quote=w.text))
            rule='anchored-notification-run'
        out[i]=dict(actor='Hệ thống',rule=rule,witnesses=witnesses)
    for i,p in out.items():
        rows[i].speaker,rows[i].method,rows[i].review,rows[i].subtype='Hệ thống','structure-system','suggested','system'
    return out
