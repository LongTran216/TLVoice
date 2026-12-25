import pytest
from vnvoice.character_director import parse_story, Segment
from vnvoice.story_interaction import enrich_relational_turns
from vnvoice.story_unified import CharacterIndex
NAMES=['La Thiên','Mã Thống','Phùng Lôi']

@pytest.mark.parametrize('text,expected',[
 ('La Thiên hỏi Mã Thống: "Còn việc gì khác không?"\n"Đi ra hậu sơn cắt cỏ."\nLa Thiên nghe vậy liền gật đầu.','Mã Thống'),
 ('"Mau đưa thanh kiếm cho ta!"\nPhùng Lôi lập tức đưa thanh kiếm cho La Thiên.','La Thiên'),
 ('La Thiên nói: "Ngươi cần nghỉ ngơi."\n"Ừm!" Phùng Lôi gật gật đầu.','Phùng Lôi'),
])
def test_relational_integration(text,expected):
    rows=parse_story(text,known_names=NAMES)
    assert ''.join(r.text for r in rows)==text
    assert [r.speaker for r in rows if r.kind=='dialogue'][-1]==expected

@pytest.mark.parametrize('text',[
 '"Mau đưa thanh kiếm cho ta!"\nPhùng Lôi lập tức đưa quyển sách cho La Thiên.',
 '"Mau đưa thanh kiếm cho ta!"\nPhùng Lôi định đưa thanh kiếm cho La Thiên.',
 '"Mau đưa thanh kiếm cho ta!"\n\nPhùng Lôi lập tức đưa thanh kiếm cho La Thiên.',
 'La Thiên hỏi Mã Thống: "Còn việc gì khác không?"\n"Đi ra hậu sơn cắt cỏ."\nPhùng Lôi nghe vậy liền gật đầu.',
 'La Thiên nói: "Ngươi cần nghỉ ngơi."\n"Ừm!" Phùng Lôi định gật đầu.',
 'La Thiên nói: "Ngươi cần nghỉ ngơi."\n"Ừm!" La Thiên gật đầu.',
])
def test_no_new_relational_guess(text):
    rows=parse_story(text,known_names=NAMES)
    assert not any(r.method.startswith('context-relational-') for r in rows)

def test_manual_preserved():
    text='"Mau đưa thanh kiếm cho ta!"\nPhùng Lôi lập tức đưa thanh kiếm cho La Thiên.'
    rows=parse_story(text,known_names=NAMES)
    row=next(r for r in rows if r.kind=='dialogue')
    row.speaker,row.method,row.review='Mã Thống','manual','confirmed'
    enrich_relational_turns(rows,CharacterIndex(rows,{n.casefold():n for n in NAMES}))
    assert (row.speaker,row.method,row.review)==('Mã Thống','manual','confirmed')
