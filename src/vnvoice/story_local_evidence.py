"""Bounded independent evidence from Vietnamese postposed speech/action tags.
Only same-paragraph bridges, no alternating-turn or protagonist fallback.
"""
import re
from .story_structure import row_narrative_evidence
from .story_subject import NAME
from .story_memory import SPECIAL

# Exact grammatical forms, not arbitrary text containing a speech verb.
MANNER = r'(?:khẽ|chậm rãi|thành thật|thản nhiên|bình thản|nghiêm mặt|nghiêm túc|thấp giọng|lạnh giọng|giận dữ|ngạc nhiên|lo lắng|mừng rỡ|không nhịn được|không khỏi|thuận miệng|vội vàng|hờ hững|lạnh lùng|cười khẩy|mỉm cười|cười lạnh|cười khổ|cười nhạt|gật đầu|lắc đầu|thở dài|nhíu mày|cố nén|đột nhiên|liền|lại)'
VERB = r'(?:nói giọng bình thản|nói tiếp|nói|hỏi|đáp lời|đáp|trả lời|giục|thúc giục|quát|mắng|hét|kêu lên|lên tiếng|thốt lên|thầm nghĩ|tự nhủ)'
TAG = rf'(?:{MANNER}[ \t]+){{0,5}}{VERB}'
REACTION = r'(?:đầu cũng không ngẩng lên|không thèm quay đầu lại|cúi đầu mặc quần áo|bật người ngồi thẳng dậy|bước nhanh tới đón|sa sầm mặt|bĩu môi|lắc đầu|gật đầu|nhún vai|thở dài|cau mày|nhíu mày|cười khổ|cười lạnh|mỉm cười|tức đến xanh mặt)'
# Require bounded complete sentence or explicit introduction, not next actor.
POST = re.compile(rf'^[ \t,，]*(?P<name>{NAME})[ \t]+(?P<tag>{TAG}|{REACTION})[ \t]*(?P<stop>[.!?。！？])')
PRE = re.compile(rf'^(?P<name>{NAME})[ \t]+(?P<tag>{TAG})[ \t]*[:：][ \t]*$')
# A postposed tag immediately followed by a second quotation on the same line.
BRIDGE = re.compile(rf'^[ \t,，]*(?P<name>{NAME})[ \t]+(?P<tag>{TAG})[ \t]*[.!?。！？][ \t]*$')
THOUGHT = re.compile(r'\b(?:thầm nghĩ|tự nhủ)\b',re.I)

def enrich_local(rows,known,cancel=None):
    from .character_director import _explicit_name
    from .story_unified import other_actor_tag,check_cancel
    # Freeze evidence from text, independent of inferred labels.
    def candidate(match):
        if not match:return None
        name=_explicit_name(match['name'],known)
        if not name or name in SPECIAL:return None
        return name, bool(THOUGHT.search(match['tag']))
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind!='dialogue' or row.review=='confirmed' or row.method.startswith(('structure-','external-')) or row.method in {'manual','conflict'}:continue
        before=row_narrative_evidence(rows[i-1]) if i and rows[i-1].kind=='narration' else ''
        after=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        if other_actor_tag(before):continue
        clause=re.split(r'[.!?。！？;；\n]',before.strip()[-500:])[-1].strip()
        left=candidate(PRE.fullmatch(clause))
        # A same-line bridge is direct textual evidence for both adjacent quotes.
        if i>=2 and rows[i-2].kind=='dialogue' and not rows[i-2].method.startswith('structure-'):
            left=left or candidate(BRIDGE.fullmatch(before))
        post=POST.match(after[:500])
        # A listener reaction between quotes is not evidence for the earlier speaker.
        # Do not override an existing attribution using reaction-only evidence.
        if post and re.fullmatch(REACTION,post['tag']):
            if row.speaker!='Chưa xác định' or (i+2<len(rows) and rows[i+2].kind=='dialogue' and not after[post.end():].strip() and '\n' not in after):
                post=None
        right=candidate(post)
        hits={x[0] for x in (left,right) if x}
        if len(hits)>1 or (hits and row.speaker!='Chưa xác định' and row.speaker not in hits):
            row.speaker,row.method,row.review='Chưa xác định','conflict','pending'
        elif hits and row.speaker=='Chưa xác định':
            row.speaker=next(iter(hits));row.method='context-local-thought' if any(x[1] for x in (left,right) if x) else 'context-local-tag';row.review='suggested'
