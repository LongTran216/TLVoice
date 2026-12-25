import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_interaction import enrich_relational_turns
from vnvoice.story_unified import CharacterIndex

NAMES=['La Thiên','Mã Thống','Phùng Lôi']
TEXT='La Thiên nhìn Mã Thống, hỏi:\n"Còn việc gì khác không?"\n"Đi ra hậu sơn cắt cỏ."\nLa Thiên nghe vậy liền gật đầu.'

def test_revalidate_inherited_speaker():
    rows=parse_story(TEXT,known_names=NAMES)
    assert ''.join(r.text for r in rows)==TEXT
    turns=[r for r in rows if r.kind=='dialogue']
    assert [r.speaker for r in turns]==['La Thiên','Mã Thống']
    assert turns[-1].method=='context-relational-answer'

@pytest.mark.parametrize('method,review',[('manual','confirmed'),('external-word','suggested'),('rule','suggested'),('conflict','pending'),('context-subject-tag','confirmed')])
def test_protected_evidence(method,review):
    rows=parse_story(TEXT,known_names=NAMES)
    target=[r for r in rows if r.kind=='dialogue'][-1]
    target.speaker,target.method,target.review='La Thiên',method,review
    enrich_relational_turns(rows,CharacterIndex(rows,{n.casefold():n for n in NAMES},include_anchors=False),revalidate=True)
    assert (target.speaker,target.method,target.review)==('La Thiên',method,review)

def test_no_revalidation_without_matching_reaction():
    text=TEXT.replace('La Thiên nghe vậy liền gật đầu.','Phùng Lôi nghe vậy liền gật đầu.')
    rows=parse_story(text,known_names=NAMES)
    assert not any(r.method=='context-relational-answer' for r in rows)
