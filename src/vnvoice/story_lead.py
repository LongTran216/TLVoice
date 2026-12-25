"""Bounded colon-led attribution: explicit actor, not name proximity."""
import re
from .story_roles import _head, Roles

_ACTION = re.compile(r'(?:dừng bước xoay người lại|mang theo nụ cười giả tạo|cười quỷ dị|hít vào một ngụm khí lạnh|kéo lại|xua tay|phất tay|nhún vai|lắc đầu|thở dài|cười khổ|cười lạnh|có chút khó tin|tức đến nổ phổi|sắc mặt tái nhợt|giọng không mặn không nhạt|giọng nói không mặn không nhạt|ngữ khí không vui|âu yếm nhắc nhở|ân cần nhắc nhở|nhắc nhở|an ủi|cảnh cáo|giải thích|chất vấn|phản bác|hỏi han|nghiêm mặt nói|mỉm cười nói)',re.I)
_MOD = re.compile(r'^(?:(?:khẽ|liền|lại|vội|vội vàng|thản nhiên|lạnh lùng|nhẹ nhàng|bất giác|đột nhiên)\s+){0,3}',re.I)

def lead_roles(clause,index):
    clause=clause.strip()
    if not clause.endswith((':','：')) or len(clause)>300 or '\n' in clause:return None
    actor,tail=_head(clause[:-1],index)
    if not actor:return None
    parts=re.split(r'[,，]\s*',tail)
    if not 1<=len(parts)<=3:return None
    if not all(_ACTION.fullmatch(_MOD.sub('',p.strip())) for p in parts):return None
    # A colon is the explicit quotation boundary. Never use this grammar
    # for retrospective tags, arbitrary gaze, or a named target.
    return Roles(actor,pattern='colon-action-lead')
