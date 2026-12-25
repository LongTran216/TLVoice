"""Open-world, source-only speech clause ownership.

An explicit subject (or possessor of a body/voice state) is retained through a
chain of finite predicates, not through the nearest proper name. Does not
propagate previous speaker labels. Unsupported grammatical structures abstain.
"""
from collections import Counter
from dataclasses import dataclass
import re
from .story_structure import row_narrative_evidence,content_type
from .story_unified import check_cancel,UNKNOWN
from .story_discourse_grounding import _head

# Lexical classes, not a list of complete sentence templates.
_ADJUNCT=re.compile(r'^(?:(?:chợt|lập tức|đột nhiên|lúc này|giờ phút này|sau đó|cùng lúc đó|cũng (?:chính |đúng )?lúc này|ngược lại|bấy giờ|một lúc sau|mấy phút sau|một lần nữa)\s+)+',re.I)
_POSSESS=re.compile(r'^(?:giọng(?: nói)?|mày|cánh tay|ánh mắt|đôi mắt|hai mắt|khóe miệng|sắc mặt|thần sắc|vẻ mặt|thân hình|thân thể|thân ảnh|tâm thần|nội tâm|trong lòng|lông mày|cơ bắp khóe mắt|mặt|mắt|khóe mắt|cánh tay(?: phải| trái)?|hai nắm đấm)\s+(?:của\s+)?',re.I)
_MOD=r'(?:(?:cũng|đã|đang|vừa|lại|liền|lập tức|chợt|toàn lực|ra sức|lén lút|đương nhiên|thật sự|thực sự|dữ tợn|điên cuồng|ngược lại|căn bản|không thèm|rồi|bất quá|bỗng|bỗng nhiên|đột nhiên|khẽ|hơi|có chút|vô cùng|rất|cực độ|nhanh chóng|chậm rãi|vội vàng|nhẹ nhàng|âm thầm|thầm|trực tiếp|lần nữa|càng thêm|nặng nề|mạnh mẽ|theo bản năng|cuối cùng|không khỏi|một bên|ngay lập tức)\s+){0,5}'
_ACTION=re.compile(r'^'+_MOD+r'(?:đi|bước|tiến|tìm|tấn công|đối mặt|gỡ|xoa|gầm|hét|quát|thu|ngước|khoát|chớp|nheo|cau|nở|ôm|nhấc|rơi|bắn|chắn|đẩy|túm|vuốt|phe phẩy|hé|hất|lau|bĩu|hít|cắn|khống chế|chuyển|chuyển hướng|khôi phục|sửng sốt|luống cuống|dập đầu|thẹn|vui mừng|đau đớn|nổi giận|vặn vẹo|sưng|tràn đầy|tràn|lạnh lẽo|âm u|cuồng tiếu|hiểu ý|nghĩ đến|trấn an|hướng|gặp|cưỡi|lùi|lao|chạy|nhảy|quay|xoay|ngẩng|cúi|nhìn|liếc|trừng|chằm chằm|gắt gao|gật|lắc|cười|nhe|nhếch|nhíu|chau|siết|nắm|vung|phất|giơ|đưa|đá|đạp|đánh|chặn|ngăn|túm|kéo|rút|móc|cầm|lấy|vỗ|đứng|ngồi|thở|nuốt|ho|hừ|nghiêng|gạt|chỉ|ra hiệu|hóa|lóe|biến|run|giật|chấn động|sững sờ|bình tĩnh|kích động|hưng phấn|kinh ngạc|kinh hãi|hoảng hốt|sợ hãi|tái nhợt|đỏ bừng|trợn|mở|nhắm|trầm xuống|sáng|lộ|mang|toát|tan rã|châm chọc|khinh thường|thản nhiên|lạnh lùng|giận dữ|phẫn nộ|tức giận|đắc ý|cầu xin|khóc lóc|từ trong|theo trên|vẻ mặt|sắc mặt|thần sắc|ánh mắt|đôi mắt|hai mắt|khóe miệng|lông mày|cơ bắp|đồng tử|mi tâm|mày|mặt|ngón tay|ngón trỏ|lửa giận|ý niệm|huyền khí|thân ảnh|thân thể|toàn thân|sau lưng|tay|chân|trong lòng|nội tâm|giọng|trên mặt|trường kiếm|quyền|huyền lực|một tay|một cước|một chưởng|một bước|một trận|một thân|lại là|ở trong|trong nháy mắt|với vẻ mặt|với toàn thân|dẫn đầu|thỏa mãn|trong mắt|trên tay|nâng|cưỡng ép|đáng thương|ngây thơ|làm nũng|gắt gao|khó chịu|dữ tợn|vẻn vẹn|đau|cố tình|cố giả bộ|nhẹ|hăng hái|hiện tại|tự nhiên|biết rõ|biết|đoán ra|nghĩ|nói|thầm nghĩ)\b',re.I)
# End-anchored actual speech/thought predicates. No bare reaction alone.
_SAY=re.compile(r'\b(?:nói(?: tiếp| ngay| một câu| một tiếng)?|hỏi(?: lại| một câu)?|đáp(?: lại| lời)?|trả lời|quát(?: lớn| mạnh| chói tai)?|hét(?: lên| lớn)?|hô(?: lên| lớn)?|gầm(?: lên| lớn)?|gào thét|lẩm bẩm|lầm bầm|thì thầm|thầm nhủ|thầm nghĩ(?: trong lòng)?|tự nhủ|nhắc nhở|phân phó|phụ họa|mắng|chửi(?: ầm lên)?|cầu xin|kêu(?: to| lớn| lên)|lên tiếng|thốt lên|cười(?: lớn| to| ha hả| điên cuồng))(?:\s+một tiếng)?$',re.I)
_MANNER=re.compile(r'^(?:(?:cười(?:\s+(?:lạnh|nhạt|khổ|hì hì|ha hả|âm hiểm|đắc ý|dâm tà|cười|khan))?|lạnh lùng|lạnh giọng|lạnh nhạt|thản nhiên|nặng nề|lớn tiếng|trầm giọng|nhẹ giọng|hạ giọng|cao giọng|thấp giọng|ôn nhu|dịu dàng|âm trầm|quan tâm|nhàn nhạt|ngây thơ|vui vẻ|thần bí|khó chịu|khặc khặc|âm hiểm|hì hì|đáng yêu|đáng thương|làm nũng|gào thét|gầm lên|thực sự|rất|vẫn|sau đó|rồi|lần nữa|chăm chú|vui mừng|gấp gáp|tức giận|giận dữ|phẫn nộ|kinh hãi|kinh ngạc|hưng phấn|kích động|châm chọc|khinh thường|nghiêm túc|chân thành|yếu ớt|run rẩy|thì thào|thầm|âm thầm|khẽ|lại|liền|lập tức|trực tiếp|ngây ngô|vội vàng|chậm rãi|vô cùng|không khỏi|hảo tâm|có chút|nhe răng|trong lòng|nội tâm|khóc lóc|cầu xin|một tiếng|mà|bỗng nhiên|đột nhiên)\s+)*$',re.I)
_BLOCK=re.compile(r'\b(?:nếu|giả sử|giả vờ|phảng phất đang nói|như thể đang nói|tưởng tượng|hồi tưởng|nghe nói|nghe thấy|nghe .*? nói|nhìn thấy .*? nói|(?:định|muốn|chưa kịp|suýt|không|chưa|sẽ)\s+(?:(?:thực sự|lại|khẽ|lớn tiếng|trầm giọng)\s+){0,2}(?:nói|hỏi|đáp|quát|hét|trả lời)|bị ép nói|khiến|bảo .*? nói|yêu cầu .*? nói|ra lệnh .*? nói)\b',re.I)
_OTHER=re.compile(r'^(?:hắn|nàng|y|gã|cô ta|anh ta|cô gái|thiếu niên|ông lão|bà lão|người kia|đối phương|một người|người khác|mọi người|hai người|bọn họ|đám đông|giọng nói|tiếng nói|nhưng|thế nhưng|tuy nhiên|trong khi)\b',re.I)
# An object cannot become the actor just by being the last name in a clause.
_OBJECT_PRED=re.compile(r'\b(?:nhìn|liếc|trừng|hướng|đối với|về phía|bên cạnh|trước mặt|đưa cho|giao cho|đưa tới|đá vào|đánh vào|tấn công|nhắc đến|nghĩ đến|dặn dò|ra hiệu cho|gặp|biết|đoán ra|đối mặt|ngăn|chặn|vỗ|kéo|cầm|chỉ vào|đặt lên|nắm lấy|ôm lấy|nghĩ đến|nhớ đến)\b',re.I)
_SPLIT=re.compile(r'[^.!?。！？;；\r\n]+')

@dataclass(frozen=True)
class Witness:
    actor:str
    start:int
    end:int
    quote:str
    rule:str="source-owner"


def head(part):
    part=_ADJUNCT.sub('',part.strip()); possess=_POSSESS.match(part)
    if possess:part=part[possess.end():]
    h=_head(part)
    return h if h and h[1] else None


def owner(clause,names=None,*,head_fn=head,action_fn=_ACTION.match):
    """Require a named grammatical head and a final speech predicate.
    Leading temporal/action adjuncts are accepted only when comma-delimited;
    an unknown clause or new subject after the head ends the chain.
    """
    clause=clause.strip()
    if len(clause)>380 or '\ufffc' in clause or not clause.endswith((':','：')) or re.match(r'^(?:nếu|giả sử|giả như|tưởng tượng|hồi tưởng|giả vờ|ví dụ)\b',clause,re.I):return None
    parts=[p.strip() for p in clause[:-1].split(',')]
    if not parts or len(parts)>9:return None
    # Only skip adjuncts that explicitly introduce the main event.
    n=0
    while n<len(parts)-1 and not head_fn(parts[n]):
        if not re.match(r'^(?:lúc|sau khi|sau đó|chợt|lời còn chưa dứt|đang nói chuyện|vừa nói xong|rất lâu sau|thiếu niên đi rồi|bên cạnh|trên lôi đài|trên bầu trời|tuy nhiên|không lâu sau|đến cuối cùng|âm thanh vừa dứt|lại một trận tiếng|một luồng|một tiếng|hai chưởng|huyền khí kết nối|đầu đầy mồ hôi|cánh tay vừa đứt|nuốt một ngụm|chỉnh sửa lại|nghỉ ngơi|vì|có người phụ nữ|lập tức|đột nhiên|cùng lúc|cũng đúng lúc|cũng chính lúc|ngược lại|mấy phút sau|một lúc sau|nghe|thấy|nhìn|trầm tư|nói xong|chưa đợi|không đợi|đang lúc|khi|vừa|dừng lại|nghe vậy|thấy vậy)\b',parts[n],re.I):return None
        n+=1
    h=head_fn(parts[n]);
    if not h:return None
    name,tail=h
    if names is not None and name not in names:return None
    chain=[tail]
    for p in parts[n+1:]:
        h2=head_fn(p)
        if h2:
            if h2[0]!=name:return None
            p=h2[1]
        chain.append(p)
    if _BLOCK.search(', '.join(chain)):return None
    last=chain[-1];say=_SAY.search(last)
    if not say:return None
    pre=last[:say.start()].strip()
    if pre and not (_MANNER.fullmatch(pre+' ') or action_fn(pre)):return None
    for p in chain[:-1]:
        if not action_fn(p) or _OTHER.match(p) or head_fn(p):return None
    # A capitalized entity immediately followed by an utterance in the same
    # unpunctuated predicate can itself be the speaker, even if not indexed.
    # A comma-separated continuation is handled by the grammatical chain.
    for token in re.finditer(r'(?<!\w)[^\W\d_]+',last):
        if not token[0][0].isupper():continue
        embedded=_head(last[token.start():])
        if not embedded or embedded[0]==name:continue
        rest=embedded[1];tag=_SAY.search(rest)
        if tag and (not rest[:tag.start()].strip() or _MANNER.fullmatch(rest[:tag.start()].strip()+' ')):
            return None
    # Embedded named subjects are not safe unless explicitly objects of an
    # action in the same clause. Never inherit an explicit pronoun subject.
    for p in chain:
        if _OTHER.match(p) or head_fn(p):return None
        if names:
            for other in names:
                if other==name:continue
                for m in re.finditer(r'(?<!\w)'+re.escape(other)+r'(?!\w)',p):
                    prefix=p[:m.start()].rstrip()
                    if not _OBJECT_PRED.search(prefix):return None
                    # A second actor doing/saying something is not an object.
                    suffix=p[m.end():].strip()
                    if re.match(r'^(?:cũng|lại|liền|lập tức|đột nhiên|nói|hỏi|đáp|quát|hét|cười|gật đầu|lắc đầu|trả lời)\b',suffix,re.I):return None
    return name


def collect(rows,index,cancel=None):
    leads={}; candidates=set(); masked={}
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind=='narration':masked[i]=row_narrative_evidence(row)
        if i and content_type(row) in ('dialogue','thought') and i-1 in masked:
            body=masked[i-1].rstrip(); ms=list(_SPLIT.finditer(body))
            if not ms:continue
            m=ms[-1];cl=m[0].strip(); who=owner(cl)
            if who:
                start=rows[i-1].start+m.start()+len(m[0])-len(m[0].lstrip())
                leads[i]=(who,start,cl);candidates.add(who)
    # Independent repeated narrative spelling; never use inferred labels.
    if not candidates:return {}
    pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(candidates,key=lambda n:(-len(n),n)))+r')(?!\w)')
    counts=Counter(m[0] for body in masked.values() for m in pattern.finditer(body))
    names={n for n in candidates if counts[n]>=2 or n.casefold() in index.names}|set(index.names.values())
    out={}
    for i,(who,start,cl) in leads.items():
        if who not in names or owner(cl,names)!=who:continue
        if re.match(r'^'+re.escape(who)+r'(?:\s+(?:ơi|à|hả))?\s*[,，]',rows[i].text.strip('“”「」『』«»" \r\n\t'),re.I):continue
        out[i]=Witness(who,start,start+len(cl),cl)
    return out


# A same-line postposed tag is a complete speech clause; a pronoun chain is
# deliberately weaker and can only fill an unknown. Neither uses old labels.
_POST=re.compile(r'^[ \t,，—–-]*([^.!?。！？;；:：\r\n]{1,380})([.!?。！？])')
_PRON_HEAD=re.compile(r'^(hắn|nàng(?: ta)?|gã|y|anh ta|cô ta|anh ấy|cô ấy)\s+',re.I)
_PRON_ANY=re.compile(r'\b(?:hắn|nàng|gã|y|lão|cô ta|anh ta|cô ấy|anh ấy|bọn họ|mọi người|hai người|người khác|đối phương|cô gái|thiếu niên|ông lão|bà lão)\b',re.I)
_ANCHOR_ACTION=re.compile(r'^'+_MOD+r'(?:thay đổi|nhíu mày|cau mày|gật đầu|lắc đầu|thở dài|ngẩng đầu|cúi đầu|mở mắt|nhắm mắt|đứng dậy|ngồi xuống|ngẩn ra|ngây người|giật mình|mỉm cười|cười khổ|trầm ngâm|choáng váng|kinh ngạc|sững sờ|biến đổi|siết chặt|lạnh lẽo|chấn động|run lên|đỏ bừng|tái nhợt|lóe lên|nhíu chặt|tâm như tro tàn|khó coi|tối sầm lại|ngửa mặt lên trời cười điên cuồng)\b',re.I)

def pronoun_witness(body,base,names):
    # Only contiguous sentences on the final physical line. A pronoun must
    # explicitly be the subject of the terminal speech clause.
    line=body.rstrip().rsplit('\n',1)[-1]; off=base+len(body.rstrip())-len(line)
    chunks=list(_SPLIT.finditer(line))
    if not chunks:return None
    b=chunks[-1]; clause=b[0].strip(); p=_PRON_HEAD.match(clause)
    # A comma can separate an explicitly named affective state from its
    # pronominal continuation; preserve the literal original span.
    if not p:
        split=re.search(r',\s*(?='+_PRON_HEAD.pattern[1:]+r')',clause,re.I)
        if not split:return None
        prior=clause[:split.start()].strip(); clause=clause[split.end():];p=_PRON_HEAD.match(clause)
        start=off+b.start()+len(b[0])-len(b[0].lstrip())
    elif len(chunks)>=2:
        a=chunks[-2]; prior=a[0].strip();start=off+a.start()+len(a[0])-len(a[0].lstrip())
    else:return None
    if not p or len(prior)+len(clause)>280 or '\ufffc' in prior or _BLOCK.search(prior) or _PRON_ANY.search(prior):return None
    h=head(prior)
    if not h or h[0] not in names or not _ANCHOR_ACTION.fullmatch(h[1]):return None
    name=h[0]
    # All remaining proper-name mentions veto the antecedent, including
    # unindexed names. The anchor must not introduce a second grammatical head.
    for other in names:
        if other!=name and re.search(r'(?<!\w)'+re.escape(other)+r'(?!\w)',prior):return None
    for m in re.finditer(r'(?<!\w)[^\W\d_]+',h[1]):
        if m[0][0].isupper() and _head(h[1][m.start():]):return None
    if any(head(x.strip()) or _OTHER.match(x.strip()) for x in h[1].split(',')[1:]):return None
    if owner(name+' '+clause[p.end():],names)!=name:return None
    end=off+b.end()
    return Witness(name,start,end,body[start-base:end-base])


def extended(rows,index,cancel=None,*,pre_facts=None):
    masked={}; post={}; candidates=set()
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if r.kind=='narration':masked[i]=row_narrative_evidence(r)
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(r) not in ('dialogue','thought'):continue
        m=_POST.match(masked.get(i+1,''))
        if m and (name:=owner(m[1]+':')):
            post[i]=(name,m);candidates.add(name)
    # Corroborate newly discovered names in narration, not in old proposals.
    names=set(index.names.values())
    if candidates:
        pat=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(candidates,key=lambda n:(-len(n),n)))+r')(?!\w)')
        counts=Counter(m[0] for body in masked.values() for m in pat.finditer(body))
        names.update(n for n in candidates if counts[n]>=2)
    names.update(w.actor for w in (pre_facts if pre_facts is not None else collect(rows,index,cancel)).values())
    direct={}; weak={}
    for i,(name,m) in post.items():
        if name in names and owner(m[1]+':',names)==name:
            start=rows[i+1].start+m.start(1);end=rows[i+1].start+m.end()
            direct[i]=Witness(name,start,end,rows[i+1].text[m.start(1):m.end()])
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(r) not in ('dialogue','thought') or i-1 not in masked:continue
        w=pronoun_witness(masked[i-1],rows[i-1].start,names)
        if not w and (r.method=="context-source-state" or (r.speaker==UNKNOWN and r.method=="unknown")):
            w=state_witness(masked[i-1],rows[i-1].start,names) or finite_witness(masked[i-1],rows[i-1].start,names)
        if w:weak[i]=w
    return direct,weak


def unopposed(rows,index,cancel=None,*,extra=None,pre_facts=None):
    from .story_unified import direct_after,direct_before
    from .story_clause import post_roles,before_roles
    facts=pre_facts if pre_facts is not None else collect(rows,index,cancel);out={}
    for i,w in facts.items():
        before=row_narrative_evidence(rows[i-1])
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) else ''
        left=direct_before(before,index);right=direct_after(after,index)
        left_roles=before_roles(before,index)
        post=post_roles(after,index) if after and not after.startswith(('\n','\r')) else None
        if any(x and x[0]!=w.actor for x in (left,right)):continue
        if any(x and x.speaker!=w.actor for x in (left_roles,post)):continue
        if after and not re.match(r'^[ \t]*[\r\n]',after):
            m=re.match(r'^[ \t,，—–-]*([^.!?。！？;；:：\r\n]{1,380})[.!?。！？;；]',after)
            if m:
                other=owner(m[1]+':')
                if other and other!=w.actor:continue
        out[i]=w
    post,weak=extra if extra is not None else extended(rows,index,cancel,pre_facts=facts)
    for i,w in post.items():
        if i in facts and facts[i].actor!=w.actor:
            out.pop(i,None);continue
        before=row_narrative_evidence(rows[i-1]) if i else ''
        after=row_narrative_evidence(rows[i+1]);left=direct_before(before,index);right=direct_after(after,index);roles=before_roles(before,index);pr=post_roles(after,index)
        if any(x and x[0]!=w.actor for x in (left,right)) or any(x and x.speaker!=w.actor for x in (roles,pr)):continue
        if re.match(r'^'+re.escape(w.actor)+r'(?:\s+(?:ơi|à|hả))?\s*[,，]',rows[i].text.strip('“”「」『』«»" \r\n\t'),re.I):continue
        out[i]=w
    return out


def expand_source_index(index,witnesses,*,blocked=()):
    """Extend only from unopposed literal speech witnesses, never row labels.

    Existing identity spellings/aliases take precedence. The result is a new
    index; callers decide which consumers may use the additional identities.
    """
    from copy import copy
    extra={w.actor.casefold():w.actor for w in witnesses.values()
           if w.actor.casefold() not in index.names and w.actor.casefold() not in blocked}
    if not extra:return index,{}
    expanded=copy(index)
    expanded.names={**index.names,**extra}
    expanded.pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(expanded.names,key=lambda n:(-len(n),n)))+r')(?!\w)',re.I)
    return expanded,extra


def recover_new_identity_tags(rows,index,witnesses,cancel=None,*,blocked=()):
    """Recover a missing direct tag with the newly corroborated registry.

    Do not rerun or replace the legacy attribution pipeline: a larger registry
    can change old heuristics adversely. Require literal final speech clauses,
    corroborated names and no competing explicit witness. No label propagation.
    """
    from .story_unified import direct_before,direct_after
    from .story_clause import before_roles,post_roles
    from .story_memory import SCENE
    expanded,new=expand_source_index(index,witnesses,blocked=blocked)
    if not new:return {}
    out={}
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if not i or row.kind!='dialogue' or content_type(row) not in ('dialogue','thought') or row.speaker!=UNKNOWN or row.method!='unknown' or row.review!='pending':continue
        if rows[i-1].kind!='narration':continue
        body=row_narrative_evidence(rows[i-1]).rstrip(); chunks=list(_SPLIT.finditer(body))
        if not chunks:continue
        m=chunks[-1];clause=m[0].strip()
        if not clause.endswith((':','：')) or len(clause)>380 or SCENE.search(clause) or _BLOCK.search(clause) or '\ufffc' in clause:continue
        hit=direct_before(clause,expanded)
        if not hit or hit[0].casefold() not in new:continue
        name=hit[0]
        # Find the actual named subject, not a nearby object, and reject a
        # second grammatical head/pronoun after it. Unindexed names can also
        # be competing heads. The final tag must be an actual speech event.
        parts=[p.strip() for p in re.split(r'[,，]',clause[:-1])]
        heads=[(k,head(p)) for k,p in enumerate(parts) if head(p)]
        if not heads or {h[0] for k,h in heads}!={name}:continue
        start_part=heads[0][0]
        if any(_OTHER.match(p) for p in parts[start_part+1:]):continue
        lead=parts[start_part:]
        if any(_PRON_ANY.search(p) for p in lead):continue
        if not _SAY.search(parts[-1]):continue
        if any(n!=name for p in lead for _,_,n in _state_names(p,set(expanded.names.values()))):continue
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) else ''
        right=direct_after(after,expanded);lr=before_roles(clause,expanded)
        pr=post_roles(after,expanded) if after and not re.match(r'^[ \t]*[\r\n]',after) else None
        if any(x and x[0]!=name for x in (right,)) or any(x and x.speaker!=name for x in (lr,pr)):continue
        if i in witnesses and witnesses[i].actor!=name:continue
        if re.match(r'^'+re.escape(name)+r'(?:\s+(?:ơi|à|hả))?\s*[,，]',row.text.strip('“”「」『』«»" \r\n\t'),re.I):continue
        a=rows[i-1].start+m.start()+len(m[0])-len(m[0].lstrip());b=a+len(clause)
        out[i]=Witness(name,a,b,clause,'registry-direct')
    for i,w in out.items():
        rows[i].speaker,rows[i].method,rows[i].review=w.actor,'context-source-registry','suggested'
    return out


def resolve(rows,index,cancel=None,*,blocked=(),direct_out=None):
    pre_facts=collect(rows,index,cancel)
    extra=extended(rows,index,cancel,pre_facts=pre_facts)
    facts=unopposed(rows,index,cancel,extra=extra,pre_facts=pre_facts)
    for i,w in facts.items():
        r=rows[i]
        if r.review=='confirmed' or r.method=='manual':continue
        if r.speaker==UNKNOWN and r.method=='unknown':
            r.speaker,r.method,r.review=w.actor,'context-source-owner','suggested'
        elif r.speaker!=UNKNOWN and r.speaker!=w.actor and r.review=='suggested':
            if r.method in ('context-subject-tag','context-continuation','context-quote-run','context-memory-reaction') and r.speaker not in w.quote:
                r.speaker,r.method,r.review=w.actor,'context-source-owner','suggested'
            else:r.speaker,r.method,r.review=UNKNOWN,'conflict','pending'
    # Grow the registry from source evidence, before any weak proposals.
    recovered=recover_new_identity_tags(rows,index,facts,cancel,blocked=blocked)
    if direct_out is not None:direct_out.update(facts);direct_out.update(recovered)
    # Pronoun attribution is a proposal only, never a hard veto or correction.
    post,weak=extra
    from .story_unified import direct_after,direct_before
    from .story_clause import post_roles,before_roles
    for i,w in weak.items():
        r=rows[i]
        if r.speaker!=UNKNOWN or r.method!='unknown' or r.review=='confirmed':continue
        if any(i in evidence and evidence[i].actor!=w.actor for evidence in (post,pre_facts)):continue
        before=row_narrative_evidence(rows[i-1]);after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) else ''
        left=direct_before(before,index);right=direct_after(after,index);lr=before_roles(before,index);pr=post_roles(after,index) if after and not after.startswith(('\n','\r')) else None
        if any(x and x[0]!=w.actor for x in (left,right)) or any(x and x.speaker!=w.actor for x in (lr,pr)):continue
        if re.match(r'^'+re.escape(w.actor)+r'(?:\s+(?:ơi|à|hả))?\s*[,，]',r.text.strip('“”「」『』«»" \r\n\t'),re.I):continue
        r.speaker,r.method,r.review=w.actor,('context-source-state' if w.rule!='source-owner' else 'context-source-pronoun'),'suggested'
        facts[i]=w
    facts.update(recovered)
    return facts

# A bounded source-state tracker, distinct from previous-speaker propagation.
# States are established by an explicit grammatical subject; an unsupported
# sentence, a competing subject, blank line or new chapter clears the state.
_STATE_POSSESS=re.compile(r'^(?:trái tim|tim|hai gò má|gò má|hàn quang trong mắt|hai chân|hai tay|giọng nói|ý niệm|thân thể|thân hình|tâm thần|nội tâm|khóe miệng|sắc mặt|ánh mắt|đôi mắt|hai mắt|trong lòng|lông mày|mày)\s+(?:của\s+)?',re.I)
_STATE_ACTION=re.compile(r'^'+_MOD+r'(?:một tay|ngón trỏ|chỉ vào|túm lấy|sau đó đẩy|không vui|thu hồi|nuốt nước miếng|lửa giận|trường kiếm gác|hất tay áo|với toàn thân|khoát khoát tay|mấp máy môi|một khắc cũng không thể nhẫn nại|một tay đặt|hung hăng đá|bước lên|ném|trực tiếp vung|bị ép lún|bị[^,]{0,80}dọa giật mình|nặng trĩu|không khỏi nặng trĩu|từ ửng hồng|ửng hồng|đỏ bừng|hư thoát|đang hư thoát|tinh tế lắng nghe|tay phải|tay trái|hai tay|hai chân|trường kiếm|cánh tay|mấp máy môi|khẽ động|thay đổi|biến đổi|sáng rực|tóm lấy|hất lên|dùng sức|đỏ đến mức|ra khỏi|nở nụ cười|không thể không quản|không khỏi|nặng nề|dâng lên|nặng trĩu|ngẩn ra|bật cười|ngẩng|cúi|nghe|lắng nghe|đặt|ném|mang theo|phát ra|chĩa|nhếch|siết chặt|tối sầm lại|có chút thất vọng)\b',re.I)
_STATE_OBJECT=re.compile(r'\b(?:về phía|trước mặt|chỉ vào|ôm eo|ôm|vuốt nhẹ sống mũi|đẩy|túm lấy|khống chế|gác trên cổ|ra hiệu cho|đối với|đối diện|nhìn|liếc|trừng|chĩa về phía|chặn|ngăn|đặt lên vai|đưa cho|đá vào|đá .*? vào|hướng về|nghĩ đến|vào nửa thân thể)\s*[^,;.!?]*$',re.I)
_STATE_BREAK=re.compile(r'\b(?:chương\s+\d+|ở nơi khác|cảnh khác|hồi tưởng|trong mơ|giả sử|giả vờ|nếu|chẳng lẽ|không ngờ|thế nhưng|tuy nhiên|nhưng|khiến|nghe .*? nói)\b|\ufffc',re.I)
_STATE_PRON=re.compile(r'^(?:hắn|nàng(?: ta)?|gã|y|anh ta|cô ta|anh ấy|cô ấy)\s+',re.I)
_STATE_PART=re.compile(r'^(?:tay phải|tay trái|hai tay|hai chân|khóe miệng|sắc mặt|ánh mắt|đôi mắt|hai mắt|trong lòng|nội tâm|tâm thần|thân thể)\s+',re.I)

def _state_names(text,names):
    """Known and open-world name spans, not nearest-name attribution."""
    pat=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(names,key=lambda n:(-len(n),n)))+r')(?!\w)') if names else None
    seen=[]
    if pat:seen.extend((m.start(),m.end(),m[0]) for m in pat.finditer(text))
    for m in re.finditer(r'(?<!\w)[^\W\d_]+',text):
        if not m[0][0].isupper() or any(a<=m.start()<b for a,b,_ in seen):continue
        if (h:=_head(text[m.start():])):
            seen.append((m.start(),m.start()+len(h[0]),h[0]))
    return sorted(seen)


def _state_chain(tail,name,names):
    """Accept only foreground action/body-state clauses; other names must
    be grammatical objects, never new actors. Reject uncertain subordination.
    """
    if _STATE_BREAK.search(tail) or _BLOCK.search(tail) or len(tail)>420:return False
    # An unbound pronoun anywhere in an anchor may be another character.
    if _PRON_ANY.search(tail):return False
    for part in re.split(r'[,，]',tail):
        part=part.strip()
        if not part or head(part) or _OTHER.match(part):return False
        if not (_ACTION.match(part) or _STATE_ACTION.match(part) or _ANCHOR_ACTION.fullmatch(part)):return False
        for a,b,other in _state_names(part,names):
            if other==name:continue
            if not _STATE_OBJECT.search(part[:a]):return False
            if (_ACTION.match(part[b:].strip()) or _STATE_ACTION.match(part[b:].strip()) or re.match(r'\s*(?:cũng|lại|liền|đột nhiên|nói|hỏi|đáp|quát|hét|cười|trả lời|chạy|bước|gật|lắc)\b',part[b:],re.I)):return False
    return True


def _state_anchor(clause,names):
    if '\ufffc' in clause or re.search(r'\b(?:nếu|giả sử|giả vờ|hồi tưởng|trong mơ|tưởng tượng)\b',clause,re.I):return None
    s=_ADJUNCT.sub('',clause.strip())
    # A fronted perception/location is not the subject of the finite main clause.
    front=re.match(r'^(?:thấy|nhìn|nghe vậy|nghe xong|từ trên|tiếng bước chân)\s+[^,，.!?]{1,110}[,，]\s*',s,re.I)
    if front:s=s[front.end():]
    contrast=re.search(r"[,，]\s*(?:nhưng|thế nhưng)\s+",s,re.I)
    if contrast and not re.search(r"\b(?:nếu|giả sử|tưởng tượng|hồi tưởng)\b",s[:contrast.start()],re.I):s=s[contrast.end():]
    if _STATE_BREAK.search(s) or _PRON_ANY.search(s):return None
    poss=_STATE_POSSESS.match(s)
    h=_head(s[poss.end():] if poss else s)
    if not h or h[0] not in names or not h[1]:return None
    # Mere perception of a second person is not enough to resolve a later
    # pronoun ("A nhìn B. Hắn ..." admits both actors).
    if re.match(r'^(?:nhìn|liếc|trừng|nghe|thấy)\b',h[1],re.I) and any(n!=h[0] for _,_,n in _state_names(h[1],names)):return None
    return h[0] if _state_chain(h[1],h[0],names) else None


def _state_terminal(clause,name,names):
    # Normalize only speech-verb manner order internally, never source text.
    p=_STATE_PRON.match(clause)
    if not p:return False
    tail=clause[p.end():]
    tail=re.sub(r'\bnói lớn(?=[:：]$)','lớn tiếng nói',tail,flags=re.I)
    tail=re.sub(r'\bquát lớn(?=[:：]$)','lớn tiếng quát',tail,flags=re.I)
    # The stricter legacy owner parser can still miss an embedded actor in
    # a non-final clause. Check the new clause boundaries before using it.
    for part in tail.split(',')[:-1]:
        for a,b,other in _state_names(part,names):
            if other!=name and (_ACTION.match(part[b:].strip()) or _STATE_ACTION.match(part[b:].strip())):return False
    if owner(name+' '+tail,names)==name:return True
    # A terminal verb with a trailing manner is still an actual speech tag.
    tail=re.sub(r'\bnói (rất chân thành|rất nghiêm túc|rất nhỏ|rất nhẹ)(?=[:：]$)',r'\1 nói',tail,flags=re.I)
    if not tail.endswith((':','：')) or _STATE_BREAK.search(tail) or _BLOCK.search(tail):return False
    parts=[x.strip() for x in tail[:-1].split(',')]
    if not parts or any(not _state_chain(x,name,names) for x in parts[:-1]):return False
    last=parts[-1];tag=_SAY.search(last)
    if not tag:return False
    pre=last[:tag.start()].strip()
    return not pre or bool(_MANNER.fullmatch(pre+' ')) or (not any(n!=name for _,_,n in _state_names(pre,names)) and _state_chain(pre,name,names))


def state_witness(body,base,names):
    """Track an explicitly named actor through consecutive foreground clauses.
    No inference from prior assigned voices, no global name fallback. A blank
    line, intervening unparsed sentence or competing name invalidates state.
    """
    body=body.rstrip();chunks=list(_SPLIT.finditer(body[-1800:]));offset=max(0,len(body)-1800)
    if len(chunks)<2 or not _STATE_PRON.match(chunks[-1][0].strip()) or not body.endswith((':','：')):return None
    # The truncated first chunk is not admissible as an anchor.
    actor=None;start=None;last_end=None;pronoun_family=None
    def family(p):
        return "female" if p.group(0).strip().casefold().startswith(("nàng","cô")) else "male"
    for j,m in enumerate(chunks):
        clause=m[0].strip();a=offset+m.start()+len(m[0])-len(m[0].lstrip());b=offset+m.end()
        if last_end is not None:
            gap=body[last_end:a]
            if re.search(r'\n[ \t\r]*\n|[!?。！？]|\.{2,}',gap):actor=None;start=None
        last_end=b
        if not clause or (offset and j==0):actor=None;start=None;continue
        if j==len(chunks)-1:
            if actor and start is not None and b-start<=850 and (pronoun_family is None or family(_STATE_PRON.match(clause))==pronoun_family) and _state_terminal(clause,actor,names):
                return Witness(actor,base+start,base+b,body[start:b],"state-pronoun")
            return None
        anchor=_state_anchor(clause,names)
        if anchor:actor=anchor;start=a;pronoun_family=None;continue
        if actor:
            p=_STATE_PRON.match(clause)
            # A pronoun or body-part clause can continue an established state.
            if p and _state_chain(clause[p.end():],actor,names):
                current=family(p)
                tail=clause[p.end():]
                # A perception of another named actor leaves the next
                # pronoun ambiguous, even when this clause's object is clear.
                perception=re.match(r'^(?:(?:vừa|liền|khẽ)\s+)?(?:nhìn|liếc|trừng|nghe|thấy)\b',tail,re.I)
                if (pronoun_family is not None and current!=pronoun_family) or (perception and any(n!=actor for _,_,n in _state_names(tail,names))):
                    actor=None;start=None;pronoun_family=None;continue
                pronoun_family=current
                continue
            if _STATE_PART.match(clause) and _state_chain(clause,actor,names):continue
        actor=None;start=None
    return None

# Explicit rank/title preceding an independently corroborated proper name.
# This is not a global alias: the full name must be in this very clause.
_TITLE_PREFIX=re.compile(r'^(?:(?:phó\s+)?tổng quản|(?:đại|nhị|tam|tứ|ngũ) trưởng lão|trưởng lão|quản sự|gia chủ|tộc trưởng|thị vệ|huyền (?:đồ|sư) (?:nhất|nhị|tam|tứ|ngũ|lục|thất|bát|cửu) giai)\s+',re.I)


def finite_witness(body,base,names):
    """Conservative weak proposal for a named finite speech clause that
    the stricter direct-owner recognizer did not accept. Share the state
    grammar, and never convert a mention or unindexed title into an identity.
    """
    text=body.rstrip();chunks=list(_SPLIT.finditer(text[-600:]));off=max(0,len(text)-600)
    if not chunks:return None
    m=chunks[-1];cl=m[0].strip()
    if (off and len(chunks)==1) or not cl.endswith((':','：')) or len(cl)>380 or _STATE_BREAK.search(cl) or _BLOCK.search(cl):return None
    c=_ADJUNCT.sub('',cl);title=_TITLE_PREFIX.match(c)
    if title:c=c[title.end():]
    h=head(c)
    if not h or h[0] not in names:return None
    name,tail=h
    if not _state_terminal('hắn '+tail,name,names):return None
    # In the weak parser too, a newly named subject at a comma is a switch,
    # not evidence for the original speaker. Do not decide nested quotations.
    if any(head(x.strip()) or _OTHER.match(x.strip()) for x in tail.split(',')[1:]):return None
    a=off+m.start()+len(m[0])-len(m[0].lstrip());b=off+m.end()
    return Witness(name,base+a,base+b,text[a:b],'state-finite')
