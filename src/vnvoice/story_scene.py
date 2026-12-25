"""Bounded scene evidence. Only source-text anchors, never inferred labels."""
import re
from .story_subject import SUBJECT
from .story_actor import INTRO, PREFIX
from .story_global import ANCHORS
from .story_memory import SCENE, SPECIAL

# Explicit vocal reactions after a quote, unlike generic reactions (e.g. listening).
VOCAL = re.compile(r'\s+(?:(?:trong lòng|đột nhiên|không khỏi|vô cùng|tức giận|hưng phấn|kích động|lạnh lùng)\s+){0,3}(?:cười lớn|điên cuồng cười lớn|lẩm bẩm|lầm bầm|thầm nghĩ|thầm hỏi|tự nhủ|hét lên|kêu lên|thốt lên|càu nhàu)\b', re.I)
STATE = re.compile(r'^(?:giờ phút này,\s*)?(?:nội tâm|tinh thần|ánh mắt|sắc mặt|thần sắc|khóe miệng)\s+',re.I)
THOUGHT = re.compile(r'\b(?:thầm nghĩ|thầm hỏi|tự nhủ|nghĩ thầm|tự hỏi)\s*[:：]\s*$',re.I)
TAG = re.compile(r'\b(?:nói|hỏi|đáp|quát|mắng|thầm nghĩ|thầm hỏi|tự nhủ)\s*[:：]\s*$',re.I)
BLOCK = re.compile(r'\b(?:không|chưa|định|muốn|nghe)\s+(?:nói|hỏi|đáp|quát|mắng)\b|\b(?:nếu|nhưng|thế nhưng)\b',re.I)

def enrich_scene(text, rows, known, cancel=None, *, facts=None):
    from .character_director import _explicit_name
    def check(i):
        if i%128==0 and cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng phân tích truyện')
    from .story_registry import DiscoveryFacts
    if facts is None: facts = DiscoveryFacts.collect(rows, cancel)
    counts, intros = facts.counts, facts.introductions
    names={n.casefold():_explicit_name(n,known) for n in set(intros)|{n for n,c in counts.items() if c>=2}}
    names.update({r.speaker.casefold():r.speaker for r in rows if r.kind=='dialogue' and r.method in ANCHORS and r.speaker not in SPECIAL})
    names.update(known)
    names={k:v for k,v in names.items() if v and v not in SPECIAL}
    if not names:return
    pat=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in sorted(names,key=lambda n:(-len(n),n)))+r')(?!\w)',re.I)
    def identity(m):return names[m.group().casefold()]
    # Freeze evidence prior to enrichment. No transitive guesses.
    for i,r in enumerate(rows):
        check(i)
        if r.kind!='dialogue' or r.method!='unknown' or r.review=='confirmed':continue
        before=rows[i-1].text[-600:] if i and rows[i-1].kind=='narration' else ''
        after=rows[i+1].text[:400] if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        if SCENE.search(before) or SCENE.search(after):continue
        clause=re.split(r'[.!?。！？;；\n]',before.strip())[-1].strip()
        tag=TAG.search(clause); left=None; right=None
        if tag and not BLOCK.search(clause):
            lead=clause[:tag.start()]; state=STATE.match(lead)
            if state:
                m=pat.match(lead,state.end())
                if m and len({identity(x) for x in pat.finditer(lead)})==1 and not re.search(r'[,，]\s*(?:hắn|nàng|gã|cô gái|người kia)\b',lead,re.I):left=identity(m)
        # Quote followed by a named vocal reaction on same line. Reject a new
        # sentence's listener response, competing names and subsequent speech tag.
        if after and not after.startswith(('\r','\n')):
            body=after.lstrip(' ,，\t'); m=pat.match(body)
            if m:
                post=re.split(r'[.!?。！？;；\n]',body)[0]
                tail=body[m.end():]
                if (VOCAL.match(tail) or re.match(r'\s+trong lòng\s+[^.!?\n]{1,90}?(?:điên cuồng cười lớn|thầm nghĩ|tự nhủ)\b',tail,re.I)) and len({identity(x) for x in pat.finditer(post)})==1 and not re.search(r'[:：]|\b(?:nghe|sau khi|nghe xong|đáp lại)\b',post,re.I):right=identity(m)
        if left and right and left!=right:continue
        candidate=left or right
        if not candidate:continue
        # Competing explicit tag at preceding edge: do not overwrite uncertainty.
        if right and not left and tag:continue
        r.speaker=candidate; r.method='context-scene-thought' if left and THOUGHT.search(clause) else 'context-scene-evidence';r.review='suggested'
    # Explicit system recipient is a separate evidence channel: a direct reply
    # to a named player prompt, not a global default for all system-adjacent speech.
    prompt=re.compile(r"\bngười chơi\s+['‘’]([^'‘’\n]{1,80})['‘’]",re.I)
    question=re.compile(r'\bcó muốn\b[^?]{1,250}\?\s*["”」』]?\s*$',re.I)
    answer=re.compile(r'^(?:vâng|đồng ý|tiếp nhận|phải tiếp nhận chứ|không tiếp nhận|xem xét|tu luyện|không đồng ý)[.!?… ]*$',re.I)
    for i,r in enumerate(rows):
        check(i)
        if r.kind!='dialogue' or r.method!='unknown' or r.review=='confirmed':continue
        if not answer.fullmatch(r.text.strip().strip('"“”「」『』').strip()):continue
        j=i-1
        while j>=0 and rows[j].kind=='narration' and not rows[j].text.strip():j-=1
        if j<0:continue
        prior=rows[j]
        if prior.method!='structure-system' or not question.search(prior.text):continue
        matches={names.get(m[1].casefold()) for m in prompt.finditer(prior.text)}
        if len(matches)!=1 or None in matches:continue
        if r.start-prior.end>30 or SCENE.search(text[prior.end:r.start]):continue
        r.speaker=next(iter(matches));r.method='context-scene-system-reply';r.review='suggested'
