"""Conservative paragraph subject evidence, independent of LLM and imported roles."""
import re
from .story_structure import row_narrative_evidence

# Discover repeated names at grammatical subject positions, not arbitrary mentions.
NAME = r'[A-ZÀ-Ỹ][a-zà-ỹ]+(?:[ \t]+[A-ZÀ-Ỹ][a-zà-ỹ]+){1,3}'
ACTION = r'(?:trợn|choáng|nhắm|mở|khẽ|cố|đứng|ngồi|lắc|gật|cười|thở|nhìn|quay|trừng|đột nhiên|trong lòng|vô thần|ngây|ngẩn|âm thầm|lạnh lùng|tức giận|nghĩ|nói|hỏi|đáp|quát|mắng|lẩm bẩm|hừ|kêu|vươn|siết|bước|chạy|đi|dùng|nhếch|không khỏi|tim|nghe|thấy|cảm|rất|vẫn|liền|lại|chợt|một cước|một bên)'
SUBJECT = re.compile(r'(?:^|[.!?\n])\s*(?:Sau đó, |Chợt, |Lúc này, |Trong lúc này, |Kinh ngạc qua đi, )?('+NAME+r')\s+(?='+ACTION+r'\b)',re.M)
TAG = re.compile(r'(?:nói|hỏi|đáp|quát|mắng|lẩm bẩm|lầm bầm|tán thưởng|thầm nghĩ|tự hỏi|tự nhủ|thầm hỏi|thầm trả lời|hét|thốt lên)\s*[:：,]?\s*$')
THINK = re.compile(r'(?:thầm nghĩ|tự hỏi|tự nhủ|thầm hỏi|thầm trả lời)\s*[:：,]?\s*$')
FOCUS = re.compile(r'(?:choáng váng|ngây dại|ngây người|sững sờ|đờ ra|há hốc mồm|lẩm bẩm|kinh ngạc|giật mình|trợn tròn|khó hiểu)')
BREAK = re.compile(r'(?m)^\s*(?:\*{3,}|-{3,}|Chương\s+\d+)\s*$')

def enrich(text, rows, known, cancel=None, *, facts=None):
    from .character_director import _explicit_name
    from .story_registry import DiscoveryFacts
    if facts is None: facts = DiscoveryFacts.collect(rows, cancel)
    counts={n:c for n,c in facts.counts.items() if _explicit_name(n,{})}
    names={n for n,c in counts.items() if c>=2}
    names.update(n for n in known.values() if n)
    names.update(s.speaker for s in rows if s.kind=='dialogue' and s.method in ('rule','context-compound','context-thought') and s.speaker!='Chưa xác định')
    if not names:return
    pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(names,key=lambda n:(-len(n),n)))+r')(?!\w)')
    # Limit context to preceding narration, or the nearest anchored narration for consecutive quotes.
    focus=None; focus_end=0
    independent_index=None
    for i,s in enumerate(rows):
        if i%128==0 and cancel is not None and cancel.is_set():raise InterruptedError('Đã dừng phân tích truyện')
        if s.kind=='narration':
            body=row_narrative_evidence(s).strip()
            if not body:
                # A newline is not a speaker switch, but a previous speech tag
                # does not independently own the next paragraph's quotation.
                if '\n' in s.text or '\r' in s.text:focus=None
                continue
            focus=None
            if BREAK.search(body):continue
            tail=body[-1000:]
            anchors=list(SUBJECT.finditer(tail))
            anchors=[m for m in anchors if m[1] in names]
            if not anchors:continue
            a=anchors[-1]; name=a[1]; clause=tail[a.start(1):]
            mentions=set(pattern.findall(clause))
            # A second name can be an object, but only permit this for explicit tags
            # with no intervening sentence or new named subject after a comma.
            # A switch between explicit masculine/feminine pronouns is not a
            # continuous subject, even when only one proper name was discovered.
            if re.search(r'\b(?:hắn|gã|anh ấy|anh ta)\b',clause,re.I) and re.search(r'\b(?:nàng|cô ấy|cô ta)\b',clause,re.I):continue
            if TAG.search(clause) and (len(mentions)==1 or (not re.search(r'[.!?]',clause) and not re.search(r',\s*(?:'+NAME+r')\s',clause))):
                focus=(name,'context-subject-thought' if THINK.search(clause) else 'context-subject-tag');focus_end=s.end
            elif len(mentions)==1 and FOCUS.search(clause) and len(clause)<=450:
                focus=(name,'context-scene-focus');focus_end=s.end
            continue
        if s.method.startswith('structure-'):
            focus=None;continue
        if s.speaker!='Chưa xác định' or s.method!='unknown':
            # Never propagate an existing inferred or conflicting label.
            focus=None;continue
        if focus and s.start-focus_end<=240:
            # An explicit postposed different named subject blocks this heuristic.
            after=(row_narrative_evidence(rows[i+1])[:180].lstrip() if i+1<len(rows) and rows[i+1].kind=='narration' else '')
            post=SUBJECT.match(after)
            if post and post[1]!=focus[0]:continue
            # A previous quote is not a fresh subject anchor. Before carrying
            # focus over a quote boundary, check the independently named post tag.
            # Let the later explicit-evidence pass resolve it rather than creating
            # an artificial conflict with this weaker carry-over hypothesis.
            if i>=2 and rows[i-1].kind=='narration' and not rows[i-1].text.strip() and rows[i-2].kind=='dialogue':
                from .story_coreference import explicit_post
                from .story_unified import CharacterIndex
                if not independent_index:
                    independent_index=CharacterIndex(rows,known,cancel,facts=facts,include_anchors=False)
                following=row_narrative_evidence(rows[i+1]) if i+1<len(rows) and rows[i+1].kind=='narration' else ''
                owner=explicit_post(following,independent_index)
                if owner and owner!=focus[0]:
                    focus=None
                    continue
            s.speaker,s.method=focus;s.review='suggested'
            # One source tag owns one immediate turn. Same-paragraph runs are
            # handled later by the shared quote-continuity vetoes.
            focus=None
