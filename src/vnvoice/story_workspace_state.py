"""Qt-independent story workspace lifecycle and document integrity helpers."""
from dataclasses import dataclass


class StaleStoryResult(RuntimeError):
    """A completed background operation must not overwrite another input."""


@dataclass(frozen=True)
class StoryTicket:
    serial: int
    revision: int
    context: tuple


class StoryRequestGate:
    """Main-thread admission token, independent of model and cache identities."""
    def __init__(self):
        self.revision=0
        self.serial=0
        self.active=None

    def invalidate(self):
        self.revision+=1

    def begin(self,context):
        if self.active is not None:raise RuntimeError('Tác vụ Truyện dài đang chạy')
        self.serial+=1
        self.active=StoryTicket(self.serial,self.revision,tuple(context))
        return self.active

    def require(self,ticket,context):
        if self.active is not ticket or ticket.revision!=self.revision or ticket.context!=tuple(context):
            raise StaleStoryResult('Nguồn hoặc chương đã thay đổi; không áp dụng kết quả cũ.')

    def release(self,ticket):
        if self.active is not ticket:return False
        self.active=None
        return True


def validate_partition(source,rows):
    """Validate span continuity and exact source before updating UI or saving."""
    pos=0
    for row in rows:
        if row.start!=pos or not row.start<row.end<=len(source) or row.text!=source[row.start:row.end]:
            raise ValueError('Vị trí phân đoạn không khớp nội dung gốc')
        pos=row.end
    if pos!=len(source):raise ValueError('Kết quả phân vai thiếu nội dung gốc')


def review_counts(rows):
    """Disjoint pending categories, excluding confirmed dialogue from pending."""
    from .story_dynamic_identity import is_provisional
    unknown=provisional=suggested=0
    for r in rows:
        if r.kind!='dialogue' or r.review=='confirmed':continue
        if not r.speaker or r.speaker=='Chưa xác định':unknown+=1
        elif is_provisional(r.speaker):provisional+=1
        else:suggested+=1
    return dict(unknown=unknown,provisional=provisional,suggested=suggested,
                pending=unknown+provisional+suggested)
