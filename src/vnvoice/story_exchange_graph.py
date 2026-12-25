"""Bounded dialogue exchange constraints. Source events, not speaker parity.

Every accepted role requires a literal source-backed speaker or directed
reaction. Work on immutable source/role snapshots; inferred turns never serve
as anchors. Distinguish quote continuation, answer, and physical reaction.
"""
import re
from .story_unified import UNKNOWN, check_cancel, direct_before, direct_after
from .story_quote_continuity import is_quote,speech_body
from .story_structure import row_narrative_evidence
from .story_utterance_frame import frame
from .story_source_ownership import owner
from .story_clause import before_roles,post_roles

_QUESTION=re.compile(r'[?？][!！?？…]*$')
_REPLY=re.compile(r'^(?:vâng|dạ|ừm|ừ|đương nhiên|đúng vậy|không sai|đúng|không|có|được|yên tâm đi|hiểu rồi|đã rõ|minh bạch|tuân lệnh|chưa|rồi|à|hả|thế này còn tạm được)(?:[.!,?…:;\s]|$)',re.I)
_ACK=re.compile(r'^(?:vâng|dạ|ừm|ừ|đương nhiên|đúng vậy|không sai|đúng|không|có|được|yên tâm đi|hiểu rồi|đã rõ|minh bạch|tuân lệnh|chưa|rồi|à|nghe|thế này còn tạm được)[.!?…\s]*$',re.I)
_LAUGH=re.compile(r'^(?:ha|hà|hắc|hì|khặc|hô)(?:[ ,.!…]+(?:ha|hà|hắc|hì|khặc|hô)){1,10}[.!…\s]*$',re.I)
_APOLOGY=re.compile(r'\b(?:xin lỗi|nhận lỗi)\b',re.I)
_INSTRUCTION=re.compile(r'\b(?:mau|hãy|đừng|cứ|phải|nhớ|cẩn thận|yên tâm|lui ra|đi đi|cho ta|giao.+ra đây)\b',re.I)
_FOLLOWUP=re.compile(r'^(?:vậy|thế|như vậy|vậy thì)\b',re.I)
_FIRST_PERSON=re.compile(r'\b(?:ta|tôi|mình|lão tử|bổn thiếu gia|con|đệ|muội)\b',re.I)
_SECOND_PERSON=re.compile(r'\b(?:ngươi|huynh|muội|anh|chị|cậu|bạn|mày)\b',re.I)
_MENTAL=re.compile(r'\b(?:thầm nghĩ|tự nhủ|trong lòng|nội tâm|nghĩ thầm)\b',re.I)
_VOC_TITLE=re.compile(r'^\s*(?:(?:ca ca|muội muội|đại ca|sư phụ|huynh|muội|ơi|à|lão đệ)\s*)?[,，!?？!！]|^\s+(?:ngươi|huynh|muội|cậu|anh|chị)\b',re.I)
_INTERRUPTED=re.compile(r'^\s*(?:chưa|không) đợi\s+',re.I)
_INT_TAIL=re.compile(r'\s+nói xong[,，]\s*',re.I)
_BAD=re.compile(r'\b(?:nếu|giả sử|giả vờ|như thể|tưởng tượng|hồi tưởng|nghe nói|định nói|muốn nói|chưa nói|không nói)\b',re.I)
_ACTION_REPLY=re.compile(r'^\s*(?:(?:liền|lập tức|vội vàng|hấp tấp|nhanh chóng|thỏa mãn|khẽ|chậm rãi|nhẹ nhàng|ngoan ngoãn|bất đắc dĩ)\s+){0,3}(?:gật(?: gật)? đầu|lắc(?: lắc)? đầu|cúi đầu nhận lỗi|khẽ lên tiếng|đáp một tiếng|đáp lại một tiếng|trả lời một tiếng|cười lớn|cười ha hả|cười một tiếng|cười khổ|cười lạnh|cười khan|cười hì hì|hừ một tiếng|hừ lạnh một tiếng)\b',re.I)
_ACTION_PREFIX=re.compile(r'^\s*(?:(?:liền|lập tức|hấp tấp|vội vàng|nhanh chóng)\s+){0,3}(?:ôm|cầm|nắm|đưa|mang|lấy|nhặt|xách|chạy|đi|lao|rời|quay|bước|uống|nuốt|đem|kéo|dắt|vung|đặt|móc|rút|ngồi|đứng)\b',re.I)
_REPORT_CONT=re.compile(r'^\s*(?:(?:khẽ|liền|lập tức|chậm rãi|vội vàng|nhẹ giọng)\s+){0,3}(?:lên tiếng|đáp(?: lại)? một tiếng|trả lời một tiếng|nói một câu)\s*[,，]\s*(?:lại|rồi|sau đó)\s*(?:hỏi|nói|đáp|tiếp tục nói)\s*[:：]$',re.I)
_STOPWORDS=set('ta ngươi hắn nàng tôi mình họ bọn chúng này kia đó đây không có là và của một những đã lại thì mà cũng còn sẽ được rất phải nếu vậy cho với về ở sao gì nào thế thôi đi lại nữa chứ như từng người cái tên biết muốn làm nói hỏi đáp'.split())

def _words(txt):
    return re.findall(r'[^\W\d_]+',txt.casefold())

def _phrases(txt):
    words=_words(txt)
    return {tuple(words[i:i+n]) for n in (2,3) for i in range(len(words)-n+1) if not any(w in _STOPWORDS for w in words[i:i+n])}

def _overlap(a,b):
    return bool(_phrases(a)&_phrases(b))

def _w(rows,j,a=0,b=None):
    r=rows[j];b=len(r.text) if b is None else b
    return dict(row=j,start=r.start+a,end=r.start+b,quote=r.text[a:b])

def _gap(rows,j):
    return rows[j].kind=='narration' and not rows[j].text.strip() and len(re.findall(r'\r\n|\r|\n',rows[j].text))<=1

def _voc(body,index):
    m=index.pattern.match(body)
    return index.name(m) if m and _VOC_TITLE.match(body[m.end():]) else None

def _unknown(r):
    return (r.speaker,r.method,r.review)==(UNKNOWN,'unknown','pending')

def _named_head(cl,index):
    m=index.pattern.match(cl)
    return (index.name(m),cl[m.end():]) if m else (None,'')

def _anchor(rows,i,index,names):
    # Literal quote boundary. Strict RC1068 frame or the direct speech parser
    # must agree with assigned identity. The assigned identity cannot establish
    # its own anchor. Internal thought tags are not conversational speech.
    r=rows[i];hits=[];ev=[]
    if r.speaker not in names:return None
    for j,side in ((i-1,'pre'),(i+1,'post')):
        if not 0<=j<len(rows) or rows[j].kind!='narration':continue
        t=row_narrative_evidence(rows[j])
        if side=='pre':
            m=re.search(r'(?:^|[.!?。！？;；\r\n])([^.!?。！？;；\r\n]{1,420})[:：]\s*$',t)
            direct=direct_before(t,index)
        else:
            m=re.match(r'^[ \t,，—–-]*([^.!?。！？;；:\r\n]{1,420})[.!?。！？;；]',t) or re.match(r'^[ \t]*([^,:：.!?。！？;；\r\n]{1,100})[,，][ \t]*(?:\r?\n|$)',t)
            direct=direct_after(t,index)
        if not m or _MENTAL.search(m[1]) or _BAD.search(m[1]):continue
        clause=m[1].strip()
        actor=frame(clause,index,names)
        if not actor:
            actor=owner(clause+':',names)
        if not actor:
            # A literal named head and narrow completed speech manner.
            nm,tail=_named_head(clause,index)
            if nm and re.fullmatch(r'\s*(?:(?:khẽ|hưng phấn|phẫn nộ|thản nhiên|nghiêm túc|vội vàng|rất chân thành)\s+){0,3}(?:nói|hỏi|đáp|trả lời|quát)(?:\s+(?:bằng giọng (?:ra lệnh|lạnh lùng|nghiêm túc)|một câu|một tiếng))?',tail,re.I):
                actor=nm
            elif nm and side=='pre' and re.fullmatch(r'\s*thực sự chịu không nổi[,，]\s*(?:vội vàng|lập tức|khẽ)\s+nói',tail,re.I):
                actor=nm
        if direct and not direct[1]:
            if actor and actor!=direct[0]:return None
            actor=direct[0]
        if not actor:continue
        hits.append(actor);ev.append(_w(rows,j,m.start(1),m.end()))
    # Even a positive literal frame cannot override competing clause evidence.
    if hits:
        pre=before_roles(row_narrative_evidence(rows[i-1]),index) if i and rows[i-1].kind=='narration' else None
        post=post_roles(row_narrative_evidence(rows[i+1]),index) if i+1<len(rows) and rows[i+1].kind=='narration' and not rows[i+1].text.startswith(('\n','\r')) else None
        if any(x and x.speaker!=r.speaker for x in (pre,post)):return None
    if hits and set(hits)=={r.speaker}:return dict(actor=r.speaker,witnesses=ev)
    return None

def resolve_exchanges(rows,index,cancel=None,*,blocked=()):
    if not index.pattern:return {}
    names={n for n in index.names.values() if n.casefold() not in blocked}
    proposals={};cache={}
    def anchor(j):
        if j not in cache:cache[j]=_anchor(rows,j,index,names)
        return cache[j]
    def offer(i,actor,rule,ev):
        if actor not in names or not _unknown(rows[i]) or _voc(speech_body(rows[i]),index)==actor:return
        proposals.setdefault(i,[]).append(dict(actor=actor,rule=rule,witnesses=ev))
    i=0
    while i<len(rows):
        check_cancel(cancel,i)
        if not is_quote(rows[i]):i+=1;continue
        a=i;b=i
        while b+2<len(rows) and _gap(rows,b+1) and is_quote(rows[b+2]):b+=2
        i=b+1
        if b==a or b-a>20 or not any(_unknown(rows[j]) for j in range(a,b+1,2)):continue
        turns=list(range(a,b+1,2));body={j:speech_body(rows[j]) for j in turns}
        # Existing contradictory speaker labels never get overwritten.
        if any(rows[j].method in ('conflict','manual') or rows[j].review=='confirmed' for j in turns):continue
        left,right=anchor(a),anchor(b)
        # Directed exchange: A names B, followed by a compatible short reply.
        # B has an independently witnessed final turn answering A in this run.
        if len(turns)==3 and left and right:
            mid=turns[1];A=left['actor'];B=right['actor']
            if A!=B and _voc(body[a],index)==B and (_QUESTION.search(body[a]) or _INSTRUCTION.search(body[a]) or _SECOND_PERSON.search(body[a])):
                if (_ACK.fullmatch(body[mid]) or _LAUGH.fullmatch(body[mid]) or (_QUESTION.search(body[mid]) and _overlap(body[a],body[mid]))) and (_overlap(body[a],body[b]) or _voc(body[b],index)==A or _REPLY.match(body[b])):
                    offer(mid,B,'directed-reply-nucleus',left['witnesses']+[_w(rows,a),_w(rows,mid),_w(rows,b)]+right['witnesses'])
            # Same owner at BOTH boundaries plus repeated topic and a
            # non-answer clarification, not a blanket paragraph inheritance.
            if A==B and not _QUESTION.search(body[a]) and not _REPLY.match(body[mid]) and _overlap(body[mid],body[b]) and (_overlap(body[a],body[mid]) or (_QUESTION.search(body[mid]) and re.match(r'^[A-ZÀ-Ỹ][^,，.!?]{1,30}[,，]',body[mid]) and re.match(r'^là\s+.+[,，]\s*không phải\b',body[b],re.I))) and not _LAUGH.fullmatch(body[mid]):
                if _voc(body[b],index) in (None,_voc(body[mid],index)):
                    offer(mid,A,'same-owner-topic-clarification',left['witnesses']+[_w(rows,a),_w(rows,mid),_w(rows,b)]+right['witnesses'])
            # A short non-question clause repeated in full by source-proven
            # B, immediately after A asks. No generic one-word echo.
            words=_words(body[mid]);last=_words(body[b])
            if A!=B and _QUESTION.search(body[a]) and 2<=len(words)<=5 and not _QUESTION.search(body[mid]) and last[:len(words)]==words and not _voc(body[mid],index):
                offer(mid,B,'answer-literal-continuation',left['witnesses']+[_w(rows,a),_w(rows,mid),_w(rows,b)]+right['witnesses'])
        # A direct vocative plus question plus response, regardless of
        # whether the final reply has an additional part. Require B's name
        # in independent nearby narrative, not merely in the quote.
        if left and len(turns)==2 and _unknown(rows[b]):
            A=left['actor'];B=_voc(body[a],index)
            post=row_narrative_evidence(rows[b+1]) if b+1<len(rows) and rows[b+1].kind=='narration' else ''
            if B and B!=A and _QUESTION.search(body[a]) and _ACK.fullmatch(body[b]) and B in index.mentions(post[:180]):
                q=re.match(r'^[ \t\r\n]*([^.!?。！？;；\r\n]{1,180})',post)
                if q:
                    name,tail=_named_head(q[1],index)
                    if name==B and _ACTION_REPLY.match(tail):
                        offer(b,B,'addressed-ack-reaction',left['witnesses']+[_w(rows,a),_w(rows,b),_w(rows,b+1,q.start(1),q.end(1))])
        # Closed interruption exchange: B was explicitly cut off by A;
        # source A asks, B answers, A asks a linked followup, B answers,
        # and A's independently tagged final instruction closes the run.
        # Speech acts and a literal predicate echo establish the roles.
        if left and right and len(turns)==5 and left['actor']==right['actor'] and a:
            A=left['actor'];lead=row_narrative_evidence(rows[a-1]).rstrip()
            m=re.search(r'(?:^|[.!?。！？;；\r\n])([^.!?。！？;；\r\n]{1,350})[:：]$',lead)
            if m and (p:=_INTERRUPTED.match(m[1])):
                nm=index.pattern.match(m[1],p.end())
                if nm and (t:=_INT_TAIL.match(m[1],nm.end())):
                    B=index.name(nm);other=index.pattern.match(m[1],t.end());j,k,l=turns[1:4]
                    if B!=A and other and index.name(other)==A and a>=2 and is_quote(rows[a-2]) and rows[a-2].speaker==B and _QUESTION.search(body[a]) and _ACK.fullmatch(body[j]) and _FOLLOWUP.match(body[k]) and _QUESTION.search(body[k]) and _FIRST_PERSON.search(body[k]) and _SECOND_PERSON.search(body[k]) and _ACK.fullmatch(body[l]) and _words(body[l]) and _words(body[l])[0] in _words(body[k]) and _INSTRUCTION.search(body[b]):
                        ev=[_w(rows,a-1,m.start(1),m.end()),_w(rows,a-2)]+left['witnesses']+[_w(rows,x) for x in turns]+right['witnesses']
                        for x,name in ((j,B),(k,A),(l,B)):offer(x,name,'interrupted-question-answer-chain',ev)
        # Named source response at end of run: action must match the actual
        # speech act. A mere subsequent mention or gaze cannot authorize it.
        if b+1<len(rows) and rows[b+1].kind=='narration':
            post=row_narrative_evidence(rows[b+1])
            if not re.match(r'^[ \t]*\r?\n[ \t]*\r?\n',post):
                m=re.match(r'^[ \t\r\n]*([^.!?。！？;；\r\n]{1,280})',post)
                if m:
                    clause=m[1];part=re.match(r'^(?:biểu cảm|sắc mặt|ánh mắt|vẻ mặt|mi tâm|khóe miệng)\s+(?:của\s+)?',clause,re.I)
                    B,tail=_named_head(clause[part.end():] if part else clause,index)
                    if B in names and not _BAD.search(m[1]):
                        ev=[_w(rows,b+1,m.start(1),m.end(1))]
                        # A minimal explicit reply governed by a completed
                        # vocal verb, followed by another speech verb.
                        if _REPORT_CONT.fullmatch(tail.strip()) and _ACK.fullmatch(body[b]):
                            offer(b,B,'completed-reply-followup',[_w(rows,b)]+ev)
                        if left and len(turns)==2 and B!=left['actor']:
                            # Command acknowledgement + matching physical act.
                            if _ACK.fullmatch(body[b]) and _INSTRUCTION.search(body[a]) and _ACTION_PREFIX.match(tail) and (_overlap(body[a],m[1]) or (re.match(r'^(?:tuân lệnh|đã rõ|vâng)\b',body[b],re.I) and any(len(w)>=3 and w not in _STOPWORDS for w in set(_words(body[a]))&set(_words(tail))))):
                                offer(b,B,'instruction-execution',left['witnesses']+[_w(rows,a),_w(rows,b)]+ev)
                            # Named nod/apology responds to previous question,
                            # explicit instruction or second-person utterance.
                            action=_ACTION_REPLY.match(tail)
                            if action and (_QUESTION.search(body[a]) or _INSTRUCTION.search(body[a]) or _SECOND_PERSON.search(body[a])):
                                if ('gật' in action[0].casefold() and _ACK.fullmatch(body[b]) and not re.match(r'^(?:không|chưa)\b',body[b],re.I)) or ('lắc' in action[0].casefold() and re.match(r'^(?:không|chưa)\b',body[b],re.I)) or ('nhận lỗi' in action[0].casefold() and _APOLOGY.search(body[b])):
                                    offer(b,B,'reply-action-binding',left['witnesses']+[_w(rows,a),_w(rows,b)]+ev)
                        # The author explicitly contrasts B's spoken response
                        # with B's private thought: two linked speech acts,
                        # not merely a reaction or a new nearby name.
                        if left and B!=left['actor'] and len(turns)==3 and re.search(r'\bnhưng\s+trong lòng\s+(?:thì\s+)?(?:nói|nghĩ|thầm nghĩ)\s*[:：]\s*$',m[1],re.I):
                            j=turns[1]
                            if (_overlap(body[a],body[j]) and _FIRST_PERSON.search(body[j]) and _FIRST_PERSON.search(body[b]) and _SECOND_PERSON.search(body[b]) and re.match(r'^(?:ta|tôi|mình|muội|đệ)\s+(?:cũng|vẫn|không|chỉ)\b',body[b],re.I)):
                                for t in (j,b):offer(t,B,'spoken-private-contrast',left['witnesses']+[_w(rows,x) for x in turns]+ev)
                        # A named subject laughs, and the following clause
                        # explicitly refers to that laughter. If the prior
                        # quote is a laugh next to B's already assigned turn,
                        # the author binds the literal laughter independently.
                        laugh_ref=re.search(r'\b(?:tiếng cười (?:này|đó|ấy)|trận cười (?:này|đó|ấy))\b',post[m.end(1):m.end(1)+180],re.I)
                        if rows[b].speaker==B and b-2>=a and _LAUGH.fullmatch(body[b-2]) and re.search(r'\bcười (?:lớn|ha hả|điên cuồng|vang)\b',tail,re.I) and laugh_ref:
                            stop=m.end(1)+laugh_ref.end()
                            offer(b-2,B,'explicit-laughter-reference',[_w(rows,b-2),_w(rows,b),_w(rows,b+1,m.start(1),stop)])
                        # Author explicitly binds laughter to a named actor,
                        # even when an independently known same actor's
                        # following spoken turn separates laugh and tag.
                        if right and right['actor']==B and re.search(r'\bcười (?:lớn|ha hả|điên cuồng|vang|khổ|lạnh|hì hì)\b',tail,re.I):
                            j=b-2
                            if j>=a and _LAUGH.fullmatch(body[j]) and not _voc(body[b],index):
                                offer(j,B,'reported-laughter',[_w(rows,j),_w(rows,b)]+right['witnesses']+ev)
    out={}
    for j,items in proposals.items():
        if len({p['actor'] for p in items})!=1:continue
        p=items[0];rows[j].speaker,rows[j].method,rows[j].review=p['actor'],'context-source-exchange-'+p['rule'],'suggested';out[j]=p
    return out
