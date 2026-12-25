import pytest
from vnvoice.character_director import parse_story, Segment
from vnvoice.story_subject import enrich

NAMES=['La Thiên','Phùng Lôi','La Kiếm Sơn']

@pytest.mark.parametrize('lead,first,reply,tag,owner',[
 ('La Thiên dùng chân đá đá Phùng Lôi đang nửa sống nửa chết, nói:', 'Ngươi mau đứng dậy.', 'Lão đại, để ta nôn thêm một lát.', 'Phùng Lôi yếu ớt nói.', 'La Thiên'),
 ('La Kiếm Sơn trừng Phùng Lôi một cái, khinh thường nói:', 'Ngươi đảm bảo sao?', 'Ta đảm bảo!', 'Phùng Lôi lập tức quát.', 'La Kiếm Sơn'),
])
def test_post_tag_beats_inherited_focus(lead,first,reply,tag,owner):
    text=f'{lead} "{first}"\n"{reply}" {tag}'
    rows=parse_story(text,known_names=NAMES)
    assert ''.join(r.text for r in rows)==text
    assert [r.speaker for r in rows if r.kind=='dialogue']==[owner,'Phùng Lôi']


def test_real_direct_conflict_remains_unresolved():
    rows=parse_story('La Thiên nói: "Ta đi đây." Phùng Lôi nói.',known_names=NAMES)
    r=next(r for r in rows if r.kind=='dialogue')
    assert (r.speaker,r.method)==('Chưa xác định','conflict')


@pytest.mark.parametrize('method,review',[('manual','confirmed'),('external-import','suggested'),('rule','confirmed')])
def test_existing_assignment_not_overwritten(method,review):
    chunks=['La Thiên dùng chân đá đá Phùng Lôi, nói: ','"Ngươi mau đứng dậy."','\n','"Lão đại!"',' Phùng Lôi yếu ớt nói.']
    rows=[]; pos=0
    for i,chunk in enumerate(chunks):
        rows.append(Segment(pos,pos+len(chunk),chunk,'dialogue' if i in (1,3) else 'narration','Chưa xác định' if i==1 else 'La Thiên' if i==3 else 'Người kể chuyện','unknown' if i==1 else method if i==3 else 'rule',review if i==3 else 'pending'))
        pos+=len(chunk)
    enrich(''.join(chunks),rows,{n.casefold():n for n in NAMES})
    assert (rows[3].speaker,rows[3].method,rows[3].review)==('La Thiên',method,review)
