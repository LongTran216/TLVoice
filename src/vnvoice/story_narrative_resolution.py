"""Bounded, bidirectional narrative evidence for unresolved speech (RC1066)."""
import re
from dataclasses import replace
from .story_unified import UNKNOWN, check_cancel
from .story_structure import row_narrative_evidence

_VERB = r'(?:thầm trả lời|thầm nghĩ(?: trong lòng)?|thầm hỏi|thầm kêu|chửi to|quát lớn|hét lớn|tự nhủ|lẩm bẩm(?: nói)?|lầm bầm(?: nói)?|nhắc nhở|hét lên|kêu to|quát|mắng|hỏi|đáp|trả lời|nói|hô|thốt lên)'
_MOD = r'(?:(?:lo lắng|tức giận|lạnh lùng|khẽ|nhẹ giọng|lớn tiếng|bất ngờ|vui vẻ|thản nhiên|trầm giọng|nghiêm túc|đột nhiên|cười|gấp gáp|chậm rãi)\s+){0,4}'
_POST = re.compile(r'^\s*'+_MOD+_VERB+r'(?:\s+một tiếng)?\s*[.!?。！？](?:\s|$)',re.I)
_PRE = re.compile(r'\b'+_VERB+r'(?:\s+một tiếng)?\s*[:：]\s*$',re.I)
_NEG = re.compile(r'\b(?:không|chưa|định|muốn|nghe|suýt)\s+(?:'+_VERB+r')\b',re.I)
_PRON = re.compile(r'^(?:hắn|nàng|y|cô ta|nàng ta|anh ta)\s+',re.I)

def resolve(rows,index,cancel=None):
    # Collect immutable evidence before committing. Never overwrite confirmed or conflicting roles.
    proposals={}
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind!='dialogue' or row.speaker!=UNKNOWN or row.method!='unknown' or row.review!='pending' or row.subtype not in ('dialogue','thought'):continue
        left=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        right=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        candidates=set()
        if right and not right.startswith(('\n','\r')) and index.pattern:
            m=index.pattern.match(right.lstrip(' ,\t'))
            if m and _POST.match(right.lstrip(' ,\t')[m.end():]): candidates.add(index.name(m))
        # Explicit speech tag after a completed action, including a pronoun whose
        # immediately preceding clause has exactly one independently known name.
        if index.pattern:
            line=left.rstrip().split('\n')[-1].strip()
            clauses=[x.strip() for x in re.split(r'[.!?。！？;；]',line) if x.strip()]
            if clauses and _PRE.search(clauses[-1]) and not _NEG.search(clauses[-1]):
                clause=clauses[-1]; m=index.pattern.match(clause)
                if m and len(index.mentions(clause))==1 and not re.search(r'\b(?:nhưng|thế nhưng|còn|trong khi)\b',clause,re.I):
                    candidates.add(index.name(m))
                elif _PRON.match(clause) and len(clauses)>=2:
                    prior=clauses[-2]; m=index.pattern.match(prior)
                    if m and len(index.mentions(prior))==1 and not index.mentions(clause):candidates.add(index.name(m))
        if len(candidates)==1:proposals[i]=next(iter(candidates))
    for i,name in proposals.items():
        rows[i].speaker,rows[i].method,rows[i].review=name,'context-narrative-bounded','suggested'
    return proposals

# Only bridge a contiguous quote run when independent anchors agree at both ends.
# No paragraph break, question/response, vocative, conflict, or manual edit.
def resolve_bridges(rows,cancel=None):
    from .story_quote_continuity import may_inherit, eligible_anchor
    trusted={'rule','context-unified-direct','context-narrative-bounded','context-compound','context-post-reply'}
    proposals={}
    for i,left in enumerate(rows):
        check_cancel(cancel,i)
        if left.method not in trusted or not eligible_anchor(left):continue
        pending=[]; prev=left
        for j in range(i+1,min(i+10,len(rows))):
            r=rows[j]
            if r.kind=='narration':
                if r.text.strip() or '\n' in r.text or '\r' in r.text:break
                continue
            if not may_inherit(left,r) or not may_inherit(prev,r):break
            if r.speaker==UNKNOWN and r.method=='unknown' and r.review=='pending':
                pending.append(j); prev=r
                # may_inherit requires a known anchor; validate next edge using
                # a detached copy, never mutate source or use inferred identity as evidence.
                prev=replace(r,speaker=left.speaker)
                continue
            if pending and r.speaker==left.speaker and r.method in trusted:
                for k in pending:proposals.setdefault(k,set()).add(left.speaker)
            break
    for i,names in proposals.items():
        if len(names)==1:
            rows[i].speaker,rows[i].method,rows[i].review=next(iter(names)),'context-narrative-bridge','suggested'
    return {i:next(iter(n)) for i,n in proposals.items() if len(n)==1}


# Narrative author explicitly says the same speaker is continuing. Unlike a
# bare newline this is a positive discourse relation, scoped to the local run.
_RESUME = re.compile(r'^Nói đến đây[,，]\s*giọng\s+',re.I)
_RESUME_TAIL = re.compile(r'^\s*(?:trầm xuống|cao lên|nhỏ lại|chậm lại|nghẹn lại|run lên)\s*[,，]\s*(?:(?:nghiêm túc|trầm giọng|nhẹ giọng|khẽ|chậm rãi|lạnh lùng)\s+)?(?:nói|nói tiếp|tiếp tục nói)\s*[:：]$|^\s*chuyển sang\s+(?:lạnh lùng|nghiêm túc|trầm thấp|trầm trọng)\s*[:：]$',re.I)
_DIRECT_TAIL = re.compile(r'^\s*(?:(?:bình tĩnh|nghiêm túc|thản nhiên|lạnh lùng|khẽ|trầm giọng|chậm rãi)\s+){0,3}(?:nói|nói tiếp|tiếp tục nói)\s*[:：]$',re.I)
_CONNECTOR = re.compile(r'^(?:bất quá|tuy nhiên|hơn nữa|ngoài ra|thứ hai|thứ ba|thứ tư|vả lại|mặt khác)\s*[,，.…]*\s*$',re.I)
_SWITCH = re.compile(r'^(?:vâng|dạ|tuân lệnh|xin lỗi|cảm ơn|không được|không sai|đúng vậy|đương nhiên|có mặt|đại ca|lão đại|thiếu chủ|sư phụ|ngươi mới là)\b',re.I)

def resolve_author_runs(rows,index,cancel=None):
    """Bounded continuation with independent source anchors. A blank line,
    another narrative event, a competing speaker or an explicit reply blocks
    the run. Newlines alone are neither positive nor negative speaker proof.
    Only fill pending rows; do not overwrite locked, conflicting or old roles.
    """
    from .story_quote_continuity import is_quote, speech_body, ends_question
    from .story_unified import direct_before, direct_after
    from .story_clause import before_roles, post_roles
    if not index.pattern:return {}
    proposals={}
    def narrative(j):
        return row_narrative_evidence(rows[j]) if 0<=j<len(rows) and rows[j].kind=='narration' else ''
    def final_clause(body):
        return re.split(r'[.!?。！？;；\n\r]',body.rstrip())[-1].strip()
    def gap(j):
        return 0<=j<len(rows) and rows[j].kind=='narration' and not rows[j].text.strip() and len(re.findall(r'\r\n|\n|\r',rows[j].text))<=1
    def local(j):
        # No inferred label creates a direct anchor.
        left,right=narrative(j-1),narrative(j+1)
        clause=final_clause(left);m=index.pattern.match(clause)
        hits={index.name(m)} if m and _DIRECT_TAIL.fullmatch(clause[m.end():]) else set()
        for a in (direct_before(left,index),direct_after(right,index)):
            if a and not a[1]:hits.add(a[0])
        l=before_roles(left,index);r=post_roles(right,index) if right and not right.startswith(('\r','\n')) else None
        hits.update(x.speaker for x in (l,r) if x and x.pattern in ('direct','clause-explicit','clause-post-complete'))
        return hits
    def valid(j,name):
        r=rows[j];body=speech_body(r)
        return (is_quote(r) and r.speaker in (UNKNOWN,name) and r.method not in ('conflict','manual')
                and not r.method.startswith(('external-','structure-')) and not _SWITCH.match(body)
                and not re.match(r'^'+re.escape(name)+r'(?:\s+(?:ơi|à|hả))?\s*[,，!！:：?？]',body,re.I)
                and local(j)<= {name})
    def propose(j,name):
        r=rows[j]
        if r.speaker==UNKNOWN and r.method=='unknown' and r.review=='pending':proposals.setdefault(j,set()).add(name)
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if not is_quote(r):continue
        # Explicit author resumption at the boundary of a run, not a bare tag.
        lead=final_clause(narrative(i-1));resume=_RESUME.match(lead)
        if resume:
            m=index.pattern.match(lead,resume.end())
            if m and _RESUME_TAIL.fullmatch(lead[m.end():]):
                name=index.name(m)
                if not valid(i,name):continue
                propose(i,name)
                # Other narrated events before the resume cue may contain
                # a speaker switch. They cannot license a backward bridge.
                if narrative(i-1).strip()!=lead:continue
                run=[];j=i-2
                while j>=0 and len(run)<8 and is_quote(rows[j]) and rows[i].start-rows[j].start<=2500:
                    run.append(j)
                    if not gap(j-1):break
                    j-=2
                ordered=list(reversed(run))+[i]
                short_reply=any(ends_question(rows[a]) and len(speech_body(rows[b]))<35 for a,b in zip(ordered,ordered[1:]))
                if run and not short_reply and local(run[-1])=={name} and all(valid(k,name) for k in run):
                    # A rhetorical question may occur inside an explicit
                    # resumed monologue, but explicit reply cues veto above.
                    for k in run:propose(k,name)
        # A connective-only utterance between two independently anchored same
        # speakers is a continuation candidate, not an automatic alternation.
        if _CONNECTOR.fullmatch(speech_body(r)) and gap(i-1) and gap(i+1) and i>=2 and i+2<len(rows):
            a,b=local(i-2),local(i+2)
            if len(a)==1 and a==b:
                name=next(iter(a))
                if all(valid(k,name) for k in (i-2,i,i+2)):propose(i,name)
    for i,names in proposals.items():
        if len(names)==1:
            rows[i].speaker,rows[i].method,rows[i].review=next(iter(names)),'context-author-run','suggested'
    return {i:next(iter(n)) for i,n in proposals.items() if len(n)==1}

# A cognitive episode can span several quoted reactions. Two narrative
# witnesses are required; an earlier predicted speaker is never an anchor.
_FOCAL_STATE=re.compile(r'^(?:trợn tròn hai mắt|choáng váng|sững sờ|ngây người|ngẩn ra|đờ đẫn|há hốc mồm|kinh ngạc|bối rối|hoang mang|giật mình|ngỡ ngàng|nhíu mày|khó hiểu)(?:\s*[,，]\s*(?:hai mắt mở to|cả người ngây dại))?$',re.I)
_FOCAL_PRONOUN=re.compile(r'\b(?:hắn|nàng|anh ta|cô ta|y|gã)\b',re.I)
_FOCAL_OTHER=re.compile(r'\b(?:người khác|ai đó|có người|một người|hai người|mọi người|cô gái|thiếu nữ|thiếu niên|ông lão|bà lão|giọng nói|tiếng nói|bước vào|đi vào|đi tới|nói|hỏi|đáp|trả lời|nghe thấy|nghe nói|nếu|giả sử|giả vờ|hồi tưởng|nhớ lại|định)\b',re.I)
_EXPERIENCE=re.compile(r'^(?:mọi thứ xung quanh|cảnh vật xung quanh|mọi vật xung quanh)\s+đối với\s+',re.I)
_EXPERIENCE_TAIL=re.compile(r'^\s+(?:đều\s+)?(?:quá|rất|vô cùng|thật)\s+(?:xa lạ|quen thuộc|khó hiểu|kỳ lạ)$',re.I)
_SELF_QUERY=re.compile(r'^(?:(?:mẹ nó|trời ạ|quái lạ)[,，!！]\s*)?(?:chuyện gì (?:thế này|đây|đã xảy ra)|cái tình huống gì đây|đây là đâu|mình đang ở đâu|ta đang ở đâu|tôi đang ở đâu)[?!？！.…\s]*$',re.I)
_FIRST_PERSON=re.compile(r'^(?:ta|tôi|mình)\b',re.I)
_SHORT_WONDER=re.compile(r'^[^?!？！\n]{1,40}(?:\s+ư)?[?？][!！?？]*$')
_ADDRESS=re.compile(r'\b(?:ngươi|các ngươi|các vị|cậu|anh|chị|ông|bà|huynh|đệ|tỷ|muội|mọi người|các bạn)\b',re.I)

def resolve_focal_runs(rows,index,cancel=None):
    """Recover bounded self-reflection with source-only narrative witnesses.
    Does not infer solitude from silence, does not turn a question into an
    automatic same-speaker rule, and never revises an existing role.
    """
    from .story_quote_continuity import is_quote,speech_body
    from .story_memory import SCENE
    from .story_scene_memory import _BREAK
    from .story_unified import direct_before,direct_after
    from .story_subject import SUBJECT
    from .character_director import _explicit_name
    if not index.pattern:return {}
    def witness(body,side):
        if SCENE.search(body) or _BREAK.search(body):return None
        parts=[p.strip(' :：') for p in re.split(r'[.!?。！？;；\r\n]',body) if p.strip(' :：')]
        # On the left, use the last independently named cognitive state,
        # not the most recently mentioned name. All trailing clauses must
        # remain within its local narrative perspective.
        if side=='left':
            for k in range(len(parts)-1,max(-1,len(parts)-5),-1):
                p=parts[k];m=index.pattern.match(p)
                if not m or not _FOCAL_STATE.fullmatch(p[m.end():].strip()):continue
                name=index.name(m);tail=' '.join(parts[k:]);pron={x[0].casefold() for x in _FOCAL_PRONOUN.finditer(tail)}
                # Also veto previously unseen grammatical heads, even if the
                # document index did not discover that person.
                other={_explicit_name(x[1],index.names) for x in SUBJECT.finditer('. '.join(parts[k:]))}-{None,name}
                if len(tail)<=450 and index.mentions(tail)=={name} and not other and len(pron)<=1 and not _FOCAL_OTHER.search(tail) and '\ufffc' not in tail:
                    return name
            return None
        if not parts:return None
        p=parts[0];m=index.pattern.match(p)
        if m and _FOCAL_STATE.fullmatch(p[m.end():].strip()):return index.name(m)
        lead=_EXPERIENCE.match(p)
        if lead:
            m=index.pattern.match(p,lead.end())
            if m and _EXPERIENCE_TAIL.fullmatch(p[m.end():]):return index.name(m)
        return None
    proposals={}; i=0
    while i<len(rows):
        check_cancel(cancel,i)
        if not is_quote(rows[i]):i+=1;continue
        run=[i];j=i
        while j+2<len(rows) and len(run)<9 and rows[j+1].kind=='narration' and not rows[j+1].text.strip() and is_quote(rows[j+2]):
            breaks=len(re.findall(r'\r\n|\r|\n',rows[j+1].text))
            # A blank line normally blocks inheritance. Permit only two
            # mutually reflective questions with an explicit self-query and
            # independent named focal witnesses on BOTH sides below.
            if breaks>1:
                prev,next_=speech_body(rows[j]),speech_body(rows[j+2])
                if breaks>2 or not (_SELF_QUERY.fullmatch(prev) and _SHORT_WONDER.fullmatch(next_) or _SHORT_WONDER.fullmatch(prev) and _SELF_QUERY.fullmatch(next_)):break
            j+=2;run.append(j)
        i=j+1
        if not 2<=len(run)<=8 or run[0]==0 or j+1>=len(rows):continue
        if rows[run[0]-1].kind!='narration' or rows[j+1].kind!='narration':continue
        left=row_narrative_evidence(rows[run[0]-1]);right=row_narrative_evidence(rows[j+1])
        if not left.strip() or not right.strip():continue
        a=witness(left[-1000:],'left');b=witness(right[:500],'right')
        if not a or a!=b:continue
        bodies=[speech_body(rows[k]) for k in run]
        if not any(_SELF_QUERY.fullmatch(t) for t in bodies):continue
        if any(_ADDRESS.search(t) or index.mentions(t) or _SWITCH.match(t) or not (_SELF_QUERY.fullmatch(t) or _FIRST_PERSON.match(t) or _SHORT_WONDER.fullmatch(t)) for t in bodies):continue
        tags=[x for x in (direct_before(left,index),direct_after(right,index)) if x]
        if any(t[0]!=a for t in tags) or any(rows[k].speaker not in (UNKNOWN,a) or rows[k].method in ('manual','conflict') for k in run):continue
        for k,t in zip(run,bodies):
            r=rows[k]
            if r.speaker==UNKNOWN and r.method=='unknown' and r.review=='pending':proposals[k]=a
    for k,a in proposals.items():rows[k].speaker,rows[k].method,rows[k].review=a,'context-perspective-focal-run','suggested'
    return proposals

# An author assertion of solitude is positive evidence, unlike a scene with
# just one named mention. Only a bounded, locally anchored reflective run
# can use it. A new narrated event terminates the run.
_SOLO = re.compile(r'^(?:(?:trong|ở|tại|giữa)\s+[^,，.!?]{1,50}\s+)?chỉ còn(?: lại)?\s+',re.I)
_SOLO_END = re.compile(r'\s+một mình\s*$',re.I)
_REFLECTIVE_TAG = re.compile(r'\b(?:lẩm bẩm(?: nói)?|lầm bầm(?: nói)?|tự nhủ|tự nói|thầm nghĩ(?: trong lòng)?|thầm hỏi)\s*[:：]\s*$',re.I)
_SELF_DECISION = re.compile(r'^(?:thôi được|được rồi|nghĩ nhiều(?: cũng)? vô dụng|bây giờ (?:việc|điều) (?:cấp bách|quan trọng)|(?:ta|tôi|mình) (?:phải|cần|nên|sẽ)|nhất định phải)\b',re.I)
_REMOTE_OR_OTHER = re.compile(r'\b(?:truyền âm|giọng nói|tiếng nói|hệ thống|ai đó|có người|người khác|đối phương|bước vào|đi vào|đi tới|xuất hiện|nghe thấy|nghe nói|bất chợt|bỗng nhiên|đột nhiên|nhớ lại|hồi tưởng|giả sử|nếu|giả vờ)\b',re.I)


def resolve_solitary_runs(rows,index,cancel=None):
    """Author-asserted solitary reflection; independent source anchor required.

    No inference from current speaker labels, and no blanket carry across a
    newline. Every subsequent quote must itself express a self-decision. A
    competing role, new scene, intervening narration or possible external
    voice blocks the entire proposed run. Keep the result a suggestion.
    """
    from .story_quote_continuity import is_quote,speech_body
    from .story_memory import SCENE
    from .story_scene_memory import _BREAK
    from .story_world_identity import _FRONT
    from .story_semantic_frames import parse_frame
    if not index.pattern:return {}
    proposals={}
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if i==0 or not is_quote(r) or rows[i-1].kind!='narration':continue
        lead=row_narrative_evidence(rows[i-1]).rstrip()
        if not _REFLECTIVE_TAG.search(lead):continue
        # Only the two final complete clauses: solitude, then reflective tag.
        # Earlier paragraphs may describe the departure but cannot own speech.
        parts=[p.strip() for p in re.split(r'[.!?。！？;；\r\n]',lead) if p.strip()]
        if len(parts)<2:continue
        solo,tag=parts[-2:]
        if SCENE.search(solo+' '+tag) or _BREAK.search(solo+' '+tag) or _REMOTE_OR_OTHER.search(solo+' '+tag):continue
        a=_SOLO.match(solo)
        if not a:continue
        n=index.pattern.match(solo,a.end())
        if not n or not _SOLO_END.fullmatch(solo[n.end():]):continue
        name=index.name(n)
        clause=tag.rstrip(':：').strip()
        front=_FRONT.match(clause)
        frame=parse_frame(clause[front.end():] if front else clause,index)
        if not frame or frame[0]!=name or frame[1]:continue
        if r.speaker not in (UNKNOWN,name) or r.review=='confirmed' and r.speaker!=name or r.method=='conflict':continue
        j=i; pending=[]; bad=False
        while j+2<len(rows) and rows[j+1].kind=='narration' and not rows[j+1].text.strip() and len(re.findall(r'\r\n|\r|\n',rows[j+1].text))<=1 and is_quote(rows[j+2]):
            j+=2; t=rows[j]; body=speech_body(t)
            if len(pending)>=5 or t.speaker not in (UNKNOWN,name) or t.method in ('conflict','manual') or _ADDRESS.search(body) or _REMOTE_OR_OTHER.search(body) or index.mentions(body) or not _SELF_DECISION.match(body):bad=True;break
            pending.append(j)
        if bad or not pending:continue
        for k in pending:
            t=rows[k]
            if t.speaker==UNKNOWN and t.method=='unknown' and t.review=='pending':proposals[k]=name
    for k,name in proposals.items():rows[k].speaker,rows[k].method,rows[k].review=name,'context-perspective-solitary-run','suggested'
    return proposals

# Retrospective discourse events and explicitly structured lists. A quote's
# speaker is not inferred from proximity or from a previous predicted label.
_CLOSE_TURN = re.compile(r'^(?:(?:vừa\s+)?nói xong|vừa dứt lời)[,，]?\s+', re.I)
_CLOSE_POSSESS = re.compile(r'^(?:khí tức trên người|thân ảnh|thân hình|hai nắm đấm)\s+(?:của\s+)?',re.I)
_CLOSE_ACTION = re.compile(r'^(?:(?:lại|liền|lập tức|trực tiếp|nhanh chóng|lần nữa|bỗng|đột nhiên|khẽ|chậm rãi)\s+){0,4}(?:đi|bước|quay|xoay|siết|ngưng tụ|vận|rời|muốn rời|tăng cường|thu|rút|giơ|vung|đứng|ngồi|lao|chạy|hướng|không đi|huyền khí\b)\b',re.I)
_CLOSE_BAD = re.compile(r'\b(?:nghe|thấy|đáp lại|trả lời|phản ứng|giật mình|kinh ngạc|sững sờ|không ngờ|ngạc nhiên|bị|khiến|nếu|giả sử|hồi tưởng)\b',re.I)
_ANSWER_EVENT = re.compile(r'^(.{1,60}?)\s+không đợi\s+(.{1,60}?)\s+nói xong\s+đã\s+(?:đáp lời|trả lời|đáp lại)[.!?。！？]$',re.I)
_HEARD_TURN = re.compile(r'^(?:nghe|sau khi nghe|vừa nghe)\s+',re.I)
_HEARD_TAIL = re.compile(r'^(?:nói|hỏi|đáp|trả lời)\s+(?:vậy|thế|như vậy|câu này|những lời này)\s*[,，]$',re.I)
_INTERRUPTED_TAIL = re.compile(r'^(?:lời còn chưa nói hết|lời còn chưa dứt|câu nói còn chưa dứt|còn chưa nói hết(?: câu)?)\s*[,，]$',re.I)
_POST_MANNER = re.compile(r'^(?:nói ra|thốt ra|thốt lên)\s+(?:với (?:vẻ mặt|giọng(?: nói)?|ngữ khí)\s+[^.!?。！？;；:：]{1,120}|một câu)\s*[.!?。！？]$',re.I)
_REPEAT_SPEECH = re.compile(r'^(?:liên tiếp|liền|liền một hơi)\s+nói ra\s+(hai|ba|bốn|năm)\s+chữ\s+["“「]([^"”」\r\n]{1,25})["”」](?=[,，.!?。！？])',re.I)
_ENUM = re.compile(r'^(?:thứ\s+(?:hai|ba|tư|bốn|năm|sáu|bảy|tám|chín|mười)|(?:điều|lý do|điểm)\s+thứ\s+(?:hai|ba|tư|bốn|năm))\s*[,，:：]',re.I)
_SELF_NAME = re.compile(r'(?:^|[.!?。！？;,，]\s*|\b(?:nhưng|còn|thì)\s+)(?i:ta|tôi|lão tử|bổn thiếu gia|lão phu)\s+([A-ZÀ-Ỹ][^\W\d_]*(?:\s+[A-ZÀ-Ỹ][^\W\d_]*){1,3})\s+(?:thề|có thể|không|sẽ|nhất định|đã|chính là|cũng)\b')


def resolve_source_turns(rows,index,source_facts,cancel=None,*,blocked=()):
    """Source-grounded completion, answer event and structured continuation.

    Do not propagate inferred assignments. Newline does not itself license a
    speaker switch or continuity. Every proposal retains its literal witnesses.
    """
    from .story_source_ownership import head
    from .story_quote_continuity import is_quote,speech_body
    from .story_unified import direct_before,direct_after
    from .story_clause import before_roles,post_roles
    from .story_memory import SCENE
    from .story_scene_memory import _BREAK
    names=set(index.names.values())|{w.actor for w in source_facts.values() if w.rule in ('source-owner','registry-direct')}
    names={n for n in names if n.casefold() not in blocked}
    direct={i:w for i,w in source_facts.items() if w.actor in names and w.rule in ('source-owner','registry-direct')}
    def narration(j):
        return row_narrative_evidence(rows[j]) if 0<=j<len(rows) and rows[j].kind=='narration' else ''
    def gap(j):
        t=narration(j)
        return 0<=j<len(rows) and rows[j].kind=='narration' and not rows[j].text.strip() and len(re.findall(r'\r\n|\r|\n',t))<=1
    def valid(i,name):
        r=rows[i];body=speech_body(r)
        if name not in names or r.speaker!=UNKNOWN or r.method!='unknown' or r.review!='pending' or not is_quote(r):return False
        if re.match(r'^'+re.escape(name)+r'(?:\s+(?:ơi|à|hả))?\s*[,，!！:：?？]',body,re.I):return False
        left,right=narration(i-1),narration(i+1)
        tags=[x[0] for x in (direct_before(left,index),direct_after(right,index)) if x]
        roles=[x.speaker for x in (before_roles(left,index),post_roles(right,index) if right and not re.match(r'^[ \t]*[\r\n]',right) else None) if x]
        if i in direct:tags.append(direct[i].actor)
        return all(x==name for x in tags+roles)
    def evidence(j,start,end):
        return {'row':j,'start':rows[j].start+start,'end':rows[j].start+end,'quote':rows[j].text[start:end]}
    def anchor(w):return {'start':w.start,'end':w.end,'quote':w.quote}
    proposals={}
    def offer(i,name,rule,ev):
        if valid(i,name):proposals.setdefault(i,[]).append((name,rule,ev))
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if not is_quote(r) or r.speaker!=UNKNOWN or r.method!='unknown' or r.review!='pending':continue
        right=narration(i+1);left=narration(i-1);body=speech_body(r)
        # Explicit retrospective speech completion. A new paragraph, an
        # object-only mention or a reaction by another person is not proof.
        m=re.match(r'^[ \t]*(?:\r?\n[ \t]*)?([^.!?。！？;；\r\n]{1,380})([.!?。！？;；]|$)',right)
        if m and '\ufffc' not in m[1] and not SCENE.search(m[1]) and not _BREAK.search(m[1]):
            cl=m[1].strip(); close=_CLOSE_TURN.match(cl)
            if close:
                tail=cl[close.end():]; poss=_CLOSE_POSSESS.match(tail)
                h=head(tail[poss.end():] if poss else tail)
                if h and h[0] in names and _CLOSE_ACTION.match(h[1]) and not _CLOSE_BAD.search(h[1].split(',')[0]):
                    # Only the grammatical subject may own the completion;
                    # a different named head in a later clause blocks it.
                    if not any((q:=head(p.strip())) and q[0]!=h[0] for p in tail.split(',')[1:]):
                        offer(i,h[0],'completion',[evidence(i+1,m.start(1),m.end(1))])
            answer=_ANSWER_EVENT.fullmatch(cl+m[2])
            if answer and answer[1] in names and answer[2] in names and answer[1]!=answer[2]:
                offer(i,answer[1],'explicit-answer',[evidence(i+1,m.start(1),m.end())])
        # Explicit retrospective deixis: the named object of "nghe X nói vậy"
        # is the previous speaker, unlike the subject who heard/reacted.
        # A named interrupted utterance also binds to the previous quote.
        lead=re.match(r'^[ \t]*(?:\r?\n[ \t]*)?([^,，.!?。！？;；:：\r\n]{1,160}[,，])',right)
        if lead and '\ufffc' not in lead[1] and not SCENE.search(lead[1]):
            part=lead[1].strip();heard=_HEARD_TURN.match(part)
            h=head(part[heard.end():] if heard else part)
            if h and h[0] in names:
                if heard and _HEARD_TAIL.fullmatch(h[1]):
                    offer(i,h[0],'heard-turn',[evidence(i+1,lead.start(1),lead.end(1))])
                elif not heard and _INTERRUPTED_TAIL.fullmatch(h[1]):
                    offer(i,h[0],'interrupted-turn',[evidence(i+1,lead.start(1),lead.end(1))])
        # Postposed reporting of the actual utterance, not a reaction by
        # someone mentioned or a future speech event introducing a colon.
        m2=re.match(r'^[ \t]*([^.!?。！？;；:：\r\n]{1,180}[.!?。！？])',right)
        if m2 and '\ufffc' not in m2[1]:
            h=head(m2[1].strip())
            if h and h[0] in names and _POST_MANNER.fullmatch(h[1]) and not _CLOSE_BAD.search(h[1]):
                offer(i,h[0],'post-reported-turn',[evidence(i+1,m2.start(1),m2.end(1))])
        # In repeated-word dialogue, the author may explicitly name both
        # the speaker and the literal word/count. Match the complete quote,
        # not merely a similar reaction or a different quoted utterance.
        if i+1<len(rows) and rows[i+1].kind=='narration':
            raw=rows[i+1].text
            rmatch=re.match(r'^[ \t]*(?:\r?\n[ \t]*)?([^\r\n]{1,180})',raw)
            if rmatch:
                h=head(rmatch[1].strip())
                if h and h[0] in names:
                    rep=_REPEAT_SPEECH.match(h[1])
                    if rep:
                        count={'hai':2,'ba':3,'bốn':4,'năm':5}[rep[1].casefold()]
                        tokens=[x.strip().casefold() for x in re.split(r'[,，.!?。！？…]+',body) if x.strip()]
                        if tokens==[rep[2].strip().casefold()]*count:
                            end=rmatch.start(1)+rmatch[1].find(h[1])+rep.end()
                            offer(i,h[0],'literal-repeated-turn',[evidence(i+1,rmatch.start(1),end),evidence(i,0,len(r.text))])
        # Self-identification must be corroborated in nearby narration. It
        # cannot be a reported quote or a guessed role name.
        if not any(q in body for q in ('"','“','”','「','」','\'','‘','’')):
            for s in _SELF_NAME.finditer(body):
                name=s[1]
                if name not in names or re.search(r'\b(?:giả sử|nếu|giả vờ|ví dụ|nhắc lại)\b',body[:s.start()],re.I):continue
                # Require the final narrative clause's named head, not any
                # mention from a previous scene or somebody addressed.
                # Locate a foreground named head among the final clauses;
                # body-part / manner continuations may follow it.
                from .story_source_ownership import _SPLIT,_STATE_PART,_state_names,_ADJUNCT
                chunks=list(_SPLIT.finditer(left.rstrip()))
                for k in range(len(chunks)-1,max(-1,len(chunks)-4),-1):
                    part=chunks[k];cl=_ADJUNCT.sub('',part[0].strip());h=head(cl)
                    if not h and ',' in cl:h=head(cl.split(',')[-1].strip())
                    if not h or h[0]!=name:continue
                    trail=left[part.start():].rstrip()
                    if len(trail)>300 or SCENE.search(trail) or _BREAK.search(trail) or '\ufffc' in trail:break
                    if any(n!=name for _,_,n in _state_names(trail,names)):break
                    if any(not _STATE_PART.match(p[0].strip()) for p in chunks[k+1:]):break
                    offer(i,name,'self-identification',[evidence(i-1,part.start(),len(left.rstrip())),evidence(i,0,len(r.text))]);break
        # Explicit list continuation between two independently witnessed
        # turns of the same speaker. No alternating by parity.
        if _ENUM.match(body) and i>=2 and i+2<len(rows) and gap(i-1) and gap(i+1):
            a,b=direct.get(i-2),direct.get(i+2)
            if a and b and a.actor==b.actor and rows[i-2].speaker==rows[i+2].speaker==a.actor and not _SWITCH.match(body):
                offer(i,a.actor,'enumerated-turn',[anchor(a),anchor(b),evidence(i,0,len(r.text))])
    applied={}
    for i,items in proposals.items():
        if len({a for a,_,_ in items})!=1:continue
        name,rule,ev=items[0]
        rows[i].speaker,rows[i].method,rows[i].review=name,'context-source-turn-'+rule,'suggested'
        applied[i]={'actor':name,'rule':rule,'witnesses':ev}
    return applied
