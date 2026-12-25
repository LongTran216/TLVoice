"""Hybrid novel dialogue attribution with lossless source spans and SQLite projects.

Rules are intentionally conservative: uncertain speech remains unassigned.
Optional OpenAI-compatible chat completion endpoint can resolve only unknown segments.
"""
from __future__ import annotations
import json, os, re, sqlite3, hashlib, time, random
from urllib.error import HTTPError
from pathlib import Path
from dataclasses import dataclass, asdict
from urllib.request import Request
from .secure_http import urlopen

QUOTES = {'“':'”','「':'」','『':'』','«':'»','"':'"'}
SPEECH = re.compile(r'([\wÀ-ỹ][\wÀ-ỹ .-]{0,65}?)\s*(?:khẽ |trầm giọng |lớn tiếng )?(?:nói|hỏi|đáp|quát|hét|thốt lên|cất tiếng|lên tiếng|trả lời|thì thầm)\s*[:：,，]?\s*$', re.I)
POST_SPEECH = re.compile(r'^\s*[,，]?\s*(?:[—–-]\s*)?([\wÀ-ỹ][\wÀ-ỹ .-]{0,65}?)\s*(?:nói|hỏi|đáp|quát|hét|thì thầm|trả lời)\b', re.I)

@dataclass
class Segment:
    start: int
    end: int
    text: str
    kind: str
    speaker: str = 'Chưa xác định'
    method: str = 'offline'
    review: str = 'pending'
    subtype: str = ''  # Independent of attribution method and review state.


# Reject common verbs/adverbs accidentally captured as character names.
INVALID_NAME_WORDS = {'một','những','các','chúng','trong','như','lời','cô','anh','hắn','nàng','đúng','để','với','là','mà','của','một dị năng giả','vội vàng','hờ hững','đột nhiên','lập tức','khẽ','bỗng','ngay','liền',
 'trầm giọng','cười','khóc','nói','hỏi','đáp','quát','hét','đứng','ngồi','quay','nhìn',
 'bước','chạy','nghe','thấy','rồi','mới','vừa','lại','cũng','đã','đang'}
# Conservative offline extraction: reject generic noun phrases and clauses.
GENERIC_PHRASES = ('một ', 'những ', 'các ', 'đúng như ', 'một trong ', 'tất cả ',
                   'bất kỳ ', 'có thể ', 'không ', 'đã ', 'đang ', 'cũng ',
                   'vừa ', 'bọn ', 'đám ', 'chúng ', 'người nào ', 'ai đó ')
GENERIC_TERMS = {'người', 'cô', 'anh', 'hắn', 'nàng', 'ta', 'tôi', 'bạn', 'chúng',
                 'mọi người', 'một dị năng giả', 'một trong số chúng', 'đúng như lời cô'}

def plausible_name(name: str) -> bool:
    name = name.strip(' ,.:;\n\t').casefold()
    words = name.split()
    if not words or len(words)>5 or len(name)>65 or name in GENERIC_TERMS:
        return False
    if name.startswith(GENERIC_PHRASES):
        return False
    if any(word in INVALID_NAME_WORDS for word in words):
        return False
    if any(phrase in name for phrase in ('hờ hững','vội vàng','trầm giọng','lớn tiếng')):
        return False
    return True


# Local evidence only: a speech/action clause must end at the quotation boundary.
_VERB = r'(?:trả lời|thốt lên|cất tiếng|lên tiếng|thì thầm|nói|hỏi|đáp|quát|hét)'
_MANNER = r'(?:khẽ|trầm giọng|lớn tiếng|lạnh lùng|lạnh nhạt|sợ hãi|giận dữ|tức giận|vui vẻ|buồn bã|hoảng sợ|mỉm cười|cười|hờ hững|nhàn nhạt|chậm rãi|bình tĩnh|nhẹ giọng|lạnh giọng|hạ giọng|gằn giọng|bật cười|thản nhiên)'
_PRE = re.compile(r'(?P<subject>[^.!?。！？\n:：“”「」]{1,100}?)\s+(?:(?:'+_MANNER+r')\s+)*'+_VERB+r'(?:\s+lên)?\s*[:：,，]?\s*$', re.I)
_PRE_ADDRESS = re.compile(r'(?P<subject>[^.!?。！？\n:：“”「」]{1,80}?)\s+(?:(?:'+_MANNER+r')\s+)*(?:nói với|hỏi|quát|hét với|thì thầm với|đáp lời)\s+(?P<recipient>[^.!?。！？\n:：“”「」]{1,65})\s*[:：]$',re.I)
# A postposed tag must be on the same line, and must not introduce a new quote.
_POST = re.compile(r'^[ \t]*[,，]?[ \t]*(?:[—–-][ \t]*)?(?P<subject>[^.!?。！？\r\n:：“”「」]{1,80}?)[ \t]+(?:(?:'+_MANNER+r')[ \t]+)*(?P<verb>'+_VERB+r')\b(?:[ \t]+lên)?', re.I)
_ACTION_VERB = r'(?:lắc đầu|gật đầu|mỉm cười|nhíu mày|thở dài|cười nhẹ|đứng dậy|ngẩng đầu|quay lại)'
_ACTION = re.compile(r'(?P<subject>[^.!?。！？\n:：“”「」]{1,80}?)\s+'+_ACTION_VERB+r'\s*[.:：]\s*$', re.I)
_ACTION_PRONOUN = re.compile(r'(?P<subject>[^.!?。！？\n:：“”「」,，]{1,80}?)\s+'+_ACTION_VERB+r'\s*[,，.][ \t]*(?:hắn|nàng|cô ấy|anh ấy|y|cậu ấy|ông ấy|bà ấy|cô|anh)\s+(?:(?:'+_MANNER+r')\s+)*'+_VERB+r'(?:\s+lên)?\s*[:：,，]?\s*$', re.I)
_DISCOURSE = re.compile(r'^(?:sau đó|tiếp đó|lúc này|bấy giờ|nghe vậy|thấy vậy|nói xong|ngay lúc ấy|một lúc sau)\s*[,，]\s*', re.I)
_DASH = re.compile(r'(?m)^[ \t]*(?:[—–][ \t]*|-[ \t]+)[^\r\n]+')
_DASH_TAG = re.compile(r'[ \t]+[—–][ \t]*[^\r\n]+$')


def _explicit_name(subject, known):
    # Do not take the last capitalized word of a narrative clause as a name.
    subject = subject.strip(' ,.:;\n\t—–-')
    # Bare personal pronouns are not character identities, even if capitalized.
    if subject.casefold() in GENERIC_TERMS or subject.casefold() in {'y','nó','họ','mình','chúng ta','chúng tôi','cô ấy','anh ấy','cậu ấy','ông ấy','bà ấy','ngươi','các ngươi'}:
        return None
    if subject.casefold() in known:
        return known[subject.casefold()]
    if not plausible_name(subject) or subject.casefold() in {'người đàn ông','người phụ nữ','người lạ','người kia','người này','ông lão','bà lão','lão nhân','thanh niên','thiếu nữ','cô gái','đứa trẻ','trưởng lão','giọng nói','hệ thống','người kể chuyện'}:
        return None
    words = subject.split()
    if not all(w and w[0].isupper() and all(c.isalpha() or c in "-'" for c in w) for w in words):
        return None
    return subject


# Bounded grammar for translated fiction: only recognized same-subject modifiers.
# Do not extract a name from arbitrary prose or from an object of an action.
_FICTION_ACTION = r'(?:cười lạnh|cười khổ|cười nhạt|cười gằn|cười lớn|cười ha hả|hừ lạnh|hừ nhẹ|thở dài|lắc đầu|gật đầu|nhíu mày|mỉm cười|bật cười|ngẩng đầu|khẽ cười)'
_FICTION_MANNER = r'(?:khinh thường|mỉa mai|châm chọc|giễu cợt|bất mãn|nghi hoặc|ngạc nhiên|bất đắc dĩ|nghiêm túc|đắc ý|âm trầm|lạnh lùng|hờ hững|thản nhiên|khẽ|chậm rãi|trầm giọng|nhẹ giọng|lạnh nhạt)'
_THOUGHT = r'(?:thầm nghĩ|nghĩ thầm|tự nhủ|tự hỏi|nghĩ bụng|nghĩ trong lòng|thầm nhủ)'
_MODIFIER = rf'(?:{_FICTION_ACTION}(?:[ \t]+(?:một tiếng|một cái))?|{_FICTION_MANNER}|trong lòng|trong bụng|âm thầm)'
_FICTION_TAG = re.compile(rf'(?P<subject>[^.!?。！？\r\n:：“”「」,，;；]{{1,65}}?)[ \t]+(?P<modifiers>(?:{_MODIFIER}[ \t]*(?:[,，][ \t]*|[ \t]+)){{0,5}})(?P<verb>{_THOUGHT}|{_VERB})(?:[ \t]+lên)?', re.I)


def _fiction_evidence(before, after, known, followed_by_dialogue):
    """Return independent left/right candidates and type, with bounded local grammar."""
    clause = re.split(r'[.!?。！？\n;；]', before.strip())[-1].strip()
    clause = _DISCOURSE.sub('', clause)
    left = _FICTION_TAG.fullmatch(clause.rstrip(' :：,，'))
    # Blank lines are layout, not an intervening narrative event. Explicit tags
    # must end before another quotation; a colon introduces the next quotation.
    right = _FICTION_TAG.match(after.lstrip(' \t\r\n,，—–-'))
    def candidate(m):
        if not m: return (None, None)
        name = _explicit_name(m.group('subject'), known)
        if not name: return (None, None)
        thought = bool(re.fullmatch(_THOUGHT,m.group('verb'),re.I))
        if not thought and re.search(r'\b(?:trong lòng|trong bụng)\b',m.group('modifiers'),re.I):
            return (None,None)
        return name, 'context-thought' if thought else 'context-compound'
    l = candidate(left)
    if right:
        rest = after.lstrip(' \t\r\n,，—–-')[right.end():]
        if not (re.match(r'[ \t]*[.!?。！？;；]',rest) or (not rest.strip() and not followed_by_dialogue)):
            right = None
    r = candidate(right)
    return l,r


def _valid_recipient(value,known):
    value=value.strip()
    return bool(_explicit_name(value,known) or value.casefold() in GENERIC_TERMS or value.casefold() in {'y','nó','họ','ngươi','các ngươi','cô ấy','anh ấy','cậu ấy','ông ấy','bà ấy','mọi người','hai người'})


def _post_speaker(after,known,followed_by_dialogue=False):
    match=_POST.match(after)
    if not match:return None
    rest=after[match.end():]
    # No sentence boundary before another quotation means the tag likely introduces it.
    if not rest.strip():
        return None if followed_by_dialogue else _explicit_name(match.group('subject'),known)
    if re.match(r'[ \t]*[.!?。！？,，;；]',rest):
        return _explicit_name(match.group('subject'),known)
    # Explicit speech recipient or manner, followed by a sentence boundary.
    suffix=re.match(r'[ \t]+([^.!?。！？,，;；:\r\n]{1,70})[.!?。！？,，;；]',rest)
    if not suffix:return None
    phrase=suffix.group(1).strip()
    if re.fullmatch(_MANNER,phrase,re.I) or phrase.casefold() in {'khẽ','nhỏ','lớn'}:
        return _explicit_name(match.group('subject'),known)
    if phrase.casefold().startswith('với '): phrase=phrase[4:]
    elif match.group('verb').casefold() not in {'hỏi','quát','đáp'}:return None
    if _valid_recipient(phrase,known):return _explicit_name(match.group('subject'),known)
    return None


def _speaker_from_context(context: str, known=None) -> str | None:
    known = known or {}
    # Use nearest clause, not arbitrary text before the speech verb.
    clause = re.split(r'[.!?。！？\n;；]', context[-150:].strip())[-1].strip()
    clause = _DISCOURSE.sub('',clause)
    match = _PRE.fullmatch(clause)
    if match:return _explicit_name(match.group('subject'),known)
    addressed=_PRE_ADDRESS.fullmatch(clause)
    if addressed and _valid_recipient(addressed.group('recipient'),known):
        return _explicit_name(addressed.group('subject'),known)
    return None


# Second pass: only bounded, independently anchored dialogue evidence. Never
# bootstrap from inferred turns; never override a conflict or a confirmed label.
_CONTINUATION = re.compile(r'\s*(?:hắn|nàng|y|cô ấy|anh ấy|cậu ấy|ông ấy|bà ấy)\s+(?:lại nói|nói tiếp|tiếp tục nói|tiếp lời)\s*[:：]\s*', re.I)
_REPLY_MARKER = re.compile(r'[ \t\r\n]*(?:hắn|nàng|y|cô ấy|anh ấy|cậu ấy|ông ấy|bà ấy)[ \t]+(?:đáp|trả lời|đáp lời)[ \t]*[:：][ \t]*', re.I)
_SCENE_BREAK = re.compile(r'\n[ \t\r]*\n|(?:^|\n)[ \t]*(?:\*{3,}|-{3,}|#{2,})[ \t]*(?:\n|$)')

_DIRECT_QUESTION = re.compile(r'(?P<subject>[^.!?。！？\n:：“”「」]{1,65}?)\s+hỏi\s+(?P<recipient>[^.!?。！？\n:：“”「」]{1,65})\s*[:：]\s*', re.I)

def _contextual_pass(text, rows, known, aliases, cancel=None, tick=None):
    # Freeze first-pass evidence; an inferred label cannot propagate down a chain.
    anchors = [(i, r.speaker, r.method) for i,r in enumerate(rows) if r.kind == 'dialogue']
    explicit = {'rule', 'context-compound'}
    for j,(i, speaker, method) in enumerate(anchors):
        if j % 128 == 0:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã dừng phân tích truyện')
            if tick: tick(rows[i].start)
        if method != 'unknown' or speaker != 'Chưa xác định' or j == 0:
            continue
        prev_i, prev_name, prev_method = anchors[j-1]
        previous, current = rows[prev_i], rows[i]
        if prev_method not in explicit or prev_name == 'Chưa xác định':
            continue
        if current.start - previous.end > 180:
            continue
        gap = text[previous.end:current.start]
        if _SCENE_BREAK.search(gap): continue
        if _CONTINUATION.fullmatch(gap) and not re.search(r'\n[ \t\r]*\n', gap) and not previous.text.rstrip('”」』»" \t').endswith(('?', '？')):
            current.speaker, current.method, current.review = prev_name, 'context-continuation', 'suggested'
            continue
        # An addressed question, a bare reply, and a subsequent explicit turn
        # by the questioner. The recipient must be a named, distinct character.
        if j+1 >= len(anchors) or (gap.strip() and not _REPLY_MARKER.fullmatch(gap)) or _SCENE_BREAK.search(gap) or not previous.text.rstrip('”」』»" \t').endswith(('?', '？')):
            continue
        next_i, next_name, next_method = anchors[j+1]
        if next_method not in explicit or next_name != prev_name:
            continue
        prior_end = rows[anchors[j-2][0]].end if j>=2 else 0
        lead = text[max(prior_end,previous.start-150):previous.start].strip()
        clause = re.split(r'[.!?。！？\n;；]',lead)[-1].strip()
        match = _DIRECT_QUESTION.fullmatch(_DISCOURSE.sub('',clause))
        if not match: continue
        questioner = _explicit_name(match.group('subject'),known)
        recipient = _explicit_name(match.group('recipient'),known)
        questioner,recipient = aliases.get(questioner,questioner),aliases.get(recipient,recipient)
        if questioner != prev_name or not recipient or recipient == prev_name:
            continue
        tail = text[current.end:rows[next_i].start]
        tail_name = _speaker_from_context(tail,known) if len(tail)<=150 else None
        if not tail_name or aliases.get(tail_name,tail_name) != questioner:
            continue
        # No scene break or other narrative event between reply and next turn.
        if _SCENE_BREAK.search(tail) or re.search(r'[.!?。！？;；]',tail) or len(tail.splitlines())>3:
            continue
        current.speaker,current.method,current.review=recipient,('context-reply-marker' if gap.strip() else 'context-addressed-reply'),'suggested'


# Local narrative chain: require a named subject and only closed, intransitive
# actions between that anchor and the speech tag. No arbitrary prose or scene jump.
_SCENE_PRONOUN = r'(?:hắn|nàng|y|cô ấy|anh ấy|cậu ấy|ông ấy|bà ấy)'
_SCENE_ACTION = rf'(?:{_ACTION_VERB}|{_FICTION_ACTION}|im lặng|trầm mặc|nhắm mắt|mở mắt)'
_SCENE_CHAIN = re.compile(rf'(?P<subject>[^.!?。！？\r\n:：,，;；]{{1,65}}?) +{_SCENE_ACTION}[ \t]*[.!。！][ \t]+(?P<pronoun>{_SCENE_PRONOUN}) +{_SCENE_ACTION}[ \t]*[.!。！][ \t]+(?:(?P=pronoun) +{_SCENE_ACTION}[ \t]*[.!。！][ \t]+){{0,2}}(?P=pronoun) +(?:(?:{_MANNER}) +)*{_VERB}[ \t]*[:：][ \t]*$', re.I)

def _scene_chain_speaker(before, known):
    # Try only sentence-aligned suffixes within the existing bounded window.
    # Require a complete subject; a truncated first clause is never evidence.
    if '\n' in before.strip() or len(before) >= 180:
        return None
    local = before.strip()
    starts = [0] + [m.end() for m in re.finditer(r'[.!?。！？]\s+', local)]
    for start in starts:
        match = _SCENE_CHAIN.fullmatch(_DISCOURSE.sub('', local[start:]))
        if match:
            return _explicit_name(match.group('subject'), known)
    return None


def parse_story(text: str, *, known_names=(), aliases=None, cancel=None, progress=None, interaction_experiment=False, scene_observer=None, coreference_experiment=False, coreference_observer=None, sequence_experiment=False, sequence_observer=None, scoring_experiment=False, scoring_observer=None, dynamic_identity_experiment=False, dynamic_identity_observer=None, relationship_experiment=False, relationship_observer=None, global_solver_experiment=False, global_solver_observer=None, confirmed_feedback_payload=None, perspective_observer=None) -> list[Segment]:
    """Lossless local attribution; conflicts and unsupported pronouns stay unknown."""
    if not text:
        return []
    aliases = aliases or {}
    known_names = tuple(known_names)
    known = {name.casefold(): name for name in known_names if name.strip()}
    # Do not silently select between contradictory case variants of an alias.
    alias_groups = {}
    for alias, canonical in aliases.items():
        alias_groups.setdefault(alias.casefold(), set()).add(canonical)
    for folded, targets in alias_groups.items():
        if folded in known:
            targets.add(known[folded])
        if len(targets) == 1:
            known[folded] = next(iter(targets))
        else:
            known[folded] = None
    total = len(text)
    last_progress = -1
    last_stage = None
    def check(done, stage):
        nonlocal last_progress,last_stage
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng phân tích truyện')
        done=max(last_progress,done)
        if progress and (stage!=last_stage or done-last_progress>=max(1,total//32) or done==total*3):
            progress(done, total*3, stage)
            last_progress,last_stage=done,stage
    from .story_structure import quote_spans, classify_quote, unquoted_thought_spans
    spans=quote_spans(text,lambda i:check(i,'Tách lời thoại'))
    types={}
    for i,(a,b) in enumerate(spans):
        if i % 128 == 0: check(a,'Phân loại lời thoại')
        types[a,b]=classify_quote(text,a,b)
    spans=[(a,b) for a,b in spans if types[a,b]!='narration']
    # Dash lines without quoted spans are supported; never overlap quote spans.
    dash_spans=[]; j=0
    for idx,m in enumerate(_DASH.finditer(text)):
        if idx%128==0 and cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng phân tích truyện')
        a,b=m.span()
        # A terminal dash-tag is narration, not words the character speaks.
        tail=_DASH_TAG.search(m.group())
        if tail:
            tag=_POST.match(tail.group())
            if tag and _explicit_name(tag.group('subject'),known) and not tail.group()[tag.end():].strip(' .!?。！？,，;；'):
                b=a+tail.start()
        while j<len(spans) and spans[j][1]<=a: j+=1
        if j==len(spans) or spans[j][0]>=m.end(): dash_spans.append((a,b))
    thought_owners={}
    for a,b,name in unquoted_thought_spans(text,known,lambda i:check(i,'Phân loại suy nghĩ')):
        thought_owners[a,b]=aliases.get(name,name)
        types[a,b]='thought'
    spans=sorted(spans+dash_spans+list(thought_owners))
    check(total, 'Phân vai theo ngữ cảnh')
    result=[]; cursor=0
    for index,(start,end) in enumerate(spans):
        if index % 128 == 0: check(total+start, 'Phân vai theo ngữ cảnh')
        if start>cursor:
            result.append(Segment(cursor,start,text[cursor:start],'narration','Người kể chuyện','rule','confirmed'))
        subtype=types.get((start,end),'dialogue')
        if (start,end) in thought_owners:
            result.append(Segment(start,end,text[start:end],'dialogue',thought_owners[start,end],'context-thought','suggested','thought'))
            cursor=end
            continue
        if subtype in ('system','effect'):
            result.append(Segment(start,end,text[start:end],'dialogue','Hệ thống' if subtype=='system' else 'Hiệu ứng âm thanh','structure-'+subtype,'suggested'))
            cursor=end
            continue
        before=text[max(cursor,start-180):start]
        next_start=spans[index+1][0] if index+1<len(spans) else total
        after=text[end:min(next_start,end+110)]
        left=_speaker_from_context(before,known)
        right=_post_speaker(after,known,followed_by_dialogue=next_start<total and end+len(after)==next_start)
        old_left,old_right=left,right
        (fl,lmethod),(fr,rmethod)=_fiction_evidence(before,after,known,next_start<total and end+len(after)==next_start)
        left=left or fl; right=right or fr
        left=aliases.get(left,left); right=aliases.get(right,right)
        speaker=None; method='unknown'
        if left and right and left!=right:
            method='conflict'
        elif left or right:
            speaker=left or right; method='context-thought' if 'context-thought' in (lmethod,rmethod) else ('context-compound' if ((fl and lmethod and not old_left) or (fr and rmethod and not old_right)) else 'rule')
        else:
            # Weak evidence: a single named subject performs a bounded action, then
            # speaks via a nearby pronoun. Never resolve arbitrary pronouns or turn order.
            local=re.split(r'[!?。！？\n;；]',before.strip())[-1].strip()
            # Keep at most two neighboring clauses, preserving their separator.
            prior=list(re.finditer(r'\.(?=\s*\S)',local))
            if len(prior)>1: local=local[prior[-2].end():].strip()
            m=_ACTION_PRONOUN.fullmatch(_DISCOURSE.sub('',local))
            if m:
                name=_explicit_name(m.group('subject'),known)
                if name: speaker=aliases.get(name,name); method='context-pronoun'
            if not speaker:
                clause=re.split(r'[!?。！？\n;；]|\.(?=\s*\S)',before.strip())[-1].strip()
                m=_ACTION.fullmatch(_DISCOURSE.sub('',clause))
                if m:
                    name=_explicit_name(m.group('subject'),known)
                    if name: speaker=aliases.get(name,name); method='context-action'
        if not speaker and method=='unknown':
            name=_scene_chain_speaker(before,known)
            if name: speaker=aliases.get(name,name); method='context-scene-chain'
        result.append(Segment(start,end,text[start:end],'dialogue',speaker or 'Chưa xác định',method,'suggested' if speaker else 'pending'))
        cursor=end
    if cursor<total:
        result.append(Segment(cursor,total,text[cursor:],'narration','Người kể chuyện','rule','confirmed'))
    check(total*2, 'Đối chiếu hội thoại')
    _contextual_pass(text,result,known,aliases,cancel,lambda offset: check(total*2+offset,'Đối chiếu hội thoại'))
    from .story_registry import DiscoveryFacts
    facts = DiscoveryFacts.collect(result, cancel)
    from .story_subject import enrich
    enrich(text,result,known,cancel,facts=facts)
    from .story_actor import enrich_actors
    enrich_actors(text,result,known,cancel,facts=facts)
    from .story_memory import enrich_memory
    enrich_memory(text,result,known,cancel,facts=facts)
    from .story_global import enrich_global
    enrich_global(text,result,known,cancel,facts=facts)
    from .story_scene import enrich_scene
    enrich_scene(text,result,known,cancel,facts=facts)
    from .story_unified import unify_evidence, guard_actor_switch
    guard_actor_switch(result,cancel)
    unify_evidence(text,result,known,cancel,facts=facts)
    from .story_local_evidence import enrich_local
    enrich_local(result,known,cancel)
    from .story_identity import enrich_identity
    enrich_identity(result,known,cancel,facts=facts)
    from .story_relationship import enrich_relationships
    enrich_relationships(result,known,cancel,facts=facts)
    from .story_sequence import solve_addressed
    solve_addressed(text,result,known,cancel,facts=facts)
    from .story_dialogue_context import enrich_dialogue_context
    enrich_dialogue_context(result,known,cancel,facts=facts)
    from .story_semantic_attribution import enrich_semantic_attribution
    enrich_semantic_attribution(result,known,cancel,facts=facts)
    # Share the immutable text-only identity index, never inferred speakers.
    from .story_unified import CharacterIndex
    independent_index = CharacterIndex(result,known,cancel,facts=facts,include_anchors=False)
    from .story_evidence_fusion import enrich_evidence_fusion
    enrich_evidence_fusion(result,known,cancel,facts=facts,index=independent_index)
    from .story_turn_memory import enrich_turn_memory
    enrich_turn_memory(result,known,cancel,facts=facts,index=independent_index)
    from .story_scene_dialogue import enrich_scene_dialogue
    enrich_scene_dialogue(result,known,cancel,facts=facts,index=independent_index)
    from .story_retrospective import enrich_retrospective
    enrich_retrospective(result,known,cancel,facts=facts,index=independent_index)
    from .story_coreference import enrich_explicit_post
    enrich_explicit_post(result,independent_index,cancel)
    from .story_roles import enrich_roles
    enrich_roles(result,independent_index,cancel)
    from .story_clause import enrich_clauses, ClauseEvidence
    needs_graph = any((scoring_experiment, scoring_observer is not None, scene_observer is not None, interaction_experiment, sequence_experiment, sequence_observer is not None, relationship_experiment, relationship_observer is not None, global_solver_experiment, global_solver_observer is not None))
    clause_evidence = ClauseEvidence(result, independent_index) if needs_graph else None
    enrich_clauses(result,independent_index,cancel,evidence=clause_evidence)
    from .story_perspective import enrich_perspective
    enrich_perspective(result, independent_index, cancel, resolve_owner=True)
    from .story_engine import NarrativeEvidenceWorkspace
    workspace = NarrativeEvidenceWorkspace(result, independent_index, cancel, clause_evidence=clause_evidence)
    if scoring_experiment or scoring_observer is not None:
        from .story_scoring import enrich_scoring
        scoring_facts = enrich_scoring(result,independent_index,cancel,experimental=scoring_experiment,turns=workspace.turns,snapshots=workspace.scenes,coreference=workspace.coreference)
        if scoring_observer is not None:scoring_observer(scoring_facts)
    if coreference_experiment or coreference_observer is not None:
        from .story_context_coreference import enrich_context_coreference
        coreference_facts = enrich_context_coreference(result,independent_index,cancel,experimental=coreference_experiment,facts=workspace.coreference)
        if coreference_observer is not None:coreference_observer(coreference_facts)
    if scene_observer is not None:
        scene_observer(workspace.scenes)
    if interaction_experiment:
        from .story_interaction import enrich_interactions
        enrich_interactions(result,independent_index,cancel,experimental=True,turns=workspace.turns)
    if sequence_experiment or sequence_observer is not None:
        from .story_sequence_reasoning import enrich_sequence
        sequence_facts = enrich_sequence(result,independent_index,cancel,experimental=sequence_experiment,turns=workspace.turns,snapshots=workspace.scenes)
        if sequence_observer is not None:sequence_observer(sequence_facts)
    cached_types = workspace.types() if any(k in workspace.__dict__ for k in ("turns", "scenes", "coreference")) else None
    guard_actor_switch(result,cancel)
    if cached_types is not None: workspace.invalidate_if_types_changed(cached_types)
    if dynamic_identity_experiment or dynamic_identity_observer is not None:
        from .story_dynamic_identity import enrich_dynamic
        dynamic_facts = enrich_dynamic(result, independent_index, cancel, experimental=dynamic_identity_experiment)
        if dynamic_identity_observer is not None: dynamic_identity_observer(dynamic_facts)
    if relationship_experiment or relationship_observer is not None:
        from .story_dynamic_relationship import enrich_dynamic_relationships
        relationship_facts = enrich_dynamic_relationships(result, independent_index, cancel, experimental=relationship_experiment,turns=workspace.turns)
        if relationship_observer is not None: relationship_observer(relationship_facts)
    if global_solver_experiment or global_solver_observer is not None:
        from .story_global_solver import enrich_global_solver
        decisions = enrich_global_solver(result, independent_index, cancel, experimental=global_solver_experiment,turns=workspace.turns,scenes=workspace.scenes)
        if global_solver_observer is not None: global_solver_observer(decisions)
    from .story_engine import resolve_context_proposals
    resolve_context_proposals(result, independent_index, cancel, evidence=clause_evidence, observer=perspective_observer)
    guard_actor_switch(result,cancel)
    from .story_structure import INFO
    expanded=[]
    for i,seg in enumerate(result):
        if i % 128 == 0 and cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng phân tích truyện')
        if seg.kind!='narration':expanded.append(seg);continue
        pos=seg.start
        for m in INFO.finditer(seg.text):
            a,b=seg.start+m.start(),seg.start+m.end()
            if a>pos:expanded.append(Segment(pos,a,text[pos:a],'narration','Người kể chuyện','rule','confirmed'))
            expanded.append(Segment(a,b,text[a:b],'narration','Người kể chuyện','structure-info','confirmed'));pos=b
        if pos<seg.end:expanded.append(Segment(pos,seg.end,text[pos:seg.end],'narration','Người kể chuyện','rule','confirmed'))
    result=expanded
    from .story_structure import content_type
    for seg in result: seg.subtype=content_type(seg)
    # Same-paragraph quotation runs. Preserve separators as source spans.
    from .story_quote_continuity import may_inherit, owner_alias_index
    # Use the same conservative alias policy as manual reconciliation.
    owner_aliases = owner_alias_index(aliases, known_names)
    prev=None
    for i,seg in enumerate(result):
        if i%128==0 and cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng phân tích truyện')
        if seg.kind!='dialogue':
            if seg.text.strip(' \t\u00a0'): prev=None
            continue
        if seg.subtype!='dialogue' or seg.text[:1] not in QUOTES:
            prev=None
            continue
        # A full stop ends the previous speech tag. Do not reuse that
        # subject as a conflicting prefix of the next tagged reply.
        if (seg.method=='conflict' and seg.review=='pending' and i>=2
                and i+1<len(result) and result[i+1].kind=='narration'
                and result[i-1].kind=='narration' and result[i-2].subtype=='dialogue'
                and result[i-2].method=='rule' and re.fullmatch(
                    r'\s*'+re.escape(result[i-2].speaker)+r'\s+(?:nói|hỏi|đáp|trả lời)[.。]\s*',
                    result[i-1].text)):
            tag=re.fullmatch(r'\s*([^\n.。!?]{1,65}?)\s+(?:đáp|đáp lại|trả lời)[.。!?！？]?\s*',result[i+1].text)
            if tag and _explicit_name(tag[1],known):
                seg.speaker=_explicit_name(tag[1],known)
                seg.method='context-post-reply'
                seg.review='suggested'
        if (prev is not None and prev.speaker!='Chưa xác định'
                and prev.method in ('rule','context-compound','context-quote-run')
                and may_inherit(prev, seg, names=owner_aliases.get(prev.speaker.casefold(), ()))
                and seg.method=='unknown' and seg.review=='pending'
                and seg.speaker=='Chưa xác định'):
            seg.speaker=prev.speaker
            seg.method='context-quote-run'
            seg.review='suggested'
        prev=seg
    from .story_narrative_resolution import resolve as resolve_narrative
    resolve_narrative(result, independent_index, cancel)
    from .story_narrative_resolution import resolve_bridges
    resolve_bridges(result, cancel)
    from .story_scene_identity import resolve_scene_identity
    resolve_scene_identity(result, independent_index, cancel)
    from .story_scene_identity import resolve_addressed_subject
    resolve_addressed_subject(result, independent_index, cancel)
    from .story_reader_author import resolve as resolve_reader_author
    resolve_reader_author(result, independent_index, cancel)
    from .story_discourse_grounding import resolve as resolve_discourse
    resolve_discourse(result, independent_index, cancel)
    from .story_narrative_resolution import resolve_author_runs
    resolve_author_runs(result, independent_index, cancel)
    from .story_narrative_resolution import resolve_focal_runs
    resolve_focal_runs(result, independent_index, cancel)
    from .story_narrative_resolution import resolve_solitary_runs
    resolve_solitary_runs(result, independent_index, cancel)
    from .story_source_ownership import resolve as resolve_source_ownership
    source_facts = {}
    resolve_source_ownership(result, independent_index, cancel, blocked={k for k,v in known.items() if v is None}, direct_out=source_facts)
    from .story_dynamic_identity import resolve_source_descriptors
    resolve_source_descriptors(result, independent_index, cancel)
    from .story_narrative_resolution import resolve_source_turns
    resolve_source_turns(result, independent_index, source_facts, cancel, blocked={k for k,v in known.items() if v is None})
    from .story_utterance_frame import resolve_utterance_frames, resolve_system_notices
    resolve_utterance_frames(result, independent_index, cancel, blocked={k for k,v in known.items() if v is None})
    resolve_system_notices(result, independent_index, cancel)
    from .story_exchange_graph import resolve_exchanges
    resolve_exchanges(result, independent_index, cancel, blocked={k for k,v in known.items() if v is None})
    from .story_postposed_attribution import resolve_postposed, resolve_private_thoughts
    resolve_postposed(result, independent_index, source_facts, cancel, blocked={k for k,v in known.items() if v is None})
    resolve_private_thoughts(result, independent_index, source_facts, cancel, blocked={k for k,v in known.items() if v is None})
    check(total*3, 'Hoàn tất phân tích')
    assert ''.join(s.text for s in result)==text
    if confirmed_feedback_payload is not None:
        from .story_adaptive import replay
        result = replay(text, result, confirmed_feedback_payload)
    return result


def story_evidence(segment):
    """Qualitative evidence, not a calibrated probability."""
    if segment.review == 'confirmed':
        return 'Đã xác nhận', 'Vai đã xác nhận hoặc dẫn truyện'
    if segment.method == 'context-confirmed-run':
        return 'Tiếp lời sau xác nhận', 'Kế thừa vai đã duyệt trong cùng đoạn. Câu này vẫn là đề xuất.'
    if segment.method == 'context-quote-run':
        return 'Tiếp lời', 'Cùng đoạn, không có lời kể chen giữa. Kiểm tra khả năng đổi lượt.'
    if segment.method=='context-source-postposed-private-state':
        return 'Độc thoại nội tâm', 'Trạng thái nội tâm được giới thiệu trực tiếp bằng tên nguyên văn; đề xuất cần duyệt.'
    if segment.method.startswith('context-source-postposed-'):
        return 'Lời dẫn sau phát ngôn', 'Mệnh đề phát ngôn hoàn chỉnh gắn với tên nguyên văn; đề xuất cần duyệt.'
    if segment.method.startswith('context-source-exchange-'):
        return 'Khung đối thoại nguồn', 'Quan hệ hỏi đáp, lời đáp và phản ứng có bằng chứng từ nguyên tác; đề xuất cần duyệt.'
    if segment.method.startswith('context-source-utterance-'):
        return 'Khung phát ngôn nguồn', 'Chủ thể dẫn lời và chuỗi hành động có động từ phát ngôn; đề xuất cần duyệt.'
    if segment.method.startswith('context-source-turn-'):
        return 'Liên kết lượt thoại', 'Lời dẫn hồi chỉ hoặc cấu trúc phát ngôn có bằng chứng nguyên văn; đề xuất cần duyệt.'
    if segment.method == 'context-source-descriptor-name':
        return 'Danh tính từ lời giới thiệu', 'Thẻ phát ngôn và đường liên kết tên thật nguyên văn trong cùng cảnh; đề xuất cần duyệt.'
    if segment.method == 'context-source-registry':
        return 'Danh tính từ lời dẫn', 'Tên được chứng thực từ thẻ phát ngôn nguyên văn khác; lời dẫn cục bộ xác nhận chủ thể. Đề xuất cần duyệt.'
    if segment.method == 'context-source-state':
        return 'Chủ thể xuyên diễn biến', 'Lời dẫn có chủ thể ngữ pháp hoặc sở hữu trạng thái được theo dõi qua chuỗi hành động; đề xuất cần duyệt.'
    if segment.method == 'context-source-pronoun':
        return 'Đồng tham chiếu cục bộ', 'Chủ thể được nêu trong trạng thái liền trước đại từ; đề xuất cần duyệt.'
    if segment.method == 'context-source-owner':
        return 'Chủ thể từ nguyên văn', 'Chủ thể ngữ pháp hoặc sở hữu trạng thái cơ thể/giọng nói; đề xuất cần duyệt.'
    if segment.method == 'context-discourse-grounded':
        return 'Chủ thể ngữ pháp', 'Đối chứng danh tính và chủ thể từ lời dẫn độc lập; đề xuất cần duyệt.'
    if segment.method == 'context-reader-author':
        return 'Đọc hiểu vai trò', 'Đối chứng chủ thể phát ngôn, người nghe và sự kiện rời cảnh; cần duyệt.'
    if segment.method == 'context-addressed-subject':
        return 'Chủ thể phát ngôn', 'Phân biệt chủ thể thực hiện hành động và người được hướng tới; cần duyệt.'
    if segment.method == 'context-scoped-identity':
        return 'Danh tính theo cảnh', 'Danh xưng được nối với tên qua lời giới thiệu trực tiếp trong phạm vi cục bộ; cần duyệt.'
    if segment.method == 'context-author-run':
        return 'Tiếp lời có lời dẫn', 'Lời dẫn tác giả xác nhận nối tiếp; đề xuất cần duyệt.'
    if segment.method == 'context-narrative-bridge':
        return 'Tiếp lời hai đầu', 'Hai mốc phát ngôn độc lập cùng vai, không có dấu hiệu đổi lượt; cần duyệt.'
    if segment.method == 'context-narrative-bounded':
        return 'Đối chứng hai chiều', 'Thẻ phát ngôn hoặc đại từ có chủ thể cục bộ; đề xuất cần duyệt.'
    if segment.method == 'context-post-reply':
        return 'Lời đáp', 'Tên người đáp đứng ngay sau lời thoại.'
    if segment.method == 'external-conflict':
        return 'Xung đột Word', 'Vai nhập khác với đề xuất offline tại cùng vị trí; kiểm tra cả hai'
    if segment.method == 'external-import':
        return 'Nhập bên ngoài', 'Nhãn từ Word, chưa được xác minh người nói'
    if segment.method.startswith('structure-'):
        return 'Phân loại cấu trúc', 'Nhận diện mẫu thông báo hoặc âm thanh; cần kiểm tra'
    if segment.method == 'semantic-narrative-conflict':
        return 'AI mâu thuẫn', 'Hai lượt AI đưa ra tên khác nhau, đều qua kiểm tra trích dẫn. Vai cũ được lưu trong báo cáo, cần xác nhận lại.'
    if segment.method == 'semantic-narrative-v2':
        return 'AI đọc hiểu', 'Hai lượt đọc độc lập đồng thuận; trích dẫn có nguồn, chưa xác nhận chính xác.'
    if segment.method in ('semantic-local','semantic-scene'):
        return 'AI cục bộ', 'Đề xuất ngữ nghĩa có trích dẫn ngữ cảnh; cần kiểm tra thủ công'
    if segment.method == 'conflict':
        return 'Mâu thuẫn', 'Hai phía lời thoại không thống nhất'
    if segment.speaker == 'Chưa xác định':
        return 'Thiếu bằng chứng', 'Không đủ căn cứ để gán nhân vật'
    if segment.method in {'rule','context-compound','context-thought'}:
        return 'Trực tiếp', 'Tên hoặc danh xưng trong thẻ phát ngôn / suy nghĩ'
    if segment.method in {'context-addressed-reply','context-reply-marker'}:
        return 'Đối chiếu hội thoại', 'Người được hỏi và lượt kế tiếp của người hỏi; không qua ranh giới cảnh'
    if segment.method == 'context-anonymous-direct':
        return 'Danh tính tạm thời', 'Thẻ phát ngôn trực tiếp; chưa có tên thật, không tự gộp danh xưng'
    if segment.method == 'context-global-solver':
        return 'Suy luận chuỗi', 'Quy hoạch động và bằng chứng độc lập; thử nghiệm, cần kiểm tra'
    if segment.method == 'context-dynamic-relationship':
        return 'Quan hệ động', 'Ứng viên đáp câu hỏi trực tiếp; thử nghiệm, cần kiểm tra'
    if segment.method == 'context-clause-explicit':
        return 'Mệnh đề phát ngôn', 'Chủ thể và động từ phát ngôn có quan hệ ngữ pháp trực tiếp; cần kiểm tra'
    if segment.method == 'context-unified-scoring':
        return 'Tổng hợp bằng chứng', 'Chấm điểm ngữ cảnh thử nghiệm; không phải xác suất, cần kiểm tra'
    if segment.method == 'context-sequence-reasoning':
        return 'Chuỗi tương tác', 'Neo phát ngôn độc lập và quan hệ hỏi đáp hoặc nói tiếp; thử nghiệm, cần kiểm tra'
    if segment.method == 'context-sequence-vocative':
        return 'Chuỗi hội thoại', 'Tên người được gọi trực tiếp và hai thẻ phát ngôn độc lập; cần kiểm tra'
    if segment.method.startswith('context-perspective-'):
        return 'Góc nhìn nhân vật', 'Chủ thể tỉnh dậy hoặc chuỗi nhận thức liên tục; chỉ là đề xuất, cần kiểm tra'
    if segment.method == 'context-scene-system-reply':
        return 'Đáp hệ thống', 'Lời đáp trực tiếp ngay sau câu hỏi hệ thống có tên người chơi; cần kiểm tra'
    if segment.method.startswith('context-scene-') and segment.method in {'context-scene-evidence','context-scene-thought','context-scene-system-reply'}:
        return 'Bằng chứng cảnh', 'Chủ thể trạng thái hoặc phát ngôn phía sau; cần kiểm tra'
    if segment.method == 'context-relationship-local':
        return 'Quan hệ cục bộ', 'Danh xưng lặp lại sau tên rõ ràng trong cùng đoạn; cần kiểm tra'
    if segment.method == 'context-fusion-addressed-post':
        return 'Phát ngôn có đối tượng', 'Chủ thể có tên và thẻ thoại hướng tới người nghe hoặc vị trí người nói; cần kiểm tra'
    if segment.method == 'context-semantic-action-post':
        return 'Thẻ thoại theo hành động', 'Tên chủ thể và chuỗi hành động kèm động từ phát ngôn trực tiếp; cần kiểm tra'
    if segment.method.startswith('context-relational-'):
        return 'Tương quan sự kiện', 'Đối chiếu lời thoại với hành động hoặc phản ứng có danh tính; cần kiểm tra'
    if segment.method == 'context-interaction-reaction':
        return 'Phản ứng người nghe', 'Câu hỏi hướng đích và phản ứng có tên của người nghe; cần kiểm tra'
    if segment.method == 'context-interaction-reply':
        return 'Tương tác hội thoại', 'Ứng viên đáp lời câu hỏi trực tiếp; cần kiểm tra'
    if segment.method == 'context-semantic-roles':
        return 'Vai trò ngữ nghĩa', 'Chủ thể phát ngôn, đối tượng và trạng thái hành động trong mệnh đề; cần kiểm tra'
    if segment.method == 'context-explicit-identification':
        return 'Nhận diện trực tiếp', 'Tên người nói hoặc thẻ phát ngôn rõ ràng phía sau'
    if segment.method == 'context-scoped-coreference':
        return 'Hồi chỉ theo chủ thể', 'Đại từ và chủ thể hành động cục bộ; thử nghiệm, cần kiểm tra'
    if segment.method == 'context-bounded-coreference':
        return ('Gián tiếp', 'Đại từ phát ngôn và chủ thể duy nhất liền kề; cần kiểm tra')
    if segment.method == 'context-discourse-continuation':
        return 'Tiếp nối phát ngôn', 'Lời dẫn mở đầu và dấu hiệu bổ sung cùng chủ đề; chưa có xác nhận độc lập ở cuối; cần kiểm tra'
    if segment.method == 'context-owned-episode':
        return 'Chuỗi phát ngôn', 'Hai lời dẫn độc lập cùng xác nhận một người nói; không có dấu hiệu đổi lượt rõ ràng; cần kiểm tra'
    if segment.method == 'context-retrospective-post':
        return 'Hồi chỉ phát ngôn', 'Dấu hiệu nói đến đây / nói xong hoặc mô tả giọng của chủ thể; cần kiểm tra'
    if segment.method == 'context-retrospective-intro':
        return 'Chủ thể phát ngôn', 'Tên chủ thể và chuỗi hành động dẫn tới thẻ thoại; cần kiểm tra'
    if segment.method in {'context-retrospective-voice','context-retrospective-bridge'}:
        return 'Giọng nói theo ngữ cảnh', 'Mô tả giọng có tên nhân vật trước lời thoại hoặc giữa hai lời thoại cùng dòng; cần kiểm tra'
    if segment.method == 'context-identity-voice':
        return 'Danh tính trực tiếp', 'Tên chủ thể giọng nói hoặc danh xưng kèm tên rõ ràng; cần kiểm tra'
    if segment.method.startswith('context-local-'):
        return 'Thẻ thoại cục bộ', 'Chủ thể và động từ phát ngôn hoặc phản ứng cùng đoạn; cần kiểm tra'
    if segment.method.startswith('context-unified-'):
        return 'Đối chứng hợp nhất', 'Chủ thể mệnh đề và thẻ phát ngôn trước hoặc sau; cần kiểm tra'
    if segment.method.startswith('context-global-'):
        return 'Đối chiếu toàn truyện', 'Danh tính được lập chỉ mục từ toàn truyện; thẻ phát ngôn, nội tâm hoặc chuỗi thoại có hai neo độc lập; cần kiểm tra'
    if segment.method.startswith('context-memory-'):
        return 'Bộ nhớ hội thoại', 'Đối chiếu chủ thể và phản ứng gần câu thoại; cần kiểm tra'
    return 'Gián tiếp', 'Hành động hoặc đại từ gần lời thoại; cần kiểm tra'


def story_review_indices(segments,mode='all'):
    """Return stable source row indices, never renumber source segments."""
    if mode=='all':return [i for i,s in enumerate(segments) if s.text.strip()]
    if mode=='dialogue':return [i for i,s in enumerate(segments) if s.kind=='dialogue']
    if mode=='unknown':return [i for i,s in enumerate(segments) if s.kind=='dialogue' and s.speaker=='Chưa xác định']
    if mode=='provisional':
        from .story_dynamic_identity import is_provisional
        return [i for i,s in enumerate(segments) if s.kind=='dialogue' and is_provisional(s.speaker)]
    if mode=='review':return [i for i,s in enumerate(segments) if s.kind=='dialogue' and s.review!='confirmed']
    raise ValueError('Bộ lọc phân vai không hợp lệ')


def confirmed_assignments(segments):
    """Only explicit, known, confirmed dialogue labels can survive reanalysis."""
    return [(s.start,s.end,s.text,s.speaker) for s in segments
            if s.kind=='dialogue' and s.review=='confirmed' and s.speaker!='Chưa xác định']


def refresh_quote_runs(segments, *, aliases=None, known_names=()):
    """Reconcile dependent suggestions after an explicit correction.

    A correction supplies an identity, not permission to cross a turn veto.
    Existing independent, manual and imported decisions remain untouched.
    """
    from .story_quote_continuity import is_quote, eligible_anchor, may_inherit, ends_question, owner_alias_index
    names = set(known_names) | {s.speaker for s in segments if s.kind == 'dialogue' and s.review == 'confirmed'}
    owner_aliases = owner_alias_index(aliases, names)
    anchor=None
    affected=False
    changed=0
    for seg in segments:
        if seg.kind=='narration' and not seg.text.strip(' \t\u00a0'):
            continue
        if not is_quote(seg):
            anchor=None
            affected=False
            continue
        if seg.review=='confirmed' or seg.method=='manual':
            anchor=seg if seg.review=='confirmed' and eligible_anchor(seg) else None
            affected=True
        elif (anchor is not None and seg.method in ('unknown','context-quote-run','context-confirmed-run')
              and seg.review in ('pending','suggested')
              and may_inherit(anchor,seg,names=owner_aliases.get(anchor.speaker.casefold(), ()))):
            changed+=int(seg.speaker!=anchor.speaker)
            seg.speaker=anchor.speaker
            seg.review='suggested'
            seg.method='context-confirmed-run'
        else:
            anchor=None
            if seg.review=='suggested' and (seg.method=='context-confirmed-run'
                    or (affected and seg.method=='context-quote-run')):
                seg.speaker='Chưa xác định'
                seg.review='pending'
                seg.method='unknown'
                changed+=1
            elif seg.method not in ('unknown','context-quote-run','context-confirmed-run'):
                affected=False
        if ends_question(seg):
            anchor=None
    return changed


def retain_confirmed(segments, assignments, *, aliases=None, known_names=()):
    exact={(a,b,t):name for a,b,t,name in assignments if name and name!='Chưa xác định'}
    for s in segments:
        name=exact.get((s.start,s.end,s.text)) if s.kind=='dialogue' else None
        if name:
            s.speaker=name; s.method='manual'; s.review='confirmed'
    if exact: refresh_quote_runs(segments, aliases=aliases, known_names=known_names)
    return segments


def analyze_story_project(text, project, *, chapter_id=None, confirmed=(), cancel=None, progress=None):
    """Worker entry: load project evidence, analyze, preserve exact confirmed spans."""
    from contextlib import closing
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã dừng phân tích truyện')
    from .story_project_memory import chapter_number, load_memory
    saved=[]
    numbered=chapter_id is not None and chapter_number(chapter_id) is not None
    with closing(project_db(project)) as db:
        # Unordered legacy IDs retain the existing project-wide identity registry.
        if not numbered:
            names={name for name,_ in list_characters(db)}
            names.update(name for (name,) in db.execute("SELECT DISTINCT speaker FROM segments WHERE kind='dialogue' AND review='confirmed' AND speaker NOT IN ('Chưa xác định','Người kể chuyện')"))
            aliases=dict(db.execute('SELECT alias,canonical FROM aliases'))
            from .story_dynamic_identity import is_provisional
            names={n for n in names if not is_provisional(n)}
            aliases={a:n for a,n in aliases.items() if not is_provisional(a) and not is_provisional(n)}
        if chapter_id is not None:
            row=db.execute('SELECT source_hash FROM chapters WHERE id=?',(chapter_id,)).fetchone()
            if row and row[0]==hashlib.sha256(text.encode('utf-8')).hexdigest():
                old_source,old_segments=load_chapter(db,chapter_id)
                if old_source==text: saved=confirmed_assignments(old_segments)
    if numbered:
        # Share the chronology-aware identity policy with local AI review.
        memory=load_memory(project,chapter_id,cancel)
        names=memory.names
        aliases=dict(memory.aliases)
    segments=parse_story(text,known_names=sorted(names),aliases=aliases,cancel=cancel,progress=progress)
    # Preserve the independent algorithm output before manual overrides.
    if chapter_id is not None:
        from .story_feedback import record_snapshot
        if cancel is not None and cancel.is_set():raise InterruptedError('Đã dừng phân tích truyện')
        with closing(project_db(project)) as db, db:
            record_snapshot(db,chapter_id,text,segments,'automatic')
    # Unsaved current confirmations take priority over older DB confirmations.
    retain_confirmed(segments, [*saved,*confirmed], aliases=aliases, known_names=names)
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã dừng phân tích truyện')
    return segments


def read_story_source(path, *, cancel=None):
    from .text_tools import read_document
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng đọc truyện')
    content=read_document(path)
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng đọc truyện')
    return content if isinstance(content,str) else str(content)


def restore_story_project(project, chapter_id, *, cancel=None):
    from contextlib import closing
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng mở chương')
    with closing(project_db(project)) as db: result=load_chapter(db,chapter_id)
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng mở chương')
    return result


# Separate delivery/emotion from character identity. Conservative, local heuristics.
_DELIVERY = (
    (r'(?<!\w)(?:khinh thường|mỉa mai|châm chọc|giễu cợt)(?!\w)', 'Khinh thường / mỉa mai'),
    (r'(?<!\w)(?:lạnh lùng|lạnh nhạt|băng lãnh|cười lạnh)(?!\w)', 'Lạnh lùng'),
    (r'(?<!\w)(?:sợ hãi|hoảng sợ|run rẩy)(?!\w)', 'Sợ hãi'),
    (r'(?<!\w)(?:tức giận|phẫn nộ|giận dữ)(?!\w)', 'Tức giận'),
    (r'(?<!\w)(?:vui vẻ|mừng rỡ|hân hoan)(?!\w)', 'Vui vẻ'),
    (r'(?<!\w)(?:buồn bã|đau lòng|nghẹn ngào)(?!\w)', 'Buồn'),
    (r'(?<!\w)(?:trầm giọng|giọng trầm)(?!\w)', 'Giọng trầm'),
    (r'(?<!\w)(?:thì thầm|khẽ nói)(?!\w)', 'Nói nhỏ'),
    (r'(?<!\w)(?:quát lớn|hét lên|gầm lên)(?!\w)', 'Nói lớn'),
)

def infer_delivery(segment: Segment, source: str) -> str:
    """Suggest a delivery label, not a fact; only immediate speech attribution context.

    Negation and third-party attribution are deliberately left for manual review.
    This does not modify text, speaker or stored project segments.
    """
    if segment.kind != 'dialogue':
        return 'Dẫn truyện'
    if getattr(segment, 'subtype', '') == 'thought' or segment.method in ('context-thought','context-subject-thought'):
        return 'Độc thoại nội tâm · gợi ý'
    before = source[max(0, segment.start-95):segment.start]
    after = source[segment.end:min(len(source),segment.end+70)]
    # Limit to the nearest clause, avoiding emotion attributed to an earlier character.
    before = re.split(r'[.!?。！？\n]', before.rstrip())[-1]
    context = before + ' ' + after.split('。')[0].split('\n')[0]
    if segment.method == 'context-compound':
        context = before if _fiction_evidence(before, '', {}, False)[0][0] == segment.speaker else after.lstrip().split('\n')[0]
    if re.search(r'\b(?:không|chẳng|chưa|đâu có)\s+(?:hề\s+)?(?:giận|sợ|buồn|vui)\b', context, re.I):
        return 'Chưa rõ · kiểm tra'
    for pattern, label in _DELIVERY:
        if re.search(pattern, context, re.I):
            return label + ' · gợi ý'
    return 'Trung tính / chưa rõ'


def characters(segments: list[Segment]) -> list[str]:
    return sorted({s.speaker for s in segments if s.kind=='dialogue' and s.speaker!='Chưa xác định'})


def project_db(path: str | Path):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(str(p))
    db.execute('PRAGMA journal_mode=WAL')
    db.executescript('''CREATE TABLE IF NOT EXISTS chapters (id TEXT PRIMARY KEY, source_hash TEXT NOT NULL, content TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS segments (chapter_id TEXT NOT NULL, seq INTEGER NOT NULL, start INTEGER NOT NULL, end INTEGER NOT NULL, kind TEXT NOT NULL, speaker TEXT NOT NULL, method TEXT NOT NULL, review TEXT NOT NULL, PRIMARY KEY(chapter_id,seq));
      CREATE TABLE IF NOT EXISTS voice_bindings (speaker TEXT PRIMARY KEY, voice TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS aliases (alias TEXT PRIMARY KEY, canonical TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS characters (name TEXT PRIMARY KEY, description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);''')
    # Additive migration: legacy rows retain their attribution-derived type.
    if 'subtype' not in {r[1] for r in db.execute('PRAGMA table_info(segments)')}:
        db.execute("ALTER TABLE segments ADD COLUMN subtype TEXT NOT NULL DEFAULT ''")
    from .story_feedback import ensure_schema
    ensure_schema(db)
    db.commit(); return db


def save_chapter(db, chapter_id: str, source: str, segments: list[Segment]):
    cursor=0
    for s in segments:
        if s.start!=cursor or not s.start<s.end<=len(source) or source[s.start:s.end]!=s.text:
            raise ValueError('Vị trí phân đoạn không khớp nội dung gốc')
        cursor=s.end
    if cursor!=len(source) or ''.join(s.text for s in segments)!=source:
        raise ValueError('Các đoạn không khớp nội dung gốc')
    digest=hashlib.sha256(source.encode('utf-8')).hexdigest()
    from .story_feedback import record_snapshot
    with db:
        previous=db.execute('SELECT source_hash FROM chapters WHERE id=?',(chapter_id,)).fetchone()
        if previous and previous[0]==digest:
            old_source,old_rows=load_chapter(db,chapter_id)
            if old_source==source:
                record_snapshot(db,chapter_id,source,old_rows,'previous_saved',version='unknown')
        record_snapshot(db,chapter_id,source,segments,'saved')
        db.execute('INSERT OR REPLACE INTO chapters VALUES (?,?,?)',(chapter_id,digest,source))
        db.execute('DELETE FROM segments WHERE chapter_id=?',(chapter_id,))
        from .story_structure import content_type
        db.executemany('INSERT INTO segments (chapter_id,seq,start,end,kind,speaker,method,review,subtype) VALUES (?,?,?,?,?,?,?,?,?)',
            [(chapter_id,i,s.start,s.end,s.kind,s.speaker,s.method,s.review,content_type(s)) for i,s in enumerate(segments)])


def load_chapter(db, chapter_id: str):
    row=db.execute('SELECT content FROM chapters WHERE id=?',(chapter_id,)).fetchone()
    if not row: raise KeyError(chapter_id)
    source=row[0]
    segments=[Segment(a,b,source[a:b],kind,speaker,method,review,subtype) for a,b,kind,speaker,method,review,subtype in
              db.execute('SELECT start,end,kind,speaker,method,review,subtype FROM segments WHERE chapter_id=? ORDER BY seq',(chapter_id,))]
    from .story_structure import content_type
    for seg in segments: seg.subtype=content_type(seg)
    if ''.join(s.text for s in segments)!=source: raise ValueError('Dữ liệu chương không nhất quán')
    return source,segments


def add_character(db, name: str, description: str = ''):
    name = name.strip()
    if not name or len(name)>100: raise ValueError('Tên nhân vật phải có 1–100 ký tự')
    with db:
        db.execute('INSERT INTO characters(name,description) VALUES (?,?)', (name, description.strip()))

def list_characters(db):
    return db.execute('SELECT name,description FROM characters ORDER BY name COLLATE NOCASE').fetchall()

def rename_character(db, old: str, new: str):
    new=new.strip()
    if not new or len(new)>100: raise ValueError('Tên nhân vật không hợp lệ')
    if old == new:return
    with db:
        db.execute('UPDATE characters SET name=? WHERE name=?',(new,old))
        db.execute('UPDATE segments SET speaker=? WHERE speaker=?',(new,old))
        db.execute('UPDATE aliases SET canonical=? WHERE canonical=?',(new,old))
        db.execute('UPDATE OR IGNORE voice_bindings SET speaker=? WHERE speaker=?',(new,old))
        db.execute('DELETE FROM voice_bindings WHERE speaker=?',(old,))

def delete_character(db, name: str):
    with db:
        db.execute('DELETE FROM characters WHERE name=?',(name,))
        db.execute("UPDATE segments SET speaker='Chưa xác định',review='pending',method='manual' WHERE speaker=?",(name,))
        db.execute('DELETE FROM voice_bindings WHERE speaker=?',(name,))
        db.execute('DELETE FROM aliases WHERE canonical=?',(name,))

def save_alias(db, alias: str, canonical: str):
    if not alias.strip() or not canonical.strip():raise ValueError('Biệt danh và tên chính không được trống')
    with db:db.execute('INSERT OR REPLACE INTO aliases VALUES (?,?)',(alias.strip(),canonical.strip()))

def apply_aliases(segments, aliases):
    for segment in segments:
        if segment.kind=='dialogue' and segment.speaker in aliases:
            segment.speaker=aliases[segment.speaker]
    return segments

def save_binding(db,speaker,voice):
    with db: db.execute('INSERT OR REPLACE INTO voice_bindings VALUES (?,?)',(speaker,voice))


def load_bindings(db):
    return dict(db.execute('SELECT speaker,voice FROM voice_bindings'))


def to_turns(segments, bindings, default_voice='__default__', unresolved='narrator'):
    """Produce audiobook without requiring AI attribution.

    unresolved: narrator (read with narrator voice), skip (explicitly omit),
    or error (strict mode). Source segments are not modified.
    """
    from .studio_sessions import Turn
    if unresolved not in ('narrator', 'skip', 'error'):
        raise ValueError('Chế độ lời thoại chưa xác định không hợp lệ')
    turns=[]
    for seg in segments:
        if not seg.text.strip():continue
        speaker=seg.speaker if seg.kind=='dialogue' else 'Người kể chuyện'
        if seg.kind=='dialogue' and speaker=='Chưa xác định':
            if unresolved=='error':
                raise ValueError('Còn lời thoại chưa xác định người nói; hãy gán thủ công hoặc đổi chế độ xuất.')
            if unresolved=='skip':continue
            speaker='Người kể chuyện'
        turns.append(Turn(speaker,seg.text,bindings.get(speaker,default_voice)))
    return turns


def ai_provider_request(provider, endpoint, model, api_key, prompt, timeout=35):
    """OpenAI-compatible and Gemini generateContent APIs; credentials never logged."""
    if provider == 'gemini':
        if not re.fullmatch(r'[a-zA-Z0-9._-]{1,100}',model):raise ValueError('Tên model Gemini không hợp lệ')
        url='https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent'
        body={'contents':[{'parts':[{'text':json.dumps(prompt,ensure_ascii=False)}]}],
              'generationConfig':{'temperature':0,'responseMimeType':'application/json'}}
        headers={'Content-Type':'application/json','x-goog-api-key':api_key}
    else:
        url=endpoint
        if not url.startswith('https://') and not url.startswith('http://127.0.0.1:') and not url.startswith('http://localhost:'):
            raise ValueError('API phải dùng HTTPS (trừ máy cục bộ).')
        body={'model':model,'temperature':0,'messages':[{'role':'system','content':'Identify dialogue speaker in Vietnamese fiction. JSON only.'},
              {'role':'user','content':json.dumps(prompt,ensure_ascii=False)}]}
        headers={'Content-Type':'application/json','Authorization':'Bearer '+api_key}
    req=Request(url,data=json.dumps(body).encode('utf-8'),headers=headers,method='POST')
    with urlopen(req,timeout=timeout) as response:payload=json.load(response)
    if provider=='gemini':
        raw=payload['candidates'][0]['content']['parts'][0]['text'].strip()
    else:raw=payload['choices'][0]['message']['content'].strip()
    if raw.startswith('```'):raw=re.sub(r'^```(?:json)?\s*|\s*```$','',raw)
    result=json.loads(raw)
    if not isinstance(result,dict):raise ValueError('AI không trả về JSON object')
    return result

def _retry_delay(exc, attempt, base=2.0, cap=60.0):
    """Respect Retry-After, otherwise exponential backoff with bounded jitter."""
    header = getattr(exc, 'headers', None)
    value = header.get('Retry-After') if header is not None else None
    if value:
        try:
            return min(cap, max(0.0, float(value)))
        except (ValueError, TypeError):
            from email.utils import parsedate_to_datetime
            from datetime import datetime, timezone
            try:
                dt=parsedate_to_datetime(value)
                return min(cap,max(0.0,(dt-datetime.now(timezone.utc)).total_seconds()))
            except (ValueError, TypeError, OverflowError):
                pass
    return min(cap,base*(2**attempt))*(0.75+random.random()*0.25)


def _resolve_batch(provider, endpoint, model, api_key, prompt, timeout, retries=3, sleeper=time.sleep):
    for attempt in range(retries+1):
        try:
            return ai_provider_request(provider,endpoint,model,api_key,prompt,timeout)
        except HTTPError as exc:
            if exc.code != 429 or attempt >= retries:
                raise
            sleeper(_retry_delay(exc,attempt))
    return {}


def resolve_unknown_with_api(source, segments, *, endpoint, model, api_key, provider='openai',
                             timeout=35, max_calls=30, batch_size=5, min_interval=2.0,
                             retries=3, sleeper=time.sleep):
    """Optional AI: batch ambiguous dialogue; never change original text.

    A 429 after retries raises a helpful error; earlier successful assignments remain
    in the supplied segment list. For production use run this in a background worker.
    """
    known=characters(segments)
    unknown=[i for i,s in enumerate(segments) if s.kind=='dialogue' and s.speaker=='Chưa xác định']
    batch_size=max(1,min(10,int(batch_size)))
    max_calls=max(0,int(max_calls))
    for offset in range(0,min(len(unknown),max_calls),batch_size):
        indices=unknown[offset:offset+batch_size]
        targets=[{'id':idx,'text':segments[idx].text,
                  'context':source[max(0,segments[idx].start-250):min(len(source),segments[idx].end+250)]}
                 for idx in indices]
        prompt={'known_characters':known,'targets':targets,
                'instruction':('Return JSON {"assignments":[{"id":integer,"speaker":string or null}]}. '
                               'Only use known characters; use null when uncertain. Never rewrite text.')}
        try:
            result=_resolve_batch(provider,endpoint,model,api_key,prompt,timeout,retries,sleeper)
        except HTTPError as exc:
            if exc.code==429:
                raise RuntimeError('API trả về 429: vượt giới hạn tốc độ hoặc quota. '
                                   'Các câu chưa xác định vẫn có thể gán thủ công hoặc dùng giọng kể chuyện.') from exc
            raise
        assignments=result.get('assignments',[])
        if isinstance(assignments,list):
            for item in assignments:
                if not isinstance(item,dict):continue
                idx=item.get('id');speaker=item.get('speaker')
                if type(idx) is int and idx in indices and isinstance(speaker,str) and speaker in known:
                    segments[idx].speaker=speaker
                    segments[idx].method='ai';segments[idx].review='suggested'
        if offset+batch_size < min(len(unknown),max_calls) and min_interval>0:
            sleeper(min_interval)
    return segments
