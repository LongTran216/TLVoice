"""Bounded quote perspective evidence; never infer identity from quote contents."""
import re
from .story_unified import check_cancel

MENTAL = re.compile(r'\b(?:thầm nghĩ|nghĩ thầm|tự nhủ|trong lòng (?:thầm )?(?:nghĩ|tự hỏi)|thầm tự hỏi|thầm suy nghĩ)\s*[:：,，]\s*$',re.I)
AFTER = re.compile(r'^\s*(?:[,，]\s*)?(?:ý nghĩ (?:này|đó|ấy)|nghi vấn (?:này|đó|ấy)|suy nghĩ (?:này|đó|ấy))\s+(?:vừa |chợt |đột nhiên )?(?:lóe lên|hiện lên|nảy ra)\b',re.I)
POST = re.compile(r'^\s*[,，]?\s*(?P<subject>[^.!?;:\n,]{1,65}?)\s+(?:không khỏi\s+)?(?:thầm nghĩ|nghĩ thầm|tự nhủ|tiếc nuối nghĩ|thầm tự hỏi)\s*[.!?。！？]',re.I)
BLOCK = re.compile(r'\b(?:không|chẳng|chưa|định|muốn|suýt|giả vờ)\s+(?:hề\s+|từng\s+)?(?:thầm\s+)?(?:nghĩ|tự nhủ|tự hỏi)\b',re.I)
SPEECH = re.compile(r'\b(?:nói|hỏi|đáp|quát|hét|trả lời|lên tiếng)\s*[:：,，]\s*$',re.I)

def enrich_perspective(rows,index,cancel=None,*,resolve_owner=False):
    """Set independent subtype only. Preserve all speaker/review/method values.

    A backward thought tag must refer to this quote, not introduce the next.
    An anaphoric thought description may cross a paragraph break; explicit
    named post-tags may cross one line break, never a blank paragraph. Conflicting speech wins abstention.
    """
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if row.kind!='dialogue' or row.review=='confirmed' or row.method.startswith(('structure-','external-')) or row.method in {'manual','conflict'}:continue
        before=rows[i-1].text[-500:] if i and rows[i-1].kind=='narration' else ''
        after=rows[i+1].text[:500] if i+1<len(rows) and rows[i+1].kind=='narration' else ''
        lead=re.split(r'[.!?。！？;；\n]',before.rstrip())[-1]
        mental=bool(MENTAL.search(lead) and not BLOCK.search(lead) and not re.search(r"\b(?:nếu|giả sử)\b",lead,re.I))
        retrospective=bool(AFTER.match(after))
        post=POST.match(after) if not re.match(r"^[ \t]*\r?\n[ \t]*\r?\n",after) else None
        named=bool(post and index.pattern and index.pattern.fullmatch(post['subject'].strip()))
        if named and row.speaker not in ('Chưa xác định',index.names.get(post['subject'].strip().casefold())):continue
        if (retrospective or named) and SPEECH.search(lead):continue
        if mental or retrospective or named:row.subtype='thought'
        # Only a named, actual backward thought tag supplies an owner. A
        # descriptive reference to a thought alone is not identity evidence.
        if resolve_owner and named and row.speaker=='Chưa xác định' and row.method=='unknown':
            owner=index.names.get(post['subject'].strip().casefold())
            if owner:
                row.speaker,row.method,row.review=owner,'context-thought','suggested' 
