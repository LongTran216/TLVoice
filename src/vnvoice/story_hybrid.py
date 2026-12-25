"""RC419: independent, target-scoped evidence for optional local LLM review.
A model's verbatim citation is necessary, not sufficient. No prior prediction
or name in a different quote is proof of the current speaker.
"""
from .story_clause import before_roles, post_roles
from .story_structure import content_type
from .story_unified import UNKNOWN


def scoped_support(rows, i, index):
    """Return independent roles and their exact adjacent narration windows."""
    if content_type(rows[i]) != 'dialogue':
        return {}, False
    left = rows[i-1].text if i and rows[i-1].kind == 'narration' else ''
    right = rows[i+1].text if i+1 < len(rows) and rows[i+1].kind == 'narration' else ''
    # Use the same bounded grammar as the main parser, on complete boundaries.
    a = before_roles(left, index) if left else None
    b = post_roles(right, index) if right else None
    if a and b and a.speaker != b.speaker:
        return {}, True
    out = {}
    if a:
        clause = left.rstrip().rsplit('\n', 1)[-1].strip()
        out.setdefault(a.speaker, []).append(clause)
    if b:
        import re
        m = re.match(r'^([^.!?。！？:：;；]{1,400})[.。]', right[:501].lstrip(' \t\r\n').split('\n',1)[0])
        if m:
            out.setdefault(b.speaker, []).append(m[0])
    return out, False


def supports_citation(name, evidence, support):
    # Citation must be contained in the actual attribution clause and include
    # the complete clause (apart from trailing punctuation/whitespace).
    if not isinstance(evidence, str):
        return False
    normalized = evidence.strip().rstrip('.。:：').strip()
    return bool(normalized and any(normalized == s.strip().rstrip('.。:：').strip()
                                   for s in support.get(name, ())))
