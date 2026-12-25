"""Bounded dialogue memory: only independent textual anchors, never inferred chains."""
import re
from .story_subject import SUBJECT
from .story_structure import row_narrative_evidence
from .story_actor import PREFIX, END_TAG, SPEAK, THOUGHT

UNKNOWN = 'Chưa xác định'
SPECIAL = {UNKNOWN, 'Hệ thống', 'Hiệu ứng âm thanh', 'Người kể chuyện'}
REACTION = re.compile(r'\s+(?:trong lòng\s+)?(?:ngây người|choáng váng|đờ ra|giật mình|sững sờ|lắc đầu|cười lớn|điên cuồng cười|suýt nữa cười|kinh hãi|hưng phấn|tim đập|thở dài)\b', re.I)
PRONOUN_TAG = re.compile(r'^(?:hắn|nàng|y|cô ấy|anh ấy|gã|lão)\s+(?:[^.!?\n]{0,100}\s)?(?:nói|hỏi|đáp|lẩm bẩm|lầm bầm|thầm nghĩ|tự nhủ)\s*[:：]\s*$',re.I)
SCENE = re.compile(r'(?im)^\s*(?:chương\s+\d+[^\n]*|\*{3,}|-{3,})\s*$|\b(?:mấy ngày sau|ba ngày sau|sáng hôm sau|ở một nơi khác)\b',re.I)

def enrich_memory(text, rows, known, cancel=None, *, facts=None):
    from .character_director import _explicit_name
    from .story_registry import DiscoveryFacts
    if facts is None: facts = DiscoveryFacts.collect(rows, cancel)
    counts = facts.counts
    names={n.casefold():_explicit_name(n,known) for n,c in counts.items() if c>=2}
    names.update(known)
    names.update({r.speaker.casefold():r.speaker for r in rows if r.kind=='dialogue' and r.method in {'rule','context-compound','context-actor-intro','context-actor-tag','context-actor-post'} and r.speaker not in SPECIAL and r.speaker.casefold() not in known})
    names={k:v for k,v in names.items() if v and v not in SPECIAL}
    if not names:return
    pat=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(names,key=lambda n:(-len(n),n)))+r')(?!\w)',re.I)
    def name(m):return names[m.group().casefold()]
    def reaction(body):
        # Same-line postposed reaction only; a new paragraph may be a different actor.
        if not body or body.startswith(('\n','\r')):return None
        body=body.lstrip(' ,，\t'); m=pat.match(body)
        if not m or not REACTION.match(body[m.end():]):return None
        clause=re.split(r'[.!?。！？;；\n]',body)[0]
        if len({name(x) for x in pat.finditer(clause)})!=1 or ':' in clause:return None
        return name(m)
    # Freeze textual evidence; no newly inferred role can act as an anchor.
    anchors={i:r.speaker for i,r in enumerate(rows) if r.kind=='dialogue' and r.method in {'rule','context-compound','context-actor-tag','context-actor-post','context-actor-intro'} and r.speaker not in SPECIAL}
    for i,r in enumerate(rows):
        if i%128==0 and cancel is not None and cancel.is_set():raise InterruptedError('Đã dừng phân tích truyện')
        if r.kind!='dialogue' or r.method!='unknown' or r.speaker!=UNKNOWN:continue
        prev=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        nxt=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        if SCENE.search(prev) or SCENE.search(nxt):continue
        # Independent explicit speech tag: allow long same-subject clauses, but
        # reject additional named actors, negation, and conditional speech.
        clause=re.split(r'[.!?。！？;；\n]',prev.strip())[-1].strip()
        tag=END_TAG.search(clause)
        if tag and not re.search(r'\b(?:không|chưa|định|muốn|nếu|nghe)\s+(?:nói|hỏi|đáp|mắng|quát)\b',clause,re.I):
            lead=PREFIX.sub('',clause[:tag.start()].strip())
            # A discourse clause can precede the subject (e.g. Nghe tiếng ...,
            # La Thiên ...); require a unique named mention in the whole clause.
            parts=[PREFIX.sub('',p.strip()) for p in lead.split(',')]
            hits=[m for p in parts if (m:=pat.match(p)) and re.match(r'\s+(?:nuốt|chuyển|thì|cân nhắc|đưa|hấp tấp|nhếch|đột nhiên|khẽ|trầm|hưng phấn|bất giác|cười|lẩm bẩm|thầm|quay|nhìn|đứng|gật|lắc|trong lòng|tim|lạnh lùng|tức giận)\b',p[m.end():],re.I)]
            people={name(m) for m in pat.finditer(clause)}
            if hits and len(people)==1 and name(hits[-1]) in people:
                candidate=name(hits[-1]); post=reaction(nxt)
                if not post or post==candidate:
                    r.speaker,r.method,r.review=candidate,('context-memory-thought' if THOUGHT.fullmatch(tag[1]) else 'context-memory-tag'),'suggested';continue
        candidate=reaction(nxt)
        if candidate:
            # Reject explicit incompatible preceding speaker or named focus.
            matches=list(SUBJECT.finditer(prev[-500:])); focus=names.get(matches[-1][1].casefold()) if matches else None
            if focus and focus!=candidate:continue
            r.speaker,r.method,r.review=candidate,'context-memory-reaction','suggested';continue
        # Resolve a speech pronoun only from a unique nearby named actor and
        # the same pronoun gender form; no arbitrary alternating speakers.
        clauses=re.split(r'[.!?。！？;；\n]',prev.strip())
        if len(clauses)<2 or not PRONOUN_TAG.fullmatch(clauses[-1].strip()):continue
        lead='.'.join(clauses[-4:-1]).strip()
        if len(lead)>450 or SCENE.search(lead):continue
        subjects=list(SUBJECT.finditer(lead)); people={name(m) for m in pat.finditer(lead)}
        if len(people)!=1 or not subjects:continue
        candidate=names.get(subjects[-1][1].casefold())
        if candidate not in people:continue
        # Gender is not inferable from name. Reject inconsistent explicit pronouns.
        pron=clauses[-1].strip().split()[0].casefold()
        other=r'\b(?:nàng|cô ấy|cô ta)\b' if pron in {'hắn','y','gã','lão','anh'} else r'\b(?:hắn|anh ấy|anh ta|gã|lão)\b'
        if re.search(other,lead,re.I) or not re.search(r'\b'+re.escape(pron)+r'\b',lead,re.I):continue
        r.speaker,r.method,r.review=candidate,'context-memory-pronoun','suggested'
    # Bridge a short untagged quotation between two independent same-speaker
    # anchors only with no narrative event, question or scene break between them.
    turns=[i for i,r in enumerate(rows) if r.kind=='dialogue']
    for j in range(1,len(turns)-1):
        if j%128==0 and cancel is not None and cancel.is_set():raise InterruptedError('Đã dừng phân tích truyện')
        a,i,b=turns[j-1:j+2]; r=rows[i]
        if r.method!='unknown' or r.speaker!=UNKNOWN or a not in anchors or b not in anchors or anchors[a]!=anchors[b]:continue
        gap=text[rows[a].end:r.start]; tail=text[r.end:rows[b].start]
        if gap.strip() or not tail.strip() or len(tail)>100 or SCENE.search(tail):continue
        m=pat.match(tail.strip())
        if not m or name(m)!=anchors[a] or not re.fullmatch(r'\s+(?:nói tiếp|tiếp tục nói|lại nói)\s*[:：]\s*',tail.strip()[m.end():]):continue
        if '?' in rows[a].text or '?' in r.text:continue
        r.speaker,r.method,r.review=anchors[a],'context-memory-bridge','suggested'
