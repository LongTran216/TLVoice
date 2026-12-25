"""Conservative addressed-question solver using independent textual anchors.
Never propagate inferred replies or infer alternating speakers by parity.
"""
import re
from .story_unified import CharacterIndex, direct_before, check_cancel, UNKNOWN
from .story_memory import SCENE, SPECIAL

# Require an explicit vocative, not merely a name mentioned in a question.
VOCATIVE = re.compile(r'^\s*[,，]?\s*(?:ơi\s*)?[,，]\s*')
REPLY = re.compile(r'^(?:vâng|dạ|ừ|ừm|đúng|phải|không|chưa|rồi|được|tất nhiên|ta|tôi|con|đệ|thuộc hạ|bẩm|thưa)(?=\W|$)', re.I)

def solve_addressed(text, rows, known, cancel=None, *, facts=None):
    index = CharacterIndex(rows, known, cancel, facts=facts)
    if not index.pattern:
        return
    turns = [i for i,r in enumerate(rows) if r.kind == 'dialogue']
    for j in range(len(turns)-2):
        check_cancel(cancel,j)
        a,b,c = (rows[i] for i in turns[j:j+3])
        if a.speaker in SPECIAL or c.speaker != a.speaker or b.speaker != UNKNOWN or b.method != 'unknown' or b.review == 'confirmed':
            continue
        if any(r.method.startswith(('structure-', 'external-')) or 'thought' in r.method for r in (a,b,c)):
            continue
        q = a.text.strip().strip('“”「」『』«»"').strip()
        reply = b.text.strip().strip('“”「」『』«»"').strip()
        if not q.endswith(('?', '？')) or '?' in reply or '？' in reply or not REPLY.match(reply):
            continue
        gap = text[a.end:b.start]; tail = text[b.end:c.start]
        if gap.strip() or len(gap)>12 or len(tail)>150 or SCENE.search(tail):
            continue
        # Both flanking turns must have explicit textual evidence, independently of their labels.
        ai = turns[j]; before = rows[ai-1].text[-1000:] if ai and rows[ai-1].kind == 'narration' else ''
        if SCENE.search(before): continue
        left = direct_before(before,index); right = direct_before(tail,index)
        if left != (a.speaker,False) or right != (a.speaker,False): continue
        # No unrelated action or intervening sentence before the next explicit tag.
        if re.search(r'[.!?。！？;；]',tail): continue
        m = index.pattern.match(q)
        if not m or not VOCATIVE.match(q[m.end():]): continue
        recipient = index.name(m)
        if recipient == a.speaker or index.mentions(q) != {recipient}: continue
        b.speaker,b.method,b.review = recipient,'context-sequence-vocative','suggested'
