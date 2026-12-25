"""Revision E: source-only discourse grounding, Unicode identity discovery.

A named referent is not a speaker. Discover a spelling from a finite speech
predicate, corroborate it independently in narration, then bind only clauses
whose grammatical ownership can be checked. No inference from proposed roles.
"""
from collections import Counter
from dataclasses import dataclass
import re
from .story_unified import UNKNOWN, check_cancel, direct_before, direct_after
from .story_structure import row_narrative_evidence, content_type
from .story_memory import SCENE
from .story_scene_memory import _BREAK
from .story_registry import _NON_IDENTITY
from .story_reader_author import _DISCOURSE, _UNREAL

_WORD = re.compile(r"[^\W\d_]+(?:[-'][^\W\d_]+)*",re.UNICODE)
_SPLIT = re.compile(r'[^.!?。！？;；\n\r]+')
_MOD = r'(?:(?:trong lòng|âm thầm|thầm|khẽ|lại|liền|đột nhiên|lập tức|nhẹ giọng|lớn tiếng|trầm giọng|tức giận|phẫn nộ|lạnh lùng|cười lạnh|cười khổ|cười nhạt|cười|gấp gáp|lo lắng|kinh ngạc|nghiêm túc|khinh thường|thản nhiên|vội vàng|chậm rãi|thấp giọng|cao giọng|bất giác|một bên|khó chịu|đắc ý|âm trầm|nóng nảy|kinh hãi|kích động|nhanh chóng|tự trách)\s+){0,5}'
_VERB = r'(?:nói(?: tiếp)?|hỏi|đáp(?: lại)?|quát(?: lớn)?|mắng|hét(?: lên)?|hô(?: lên)?|phân phó|thầm nghĩ(?: trong lòng)?|thầm hỏi|thầm trả lời|tự nhủ|lẩm bẩm(?: nói)?|lầm bầm(?: nói)?|trả lời|tán thưởng|thốt lên|gào thét(?: nói)?|gầm lên|lên tiếng|nhắc nhở|tự trách|cầu xin|cười lớn)'
_SPEAK = re.compile(_MOD+_VERB+r'(?:\s+một tiếng)?',re.I)
_ACTION = re.compile(r'(?:(?:khẽ|lại|liền|lập tức|chậm rãi|nhanh chóng|vội vàng|âm thầm)\s+){0,3}(?:nhíu mày|chau mày|gật đầu|lắc đầu|thở dài|cúi đầu|ngẩng đầu|xoay người|quay người|mỉm cười|cười lạnh|cười khổ|cười nhạt|cười cười|cười lớn|nhe răng|nuốt nước miếng|nuốt một ngụm nước bọt|chắp tay|xua tay|phất tay|siết chặt hai nắm đấm|đứng dậy|ngồi xuống|trợn tròn hai mắt)(?:\s+một tiếng)?',re.I)
_LOOK = re.compile(r'(?:(?:khẽ|lại|liền|lập tức|nhanh chóng|lạnh lùng|chăm chú)\s+){0,3}(?:nhìn|liếc nhìn|trừng mắt nhìn|hướng|chỉ vào)\s+(.+?)(?:\s+một cái)?$',re.I)
_PRON = re.compile(r'^(hắn|nàng|y|gã|cô ta|anh ta|cô ấy|anh ấy|nàng ta)\s+',re.I)
_POSSESS = re.compile(r'^(?:tinh thần|nội tâm|trái tim|ánh mắt|đôi mắt|sắc mặt|thần sắc|khóe miệng|vẻ mặt|hai mắt)\s+(?:của\s+)?',re.I)
_AFFECT = re.compile(r'(?:chấn động|sững sờ|khẽ động|khẽ nhíu lại|run lên|đập thình thịch|nhếch lên|trầm xuống|biến đổi|đỏ bừng|tái nhợt|sáng lên|kinh hãi|kinh ngạc|vui vẻ)',re.I)
_MENTAL = re.compile(r'^(?:trong lòng|nội tâm)\s+(?:(?:âm thầm|không khỏi|lại|đột nhiên|vô cùng)\s+){0,3}(?:mừng thầm|vui vẻ|kinh ngạc|kích động|hưng phấn|tự trách|thầm nghĩ|lo lắng)(?:\s*,\s*'+_MOD+_VERB+r')?$',re.I)
_OTHER = re.compile(r'\b(?:người khác|một người|người kia|đối phương|cô gái|thiếu niên|ông lão|bà lão|đám đông|mọi người|hai người|giọng nói|tiếng nói|trong khi|thế nhưng|tuy nhiên|nhưng|bỗng nhiên|có người|bên cạnh|đằng sau|sau lưng|tưởng tượng|như thể|tựa như)\b',re.I)
_NONPERSON = re.compile(r'^(?:Chương|Người|Thiếu|Cô|Bà|Ông|Tên|Hệ|Công|Kỹ|Thần|Đại|Tiểu|Tốc|Thân|Nội|Lời|Giọng|Tiếng|Không|Chưa|Nhìn|Nghe|Thấy|Nói|Sau|Trước|Khi|Nếu|Đúng|Mặc|Vì|Dù|Tuy|Đến|Đang|Huyền Đồ)\s',re.I)

@dataclass(frozen=True)
class Anchor:
    actor: str
    start: int
    end: int
    rule: str
    objects: tuple[str, ...] = ()


def _head(text):
    """Parse actual Unicode uppercase initials, not the broad À-Ỹ range."""
    from .character_director import _explicit_name
    words=[]; end=0
    for m in _WORD.finditer(text):
        if m.start()!=end and (not words or not text[end:m.start()].isspace()):break
        if not m[0][0].isupper() or len(words)==4:break
        words.append(m[0]);end=m.end()
    if not 2<=len(words)<=4:return None
    name=' '.join(words)
    if _NON_IDENTITY.match(name) or _NONPERSON.match(name) or not _explicit_name(name,{}):return None
    return name,text[end:].strip()


def _named_tag(clause,index,*,discover=False):
    body=_DISCOURSE.sub('',clause.strip()).rstrip(':：').strip()
    if _UNREAL.search(body) or _OTHER.search(body) or '\ufffc' in body:return None
    if index.pattern and (m:=index.pattern.match(body)):
        name,tail=index.name(m),body[m.end():].strip()
    elif discover and (head:=_head(body)):
        name,tail=head
    else:return None
    parts=re.split(r'\s*[,，]\s*',tail)
    if not parts or not _SPEAK.fullmatch(parts[-1]):return None
    for p in parts[:-1]:
        if _ACTION.fullmatch(p):continue
        m=_LOOK.fullmatch(p)
        if m and index.pattern and index.pattern.fullmatch(m[1].strip()) and index.name(index.pattern.fullmatch(m[1].strip()))!=name:continue
        return None
    return name


def _chunks(body):
    return list(_SPLIT.finditer(body))


def _local_tags(rows, i, masked, index, *, discover=False):
    """A post tag must be on the same physical line and end before next quote."""
    out=[]
    if i-1 in masked:
        body=masked[i-1].rstrip(); chunks=_chunks(body)
        if chunks:
            m=chunks[-1];clause=m[0].strip()
            if clause.endswith((':','：')) and not SCENE.search(clause):
                if name:=_named_tag(clause,index,discover=discover):out.append(Anchor(name,rows[i-1].start+m.start(),rows[i-1].start+m.end(),'named-before'))
    if i+1 in masked:
        body=masked[i+1]
        if not body.startswith(('\n','\r')):
            m=re.match(r'[ \t,，—–-]*([^.!?。！？;；\n\r:：]{1,350})[.!?。！？]',body)
            if m and (name:=_named_tag(m[1],index,discover=discover)):out.append(Anchor(name,rows[i+1].start+m.start(1),rows[i+1].start+m.end(1),'named-after'))
    return out


def _expand_index(rows, index, masked, cancel):
    from copy import copy
    discovered=Counter()
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(r) not in ('dialogue','thought'):continue
        for a in _local_tags(rows,i,masked,index,discover=True):
            if a.actor.casefold() not in index.names:discovered[a.actor]+=1
    # Another occurrence in unquoted narration corroborates identity spelling,
    # not presence or the ownership of any other quotation.
    if not discovered:return index,{}
    pat=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(discovered,key=lambda n:(-len(n),n)))+r')(?!\w)')
    occurrences=Counter(m[0] for body in masked.values() for m in pat.finditer(body))
    additions={n.casefold():n for n in discovered if occurrences[n]>=2}
    if not additions:return index,{}
    index=copy(index);index.names={**index.names,**additions}
    index.pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(index.names,key=lambda n:(-len(n),n)))+r')(?!\w)',re.I)
    return index,additions


def _pronoun_anchor(body,index,base):
    """Bound an omitted/explicit pronoun subject to independent nearby syntax.
    No quote boundaries or paragraph transitions crossed. Reject every
    unparsed intervening clause, other actor or hypothetical event.
    """
    if not index.pattern:return None
    tail=body.rstrip().rsplit('\n',1)[-1]; offset=base+len(body.rstrip())-len(tail)
    if SCENE.search(tail) or _BREAK.search(tail):return None
    chunks=_chunks(tail)
    if len(chunks)<2:return None
    last=chunks[-1];clause=last[0].strip()
    if not clause.endswith((':','：')) or _UNREAL.search(clause) or _OTHER.search(clause):return None
    pron=_PRON.match(clause); pred=clause[pron.end():] if pron else clause
    if pron:
        if not _SPEAK.fullmatch(pred.rstrip(':：').strip()):return None
    elif not _MENTAL.fullmatch(pred.rstrip(':：').strip()):return None
    for prior in reversed(chunks[max(0,len(chunks)-4):-1]):
        p=prior[0].strip()
        if _UNREAL.search(p) or _OTHER.search(p) or '\ufffc' in p:return None
        possess=_POSSESS.match(p); head=possess.end() if possess else 0
        m=index.pattern.match(p,head)
        if m:
            name=index.name(m); rest=p[m.end():].strip()
            if index.mentions(p)!={name}:return None
            if not ((_AFFECT.fullmatch(rest) if possess else _ACTION.fullmatch(rest))):return None
            return Anchor(name,offset+prior.start(),offset+last.end(),'focal-pronoun' if pron else 'focal-implicit')
        # Only a same-pronoun closed action can intervene. No silent guessing
        # across a change of gender form or an unknown grammatical subject.
        ppron=_PRON.match(p)
        if not pron or not ppron or ppron[1].casefold()!=pron[1].casefold() or not _ACTION.fullmatch(p[ppron.end():].strip()):return None
    return None


def evidence(rows,index,cancel=None,*,masked=None):
    if masked is None:
        masked={}
        for i,r in enumerate(rows):
            check_cancel(cancel,i)
            if r.kind=='narration':masked[i]=row_narrative_evidence(r)
    index,additions=_expand_index(rows,index,masked,cancel)
    from .story_semantic_frames import collect as collect_frames
    frames=collect_frames(rows,index,masked,cancel)
    from .story_world_identity import collect as collect_links
    links=collect_links(rows,index,masked,cancel)
    facts={}
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(r) not in ('dialogue','thought'):continue
        anchors=_local_tags(rows,i,masked,index)
        anchors.extend(Anchor(f.actor,f.start,f.end,f.rule,f.objects) for f in frames.get(i,()))
        for link in links.get(i,()):
            anchors.append(Anchor(link.actor,link.start,link.end,link.rule,link.objects))
            if link.intro_start>=0:anchors.append(Anchor(link.actor,link.intro_start,link.intro_end,"world-identity-intro"))
            for edge in link.alias_edges:anchors.append(Anchor(link.actor,edge.start,edge.end,"world-identity-rename"))
        before=masked.get(i-1,'')
        if before and (a:=_pronoun_anchor(before,index,rows[i-1].start)):anchors.append(a)
        if anchors:facts[i]=anchors
    return index,additions,facts


def resolve(rows,index,cancel=None):
    index,additions,facts=evidence(rows,index,cancel)
    proposals={}; audit=[]; corrections=[]
    from .story_clause import before_roles,post_roles
    for i,anchors in facts.items():
        r=rows[i]
        pending=r.speaker==UNKNOWN and r.method=='unknown' and r.review=='pending'
        # A previous heuristic proposal is not immutable. Only revise a narrow
        # class of unconfirmed focus/continuation labels, with a complete named
        # speech tag; never revise a manual, imported or explicitly locked role.
        revisable=(r.review=='suggested' and r.speaker!=UNKNOWN and r.method in {
            'context-subject-tag','context-continuation','context-quote-run',
            'context-memory-reaction','context-narrative-bridge','context-confirmed-run'})
        if not pending and not revisable:continue
        before=row_narrative_evidence(rows[i-1]) if i else ''
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) else ''
        candidates={a.actor for a in anchors}
        # Independently check existing grammar for incompatible local ownership.
        candidates.update(x[0] for x in (direct_before(before,index),direct_after(after,index)) if x)
        left=before_roles(before,index)
        right=post_roles(after,index) if after and not after.startswith(('\n','\r')) else None
        candidates.update(x.speaker for x in (left,right) if x)
        if len(candidates)!=1:continue
        actor=next(iter(candidates))
        # A direct vocative to the proposed speaker is contradictory, not proof
        # that the named person owns the utterance.
        utterance=r.text.strip('“”「」『』«»" \t\r\n')
        if re.match(r'^'+re.escape(actor)+r'(?:\s+(?:ơi|à|hả))?\s*[,，]',utterance,re.I):continue
        if revisable:
            if actor==r.speaker or not any(a.rule in ('named-before','named-after') for a in anchors):continue
            corrections.append(dict(row=i,start=r.start,end=r.end,previous=r.speaker,previous_method=r.method,speaker=actor,anchors=[a.__dict__ for a in anchors]))
        else:audit.append(dict(row=i,start=r.start,end=r.end,speaker=actor,anchors=[a.__dict__ for a in anchors]))
        proposals[i]=actor
    for i,actor in proposals.items():
        rows[i].speaker,rows[i].method,rows[i].review=actor,'context-discourse-grounded','suggested'
    return {'additions':additions,'proposals':audit,'corrections':corrections}
