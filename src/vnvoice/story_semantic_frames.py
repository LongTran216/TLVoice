"""RC1066 F: source-grounded grammatical frames, not a general NLP parser.

A finite clause head owns subsequent closed action/state predicates. Objects
of gaze/gesture are typed separately. Unknown clauses terminate the proof.
All offsets refer to the original masked narration; no predicted roles used.
"""
from dataclasses import dataclass
import re
from .story_unified import check_cancel
from .story_structure import content_type
from .story_memory import SCENE
from .story_scene_memory import _BREAK

@dataclass(frozen=True)
class Frame:
    actor: str
    start: int
    end: int
    rule: str
    objects: tuple[str,...] = ()

# A closed lexicon intentionally excludes perception of another's speech,
# hypothetical events, negation of speech, and arbitrary subordinate clauses.
_MOD = r'(?:(?:rồi|sau đó|liền|lại|lập tức|bỗng nhiên|đột nhiên|khẽ|hơi|nhẹ nhàng|nhanh chóng|vội vàng|rất|vô cùng|chậm rãi|thản nhiên|lạnh lùng|lạnh giọng|trầm giọng|thấp giọng|lớn tiếng|nặng nề|tức giận|giận dữ|hưng phấn|kích động|kinh ngạc|cảm kích|cảm khái|chân thành|chăm chú|ngây ngô|vui vẻ|đắc ý|khinh thường|nghiêm túc|trịnh trọng|hảo tâm|quan tâm|ôn nhu|u ám|âm lãnh|âm u|tinh nghịch|dịu dàng|bất đắc dĩ|khúm núm|phẫn nộ|quở trách|trực tiếp|không chút do dự|trong lòng|nội tâm|âm thầm|thầm|mặc niệm|ngược lại|cười hì hì|cười đắc ý|cười lạnh|cười nhạt|cười khổ|cười dâm tà|cười|lẩm bẩm)\s+){0,8}'
_SPEECH = re.compile(_MOD+r'(?:nói(?: tiếp| ngay| thẳng| ra| rất chân thành)?|hỏi(?: lại)?|đáp(?: lại| lời)?|trả lời|nhắc nhở|phân phó|tiếp lời|phụ họa|từ chối|an ủi|thừa nhận|tự nhủ|tự nói|thầm nghĩ(?: trong lòng)?|mặc niệm|chửi rủa|mắng|quát(?: lớn| lạnh)?|hét(?: lên| lớn)?|gầm lên|hô(?: lớn)?|thốt(?: lên| ra hai chữ)?|gào thét|rít gào|lẩm bầm|lẩm bẩm|nhổ ra một câu)(?:\s+một tiếng)?',re.I)
_SIMPLE = re.compile(_MOD+r'(?:nhíu mày|chau mày|gật đầu|lắc đầu|thở dài|cúi đầu|ngẩng đầu|xoay người|quay người|quay đầu|cắn răng|mỉm cười|cười(?: cười| nhạt| khổ| lạnh| lớn| to| ha hả)?(?: một tiếng)?|hì hì cười|ha ha cười cười|thu kiếm lại|thu hồi suy nghĩ|siết chặt hai nắm đấm|ngửa mặt lên trời cười(?: to| lớn)|nhếch miệng cười cười|nở nụ cười|lộ ra nụ cười(?: khinh thường| hưng phấn)?|nuốt (?:mạnh )?(?:một ngụm )?nước (?:miếng|bọt)|nhảy ra|thở ra một hơi|đứng dậy|tiến lên|đứng trên một tảng đá|ho khan vài tiếng hắng giọng|nghiêng người|ngoảnh mặt làm ngơ|khẽ hừ|kinh hãi|sững sờ|kinh ngạc|bình tĩnh trở lại|chấn động|ngây dại|hăng hái|có chút khó chịu|lần đầu bị đả kích|không khỏi run lên)',re.I)
_BODY = re.compile(r'(?:trong lòng|nội tâm|thân thể|hai mắt|đôi mắt|ánh mắt|khóe miệng|lông mày|mày|mi tâm|khóe mắt|mắt|sắc mặt|thần sắc|vẻ mặt|trên mặt|mặt|miệng|hàm răng|hai nắm đấm)\s+'+_MOD+r'(?:chấn động|sững sờ|run lên|không khỏi run lên|nhíu lại|nhăn lại|giật mình|nhíu một chút|nhếch lên|trừng lớn|nhắm lại|sáng rực|đỏ bừng|bĩu ra|khẽ động|biến đổi|đột biến|bình tĩnh trở lại|vui vẻ|kinh hãi|kinh ngạc|hưng phấn|lo lắng|kích động|cắn ken két|âm thầm siết chặt|tràn đầy vẻ ngạo mạn|đầy khinh thường|đầy ánh sáng đỏ|đầy đắc chí)',re.I)
_OBJECT = re.compile(_MOD+r'(?:nhìn|liếc nhìn|trừng mắt nhìn|chằm chằm nhìn|ngẩng đầu liếc nhìn|ngước nhìn|nhìn về phía|hướng|chỉ vào|chỉ vào phía trước|quay sang|ngăn|chặn đường|đi đến bên cạnh|nhớ đến|nghĩ đến)\s+(.+?)(?:\s+(?:một cái|lại))?',re.I)
_MISC = re.compile(_MOD+r'(?:nhìn sắc trời|nhìn bốn phía|nhìn lên bầu trời sao|nhìn ra bên ngoài đại sảnh|miệng hơi mở|khóe miệng nhếch lên|vết thương trên người nhanh chóng khép lại|thể lực khôi phục|lửa giận trong lòng tuôn trào)',re.I)
_BLOCK=re.compile(r'\b(?:nếu|giả sử|giả vờ|phảng phất|như thể|tưởng tượng|hồi tưởng|nhớ lại|nghe nói|định nói|muốn nói|chưa kịp nói|suýt nói|không nói|chưa nói|sẽ nói|bị ép nói)\b',re.I)
_SPLIT=re.compile(r'[^.!?。！？;；\r\n]+')


def _objects(text,index,actor):
    m=_OBJECT.fullmatch(text)
    if not m:return None
    obj=m[1].strip(); names=[]
    for part in re.split(r'\s+và\s+',obj):
        hit=index.pattern.fullmatch(part) if index.pattern else None
        if not hit or index.name(hit)==actor:return None
        names.append(index.name(hit))
    return tuple(names)


def parse_frame(clause,index):
    """Return actor, object identities for a complete finite speech frame."""
    clause=clause.strip()
    if not index.pattern or len(clause)>420 or _BLOCK.search(clause) or '\ufffc' in clause or SCENE.search(clause) or _BREAK.search(clause):return None
    # Name must be the grammatical head, not a later mention.
    head=index.pattern.match(clause)
    if not head:return None
    actor=index.name(head)
    return parse_predicates(clause[head.end():],index,actor)


def parse_predicates(tail,index,actor):
    """Shared closed finite-predicate parser; actor may be a local descriptor.
    No name insertion or global alias creation is needed for anonymous heads."""
    if len(tail)>420 or _BLOCK.search(tail) or '\ufffc' in tail or SCENE.search(tail) or _BREAK.search(tail):return None
    tail=tail.strip()
    parts=[p.strip() for p in re.split(r'[,，]',tail)]
    if not parts or len(parts)>8 or not _SPEECH.fullmatch(parts[-1]):return None
    objects=[]
    for part in parts[:-1]:
        if _SIMPLE.fullmatch(part) or _BODY.fullmatch(part) or _MISC.fullmatch(part):continue
        obj=_objects(part,index,actor)
        if obj is None:return None
        objects.extend(obj)
    return actor,tuple(dict.fromkeys(objects))


def collect(rows,index,masked,cancel=None):
    """Directional source frames, including completed post-tag before comma.
    A colon introduces the next quote, never owns the previous one by itself.
    """
    out={}
    for i,row in enumerate(rows):
        check_cancel(cancel,i)
        if content_type(row) not in ('dialogue','thought'):continue
        hits=[]
        if i-1 in masked:
            body=masked[i-1].rstrip(); matches=list(_SPLIT.finditer(body));base=rows[i-1].start
            if matches:
                m=matches[-1]; p=m[0].strip()
                if p.endswith((':','：')):
                    clause=m[0].rstrip()[:-1]; f=parse_frame(clause,index); begin=0
                    # A completed speech tag followed by a new named finite
                    # speaker is an explicit change of ownership, not a guess.
                    if not f:
                        for comma in re.finditer(r'[,，]',clause):
                            first=parse_frame(clause[:comma.start()],index)
                            second=parse_frame(clause[comma.end():],index)
                            if first and second and first[0]!=second[0]:
                                f=second;begin=comma.end();break
                    if f:hits.append(Frame(f[0],base+m.start()+begin,base+m.end(),'semantic-frame-before',f[1]))
        if i+1 in masked:
            body=masked[i+1]
            if not re.match(r'^[ \t]*[\r\n]',body):
                m=re.match(r'[ \t,，—–-]*([^.!?。！？;；\r\n:：]{1,420})([.!?。！？;；:：])',body)
                if m:
                    p=m[1]; bounds=[q.start() for q in re.finditer(r'[,，]',p)]
                    if m[2] not in ':：':bounds.append(len(p))
                    # Earliest completed speech clause: later narration can
                    # describe a new action or introduce another quotation.
                    for end in bounds:
                        if f:=parse_frame(p[:end],index):
                            hits.append(Frame(f[0],rows[i+1].start+m.start(1),rows[i+1].start+m.start(1)+end,'semantic-frame-after',f[1]));break
        if hits:out[i]=hits
    return out
