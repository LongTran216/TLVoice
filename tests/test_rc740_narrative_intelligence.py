import pytest
from vnvoice.story_address import AddressContext
from vnvoice.story_scene_state import movement_events, narrative_updates
from vnvoice.story_structure import mask_quoted_evidence
from vnvoice.story_unified import CharacterIndex
A,B='Tần Dịch','Tiểu Hi'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B)},include_anchors=False)

@pytest.mark.parametrize('op,cl',[('“','”'),('「','」'),('『','』'),('«','»'),('"','"')])
def test_quoted_assertions_not_facts(op,cl):
    text=f'{op}Ví dụ. {A} rời đi. {B} là chị gái của {A}. Sáng hôm sau.{cl}'
    assert not tuple(narrative_updates(text,IDX))
    ctx=AddressContext(IDX);ctx.narration(text)
    assert ctx.recipient(A,'Chị, chào.') is None

def test_real_events_and_offsets():
    text=f'“Ví dụ. {B} rời đi.” {A} rời đi.\n***\n{B} quay trở lại.'
    events=list(narrative_updates(text,IDX,20))
    # Quoted material shares the sentence with the first actual event; abstain
    # rather than infer across an ambiguous boundary.
    assert [(e.actor,e.state) for e in events]==[('', 'reset'),(B,'returned')]
    e=events[-1];assert text[e.start-20:e.end-20]==f'{B} quay trở lại'

def test_valid_fact_after_quote_and_scene_not_reset():
    ctx=AddressContext(IDX);ctx.narration(f'{B} là chị gái của {A}.')
    ctx.narration('“Ví dụ. Sáng hôm sau.”')
    assert ctx.recipient(A,'Chị, chào.')==B
    text=f'“Ví dụ.”. {A} rời đi.'
    e=movement_events(text,IDX)[0];assert text[e.start:e.end]==f'{A} rời đi'

def test_multiline_recovered_quote():
    text=f'{A} nói: “Ví dụ.\n{B} rời đi.\nSáng hôm sau.”\n{A} quay trở lại.'
    assert [(e.actor,e.state) for e in narrative_updates(text,IDX)]==[(A,'returned')]
    masked=mask_quoted_evidence(text);assert len(masked)==len(text)
    assert [i for i,c in enumerate(masked) if c=='\n']==[i for i,c in enumerate(text) if c=='\n']

def test_no_join_across_quote():
    assert not movement_events(f'{A} “ví dụ” rời đi.',IDX)
