"""Local kinship evidence. Never treat a relative title as a global alias."""
import re
REL=r'(?:mẹ|cha|bố|anh trai|chị gái|em trai|em gái|ông nội|bà nội|ông ngoại|bà ngoại)'
PRON=r'(?:hắn|nàng|cậu|cô ấy|anh ấy)'
PAIR=re.compile(r'(?P<rel>'+REL+r')\s+(?P<owner>'+PRON+r')\s*,\s*',re.I)
TAG=re.compile(r'\s+(?:(?:khẽ|liền|lại|chậm rãi|bình thản|nghiêm túc|thấp giọng|lạnh giọng|mỉm cười)\s+){0,4}(?:nói(?: tiếp)?|hỏi|đáp|trả lời|quát|giục)\s*[:：]\s*$',re.I)

def enrich_relationships(rows, known, cancel=None, *, facts=None):
    from .story_unified import CharacterIndex, check_cancel, UNKNOWN, other_actor_tag
    from .story_memory import SCENE
    index=CharacterIndex(rows,known,cancel,facts=facts)
    if not index.pattern:return
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if not i or row.kind!='dialogue' or row.review=='confirmed' or row.method.startswith(('structure-','external-')) or row.method in {'manual','conflict'}:continue
        prev=rows[i-1]
        if prev.kind!='narration':continue
        body=prev.text[-1200:]
        if SCENE.search(body) or other_actor_tag(body):continue
        # Require explicit apposition and a speech tag in the same narration,
        # with a repeated identical relative+pronoun in the final sentence.
        clauses=[c.strip() for c in re.split(r'[.!?。！？;；\n]',body) if c.strip()]
        if len(clauses)<2:continue
        last=clauses[-1]
        m=re.match(r'('+REL+r')\s+('+PRON+r')',last,re.I)
        if not m or not TAG.fullmatch(last[m.end():]):continue
        key=tuple(v.casefold() for v in m.groups()); hits=set(); unsafe=False
        for clause in clauses[:-1]:
            p=PAIR.match(clause)
            if not p or (p['rel'].casefold(),p['owner'].casefold())!=key:
                unsafe=True;break
            name=index.pattern.match(clause,p.end())
            if not name or not clause[name.end():].startswith(',') or len(index.mentions(clause))!=1:
                unsafe=True;break
            hits.add(index.name(name))
        if unsafe or len(hits)!=1:continue
        speaker=next(iter(hits))
        if row.speaker not in {UNKNOWN,speaker}:row.speaker,row.method,row.review=UNKNOWN,'conflict','pending'
        elif row.speaker==UNKNOWN and row.method=='unknown':row.speaker,row.method,row.review=speaker,'context-relationship-local','suggested'
