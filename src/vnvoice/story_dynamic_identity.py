"""Scoped anonymous identities. Never equate a title with a global character.
Direct speech evidence only; no guessed alias or gender mapping.
"""
from dataclasses import dataclass
import re
import hashlib
from .story_unified import UNKNOWN, check_cancel
from .story_structure import content_type, row_narrative_evidence
from .story_memory import SCENE

_DESC = r'(?:cô gái(?: áo trắng| yếm trắng| áo xanh| áo đỏ)?|thiếu niên tuấn lãng|thiếu nữ(?: tuyệt mỹ| tuyệt sắc| xinh đẹp)?|nữ tử(?: tuyệt sắc)?|tiên nữ|nha hoàn|tiểu nha đầu|người phụ nữ(?: xinh đẹp)?|cô phục vụ|ông lão|lão giả|nam tử|thiếu niên|người đàn ông)'
_SPEAK = r'(?:(?:khẽ|lạnh nhạt|thản nhiên|vội vàng|liền|lại|nhẹ nhàng|lo lắng|tức giận|nhẹ giọng|lạnh lùng|gấp gáp|kinh hãi)\s+){0,3}(?:mở lời|lên tiếng|cất lời|nói|hỏi|đáp|trả lời|quát|hét|nhắc nhở|lẩm bẩm|thầm nghĩ|thầm hỏi|thầm trả lời)'
_TAG = re.compile(rf'^(?P<desc>{_DESC})(?:\s+(?:kia|này|đối diện))?\s+{_SPEAK}$',re.I)
_VOICE = re.compile(rf'^giọng nói của (?P<desc>{_DESC})(?:\s+(?:kia|này))?\s+(?:trong trẻo như ngọc|trong trẻo dễ nghe|run rẩy|lạnh lùng)$',re.I)
_TRAILING = re.compile(r'[,，]\s*ngữ khí (?:vẫn )?(?:khá )?(?:bình tĩnh|lạnh nhạt|lạnh lùng|run rẩy)$',re.I)
_CHAIN = re.compile(rf'^(?P<desc>{_DESC})(?:\s+(?:kia|này))?\s+(?:khẽ nhíu mày|khẽ thở dài|lắc đầu|gật đầu),\s*(?:dường như đang suy tư,\s*)?(?:trầm ngâm |nhẹ giọng )?{_SPEAK}$',re.I)
_HEAD = re.compile(rf"^(?P<desc>{_DESC})(?:\s+(?:kia|này|đối diện))?(?=\s|$)",re.I)
_BREAK = re.compile(r'(?m)^\s*(?:…+|\.{3,}|\*{3,}|-{3,})\s*$')

@dataclass(frozen=True)
class AnonymousEvidence:
    row: int
    label: str
    anchor: int
    direction: str
    evidence_row: int = -1
    quote: str = ""


def is_provisional(name):
    return isinstance(name,str) and "[chưa rõ tên @" in name.casefold()

def inspect_identities(rows,index,cancel=None):
    """Each independent descriptor anchor has its own stable source-offset ID.
    No merging even within a scene until positive identity evidence exists.
    """
    scope=hashlib.sha256("".join(r.text for r in rows).encode("utf-8")).hexdigest()[:12]
    from .character_director import _speaker_from_context, _post_speaker, _fiction_evidence
    from .story_semantic_frames import parse_predicates
    found=[]
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(r) not in ('dialogue','thought'):continue
        hits=[]
        for direction,j in [('before',i-1),('after',i+1)]:
            if not 0<=j<len(rows) or rows[j].kind!='narration':continue
            p=rows[j]; body=row_narrative_evidence(p)
            if direction=='before':
                line=body.rstrip().rsplit('\n',1)[-1].strip()
                m=re.search(r'([^.!?。！？;；:：]+)[:：]$',line)
            else:
                if re.match(r'^\s*\n\s*\n',body):continue
                line=body.lstrip(' \t\r\n').split('\n',1)[0]
                m=re.match(r'([^.!?。！？;；:：]+)[.。]',line)
            if not m:continue
            clause=m[1].strip()
            if SCENE.search(clause) or _BREAK.search(clause):continue
            tag=_TAG.fullmatch(clause) or _CHAIN.fullmatch(clause)
            if not tag and direction=='after':
                tag=_TAG.fullmatch(_TRAILING.sub('',clause)) or _VOICE.fullmatch(clause)
            # A named object is not a named speaker. The shared grammar must
            # consume the entire descriptor-headed finite action/speech frame.
            if tag and index.mentions(clause):tag=None
            if not tag:
                head=_HEAD.match(clause)
                if head and parse_predicates(clause[head.end():],index,head['desc']):tag=head
            if tag and direction=='after' and body.lstrip(' \t').startswith(('\n','\r')) and not _VOICE.fullmatch(clause):continue
            if tag:
                anchor=p.start+ (body.rfind(clause) if direction=='before' else body.find(clause))
                desc=tag['desc'].capitalize()
                hits.append(AnonymousEvidence(i,f'{desc} [chưa rõ tên @{scope}:{anchor}]',anchor,direction,j,clause))
        if len(hits)==1:
            # A named tag on the other side may be a single-occurrence name
            # absent from the independent document index. Check raw grammar too.
            left=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
            right=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
            known=index.names
            if _speaker_from_context(left,known) or _post_speaker(right,known,followed_by_dialogue=i+2<len(rows) and rows[i+2].kind=='dialogue'):continue
            (fl,_),(fr,_)=_fiction_evidence(left,right,known,i+2<len(rows) and rows[i+2].kind=='dialogue')
            if fl or fr:continue
            found.append(hits[0])
    return tuple(found)


def enrich_dynamic(rows,index,cancel=None,*,experimental=False):
    evidence=inspect_identities(rows,index,cancel)
    if experimental:
        for e in evidence:
            r=rows[e.row]
            if r.speaker==UNKNOWN and r.method=='unknown' and r.review!='confirmed':
                r.speaker,r.method,r.review=e.label,'context-anonymous-direct','suggested'
    return evidence

# Open descriptor heads use the same finite-predicate parser as named actors.
# Keep the legacy _DESC grammar unchanged: it is also used by the explicit
# rename/identity graph. These extra descriptors are NOT global aliases.
_OPEN_DESC = r'(?:cô gái(?: áo (?:trắng|đen|xanh|đỏ|vàng|tím)| yếm trắng)?|nam tử đưa tin|'+_DESC[3:-1]+r')'
_OPEN_HEAD = re.compile(r'^(?:(?:chỉ thấy|một mình)\s+)?(?:một\s+)?(?P<desc>'+_OPEN_DESC+r')(?:\s+(?:này|kia|đối diện|đó))?(?=\s|$)',re.I)
_OPEN_ACTION = re.compile(r'^(?:giậm|dậm|hừ hừ|hai tay|hai gò má|trường kiếm|mu bàn tay|ôm quyền|từng bước|đầu đầy mồ hôi|dáng vẻ bình dân|bị dọa|cúi đầu nhận lỗi|thần sắc|mi tâm|sắc mặt|thở dài|trầm tư|nói|thầm kêu|báo tin)\b',re.I)
_OPEN_POSSESS = re.compile(r'^(?:thần sắc|sắc mặt|vẻ mặt|ánh mắt|giọng nói|hai gò má|mi tâm|trong lòng)\s+(?:của\s+)?',re.I)
_OPEN_SCAN = re.compile(r'(?<!\w)'+_OPEN_DESC+r'(?!\w)',re.I)
_OPEN_VETO = re.compile(r'\b(?:nghe|thấy|nhìn thấy|nhìn|liếc|trừng)\s+(?:[^,，]{0,80}\s+)?(?:nói|hỏi|đáp|quát|hét|trả lời)\s*[:：]$',re.I)


def _descriptor_owner(clause,index):
    from .story_source_ownership import owner,head,_ADJUNCT,_ACTION,_STATE_ACTION,_state_names
    def desc_head(part):
        part=_ADJUNCT.sub('',part.strip());pos=_OPEN_POSSESS.match(part)
        if pos:part=part[pos.end():]
        m=_OPEN_HEAD.match(part)
        if m and part[m.end():].strip():return m['desc'].casefold(),part[m.end():].strip()
        return head(part)
    # Resolve a descriptor only as a finite grammatical subject. In particular
    # an unpunctuated "cô gái nhìn A nói" is still ambiguous, even when A
    # is not yet part of the registry. Never substitute a fake proper name.
    names=set(index.names.values())|{n for _,_,n in _state_names(clause,set(index.names.values()))}
    descriptors={m['desc'].casefold() for p in clause.split(',') if (m:=_OPEN_HEAD.match(_OPEN_POSSESS.sub('',_ADJUNCT.sub('',p.strip()))))}
    if len(descriptors)!=1:return None
    desc=next(iter(descriptors))
    if _OPEN_VETO.search(clause):return None
    # New actor in a later comma clause or nested speech remains disallowed.
    if any(_OPEN_HEAD.match(_ADJUNCT.sub('',p.strip())) for p in clause.split(',')[1:] if not desc_head(p) or desc_head(p)[0]!=desc):return None
    result=owner(clause,names|{desc},head_fn=desc_head,action_fn=lambda p:_ACTION.match(p) or _STATE_ACTION.match(p) or _OPEN_ACTION.match(p))
    return desc if result==desc else None


def inspect_source_descriptors(rows,index,cancel=None):
    """Additional source-only local descriptor anchors, never cross-scene merges.

    Use only direct finite clauses before a quote. Legacy postposed tags are
    handled separately by inspect_identities. Return exact source citations.
    """
    from .story_source_ownership import _SPLIT,owner
    from .story_unified import direct_before,direct_after
    from .story_clause import before_roles,post_roles
    scope=hashlib.sha256(''.join(r.text for r in rows).encode()).hexdigest()[:12]
    found=[]
    for i,r in enumerate(rows):
        check_cancel(cancel,i)
        if i==0 or content_type(r) not in ('dialogue','thought') or rows[i-1].kind!='narration':continue
        p=rows[i-1];body=row_narrative_evidence(p).rstrip()
        if not body.endswith((':','：')):continue
        matches=list(_SPLIT.finditer(body[-600:]));off=max(0,len(body)-600)
        if not matches or off and len(matches)==1:continue
        m=matches[-1];clause=m[0].strip()
        if SCENE.search(clause) or _BREAK.search(clause) or '\ufffc' in clause:continue
        if not _OPEN_SCAN.search(clause):continue
        desc=_descriptor_owner(clause,index)
        if not desc:continue
        # Independently named tag on either side is competing evidence. A
        # postposed tag on the next physical line is not attached to this quote.
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) else ''
        if direct_before(clause,index) or before_roles(clause,index):
            continue
        if after and not re.match(r'^[ \t]*[\r\n]',after):
            if direct_after(after,index) or post_roles(after,index):continue
            q=re.match(r'^[ \t,，—–-]*([^.!?。！？;；:：\r\n]{1,380})[.!?。！？;；]',after)
            if q and (owner(q[1]+':') or _descriptor_owner(q[1]+':',index)):continue
        # Exact lexical occurrence provides a stable per-anchor ID. Preserve
        # the original clause (without colon) for the existing AI validator.
        a=off+m.start()+len(m[0])-len(m[0].lstrip());quote=clause[:-1].rstrip()
        hit=re.search(r'(?<!\w)'+re.escape(desc)+r'(?!\w)',quote,re.I)
        if not hit or len(list(re.finditer(r'(?<!\w)'+re.escape(desc)+r'(?!\w)',quote,re.I)))!=1:continue
        anchor=p.start+a+hit.start()
        found.append(AnonymousEvidence(i,f'{desc.capitalize()} [chưa rõ tên @{scope}:{anchor}]',anchor,'before',i-1,quote))
    return tuple(found)


def source_descriptor_evidence(rows,index,cancel=None):
    """Legacy and new direct evidence; legacy ID takes precedence."""
    legacy={e.row:e for e in inspect_identities(rows,index,cancel)}
    from .story_source_ownership import _SPLIT
    # A previously unseen finite descriptor on the left can oppose a legacy
    # postposed tag. Do not let the older extractor win by omission.
    for i,e in tuple(legacy.items()):
        if e.direction!='after' or not i or rows[i-1].kind!='narration':continue
        body=row_narrative_evidence(rows[i-1]).rstrip()
        if not body.endswith((':','：')) or not _OPEN_SCAN.search(body[-380:]):continue
        chunks=list(_SPLIT.finditer(body[-380:]))
        if chunks and _descriptor_owner(chunks[-1][0].strip(),index):legacy.pop(i)
    for e in inspect_source_descriptors(rows,index,cancel):legacy.setdefault(e.row,e)
    return tuple(legacy[i] for i in sorted(legacy))


def resolve_source_descriptors(rows,index,cancel=None):
    """Suggest named roles only for explicit local identity paths. Otherwise
    expose a local provisional identity, never a globally merged character.
    Existing roles, user decisions and unresolved conflicts are untouched.
    """
    from .story_identity_graph import IdentityGraph
    evidence=source_descriptor_evidence(rows,index,cancel)
    graph=IdentityGraph(rows,index,cancel,retrieval=False)
    found={}
    for e in evidence:
        r=rows[e.row]
        if r.speaker!=UNKNOWN or r.method!='unknown' or r.review!='pending':continue
        desc=e.label.split(' [chưa rõ tên @',1)[0].casefold()
        # Title-cased or all-uppercase generic tokens can be headings or
        # proper-name placeholders, not ordinary narrator descriptions.
        literal=re.search(r'(?<!\w)'+re.escape(desc)+r'(?!\w)',e.quote,re.I)
        if not literal or literal[0][1:]!=literal[0][1:].lower():continue
        paths=graph.paths(desc,e.anchor)
        named={n for n,_ in paths}
        if len(named)>1:continue
        if len(named)==1:
            name=next(iter(named))
            if re.match(r'^'+re.escape(name)+r'(?:\s+(?:ơi|à|hả))?\s*[,，]',r.text.strip('“”「」『』«»" \r\n\t'),re.I):continue
            r.speaker,r.method,r.review=name,'context-source-descriptor-name','suggested'
        else:
            r.speaker,r.method,r.review=e.label,'context-anonymous-direct','suggested'
        found[e.row]=e
    return found
