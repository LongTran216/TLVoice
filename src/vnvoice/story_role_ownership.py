"""RC409: explicit ownership and apposition in speech attribution.
Only named identities from the text index; never infer identity from a quote.
"""
import re
from .story_roles import _head, Roles

_TITLE = re.compile(r'^(?:nha hoàn|thiếu niên|thiếu nữ|đại tỷ|lão giả|ông lão|bà lão|trưởng lão|công tử|tiểu thư|gia chủ)\s+', re.I)
_OWNER = re.compile(r'^(?:giọng(?: nói)?|ngữ khí|lời nói(?: này)?)(?:\s+của)?\s+',re.I)
_BODY = re.compile(r'^(?:sắc mặt|vẻ mặt|thần sắc|khóe miệng)\s+',re.I)
_APPOS = re.compile(r'^,\s*(?:người (?:lớn|nhỏ) tuổi hơn(?: một chút)?|người đứng bên cạnh)\s*,\s*',re.I)
_SPEECH = re.compile(r'^(?:(?:khẽ|lại|liền|thành thật|nghiêm mặt|lạnh nhạt|nhàn nhạt|bất giác|không nhịn được|vội vàng|cười như không cười|trầm ngâm|buột miệng|lớn tiếng|tức giận|lạnh lùng|thản nhiên|nhẹ giọng)\s+){0,5}(?:nói(?: tiếp| giọng quái gở)?|hỏi|đáp|trả lời|lên tiếng(?: trước)?|mở lời|buột miệng)(?=$|[,，])',re.I)
_VOICE = re.compile(r'^(?:(?:rõ ràng|hiển nhiên|vẫn|có chút|vô cùng|rất|đã|lại)\s+){0,5}(?:tức giận|nghẹn ngào|lạnh lùng|trầm thấp|nhàn nhạt|tràn ngập|run rẩy|không vui|trong trẻo|nặng nề)(?=$|[,，\s])',re.I)
_POSSESSIVE = re.compile(r'^(?:có chút khó coi|trở nên khó coi|âm trầm|tái nhợt|nở một nụ cười khổ)\s*,\s*ngữ khí\s+(?:không vui|lạnh lùng|nặng nề|bình tĩnh)$',re.I)

def ownership(clause,index,*,after=False):
    clause=clause.strip()
    if not clause or len(clause)>400:return None
    title=_TITLE.match(clause)
    owner=_OWNER.match(clause)
    body=_BODY.match(clause)
    p=title or owner or body
    name,tail=_head(clause[p.end():] if p else clause,index)
    if not name:return None
    if owner:
        if after and _VOICE.match(tail):
            return Roles(name,pattern='voice-owner')
        return None
    if body:
        if not after and _POSSESSIVE.fullmatch(tail):return Roles(name,pattern='body-voice-owner')
        return None
    appos=_APPOS.match(tail)
    if appos:tail=tail[appos.end():]
    elif not title:return None
    if _SPEECH.fullmatch(tail):return Roles(name,pattern='named-apposition')
    return None

