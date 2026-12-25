"""Independent, bounded identity evidence for explicit named voice constructions.
No global kinship inference, turn alternation, or promotion of inferred labels.
"""
import re

# Capitalization is verified by the known identity index, not this regex.
# Match a known identity directly, avoiding greedy captures of manner words.
PREFIX = re.compile(r'(?:giọng(?: nói)?(?: [^\W\d_]+){0,3} của|giọng(?: nói)?)\s+',re.I)
TAIL = re.compile(r'\s*(?:(?:rất |vẫn )?(?:bình thản|lạnh lùng|trầm thấp|dịu dàng|nghiêm túc|thản nhiên|lạnh nhạt|khàn khàn|vang lên|truyền đến)\s*)?[:：]\s*',re.I)
APPOSITION = re.compile(r'(?:mẹ hắn|bố hắn|cha hắn|mẹ nàng|cha nàng|bố nàng|anh trai hắn|chị gái hắn|em gái hắn|em trai hắn)\s*,\s*',re.I)
TAG = re.compile(r'\s*,\s*(?:(?:khẽ|chậm rãi|thản nhiên|bình thản|nghiêm túc|lạnh lùng)\s+){0,3}(?:nói|hỏi|đáp|trả lời|quát|giục)\s*[:：]\s*',re.I)

def enrich_identity(rows, known, cancel=None, *, facts=None):
    from .story_unified import CharacterIndex, check_cancel, other_actor_tag
    index=CharacterIndex(rows,known,cancel,facts=facts)
    if not index.pattern:return
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if not i or row.kind!='dialogue' or row.review=='confirmed' or row.method.startswith(('structure-','external-')) or row.method in {'manual','conflict'}:continue
        prev=rows[i-1]
        if prev.kind!='narration' or other_actor_tag(prev.text):continue
        clause=re.split(r'[.!?。！？;；\n]',prev.text[-500:].strip())[-1].strip()
        hits=set()
        for prefix,tail in ((PREFIX,TAIL),(APPOSITION,TAG)):
            p=prefix.match(clause)
            if not p:continue
            m=index.pattern.match(clause,p.end())
            if m and tail.fullmatch(clause[m.end():]):hits.add(index.name(m))
        if len(hits)>1 or (hits and row.speaker!='Chưa xác định' and row.speaker not in hits):
            row.speaker,row.method,row.review='Chưa xác định','conflict','pending'
        elif hits and row.speaker=='Chưa xác định' and row.method=='unknown':
            row.speaker,row.method,row.review=next(iter(hits)),'context-identity-voice','suggested'
