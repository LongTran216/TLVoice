"""Conservative lexical comparison for review, not proof of correct speech."""
import unicodedata

POLICY = 'rc1012-boundary-aware-v1'
# Ignore sentence-ending presentation marks only; retain internal punctuation,
# signs, decimal points, apostrophes, combining marks and word boundaries.
_TERMINAL = '!?。！？…'


def review_text(text):
    value = ' '.join(unicodedata.normalize('NFC', text).lower().split())
    value = value.rstrip(_TERMINAL).rstrip()
    # A trailing period after a letter is usually sentence presentation;
    # keep numeric periods, initials and internal dots conservative.
    if value.endswith('.') and len(value) > 1 and value[-2].isalpha():
        value = value[:-1].rstrip()
    return value if any(ch.isalnum() for ch in value) else ''


def classify(original, candidate):
    old, new = review_text(original), review_text(candidate)
    if not new:
        return 'unknown'
    if old == new:
        return 'match'
    # Only label a possible addition if existing lexical material survives.
    # For space-delimited text require whole tokens; avoid treating changed
    # digits or punctuation as an insertion. Han text can have no spaces.
    def han(ch):
        return unicodedata.name(ch, '').startswith('CJK UNIFIED IDEOGRAPH')
    if old and len(new)>len(old):
        if all(han(ch) for ch in old+new) or (old.isalpha() and new.isalpha() and new.startswith(old)):
            a,b=old,new
        else:
            a,b=old.split(),new.split()
        if len(b)>len(a):
            it=iter(b)
            if all(any(x==token for x in it) for token in a):
                return 'addition'
    return 'change'


def temporal_content(reference, prediction):
    """Score text within connected temporal overlap components, including
    unmatched intervals. Unlike global CER, text cannot match across a gap.
    Broad bridging cues can still hide misalignment; not a word-level metric.
    """
    from .cue_alignment import normalized
    from .subtitle_benchmark import edit_distance
    rows=[]
    for side, cues in enumerate((reference,prediction)):
        for i,c in enumerate(cues):
            if not 0<=c.start_ms<c.end_ms:
                raise ValueError('Timecode không hợp lệ')
            rows.append((c.start_ms,c.end_ms,side,i,normalized(c.text)))
    rows.sort()
    groups=[]; edge=None
    for a,b,side,i,text in rows:
        if edge is None or a>=edge:
            groups.append([[],[]]); edge=b
        else:
            edge=max(edge,b)
        groups[-1][side].append(text)
    edits=chars=unmatched_ref=unmatched_pred=0
    for left,right in groups:
        a,b=''.join(left),''.join(right)
        chars+=len(a); edits+=edit_distance(a,b)
        unmatched_ref+=bool(a and not b); unmatched_pred+=bool(b and not a)
    return dict(policy='overlap_component_cer_v1',reference_chars=chars,edits=edits,
                cer=edits/chars if chars else None,components=len(groups),
                unmatched_reference_components=unmatched_ref,
                unmatched_prediction_components=unmatched_pred)
