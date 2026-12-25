import pytest
from vnvoice.character_director import parse_story, to_turns
from vnvoice.story_structure import quote_spans

@pytest.mark.parametrize('opening,closing',[('“','”'),('「','」'),('『','』'),('«','»')])
def test_multiline_after_tag(opening,closing):
    text=f'Lan nói:\n  {opening}Đi thôi.\nTrời đã tối.{closing}\nMai đáp: “Được.”'
    rows=parse_story(text)
    assert ''.join(r.text for r in rows)==text
    assert [(r.speaker,r.text) for r in rows if r.kind=='dialogue']==[('Lan',f'{opening}Đi thôi.\nTrời đã tối.{closing}'),('Mai','“Được.”')]
    assert ''.join(''.join(t.text.split()) for t in to_turns(rows,{}))==''.join(text.split())

@pytest.mark.parametrize('text',['Lan nói:\n\n“Đi thôi.\nTrời tối.”','Lan nói:\n“Đi thôi.\nChương 2\nTrời tối.”','Lan nói:\n"Đi thôi.\nTrời tối."','Lan nói:\n“Đi thôi.\n\nTrời tối.”','Lan nói:\n“Đi thôi.\nMai đáp: “Được.”\nTrời tối.”','Lan nói:\n“Đi thôi.\nA\nB\nC\nTrời tối.”'])
def test_ambiguous_recovery_not_guessed(text):
    spans=quote_spans(text)
    assert all('\n' not in text[a:b] for a,b in spans)
    assert ''.join(r.text for r in parse_story(text))==text

def test_large_line_checks_cancellation():
    calls=[]
    def check(i):
        calls.append(i)
        if i>=4096: raise InterruptedError
    with pytest.raises(InterruptedError): quote_spans('a'*20000,check)
    assert calls==[0,4096]

def test_progress_monotonic():
    progress=[]
    text=('Lan nói:\n“Đi thôi.\nTrời tối.”\nMai đáp: “Được.”\n')*150
    rows=parse_story(text,progress=lambda n,total,stage:progress.append((n,total,stage)))
    assert ''.join(r.text for r in rows)==text
    assert [n for n,_,_ in progress]==sorted(n for n,_,_ in progress)
    assert progress[-1][:2]==(len(text)*3,len(text)*3)
