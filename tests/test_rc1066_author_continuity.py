import pytest
from threading import Event
from vnvoice.character_director import Segment,parse_story
from vnvoice.story_subject import enrich
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.story_narrative_resolution import resolve_author_runs
from vnvoice.story_scene_ai import eligible

A='La Thiên'; B='Phùng Lôi'; KNOWN={A.casefold():A,B.casefold():B}

def rows(*chunks):
    pos=0; out=[]
    for t in chunks:
        k='dialogue' if t.startswith('“') else 'narration'
        out.append(Segment(pos,pos+len(t),t,k,UNKNOWN if k=='dialogue' else 'Người kể chuyện','unknown' if k=='dialogue' else 'rule','pending' if k=='dialogue' else 'confirmed',k));pos+=len(t)
    return out

def solve(r):
    return resolve_author_runs(r,CharacterIndex(r,KNOWN,include_anchors=False))

def test_subject_tag_single_use():
    r=rows(f'{A} thở ra một hơi, thản nhiên nói: ','“Mọi người lui đi.”','\n','“Không thể lui!”','\n','“Đúng vậy.”')
    enrich(''.join(x.text for x in r),r,KNOWN)
    assert [r[i].speaker for i in (1,3,5)]==[A,UNKNOWN,UNKNOWN]
    assert eligible(r[1]) and eligible(r[3])

def test_actual_style_resumption():
    r=rows(f'{A} bình tĩnh nói: ','“Ta sợ thua.”','\n','“Năm đó ta đã bị người ta cười nhạo nhiều năm. Các ngươi có thể tưởng tượng được cảm giác đó không?”','\n','“Một người cả đời chắc chắn sẽ có lúc thua, nhưng tuyệt đối không thể là lần này!”',f'\nNói đến đây, giọng {A} trầm xuống, nghiêm túc nói: ','“Lần này chúng ta đang đánh cược.”')
    r[1].speaker=A;r[1].method='rule';r[1].review='suggested'
    snapshot=[(x.start,x.end,x.text) for x in r]
    assert solve(r)=={3:A,5:A,7:A}
    assert [(x.start,x.end,x.text) for x in r]==snapshot
    assert all(r[i].review=='suggested' for i in (3,5,7))

@pytest.mark.parametrize('middle,gap,tail',[
    ('“Không được!”','\n',''),('“La Thiên, nghe ta!”','\n',''),('“Vâng.”','\n',''),('“Ta đi đây.”','\n\n',''),('“Ta đi đây.”','\n','Phùng Lôi bước vào.\n'),
])
def test_no_backward_without_continuity(middle,gap,tail):
    r=rows(f'{A} bình tĩnh nói: ','“Ta sợ thua.”',gap,middle,f'\n{tail}Nói đến đây, giọng {A} trầm xuống, nghiêm túc nói: ','“Lần này chúng ta đánh cược.”')
    assert solve(r)=={5:A};assert r[3].speaker==UNKNOWN

def test_short_reply_after_question_veto():
    r=rows(f'{A} bình tĩnh nói: ','“Ngươi có đi không?”','\n','“Ta không đi.”',f'\nNói đến đây, giọng {A} trầm xuống, nghiêm túc nói: ','“Tùy ngươi.”')
    assert solve(r)=={5:A};assert r[3].speaker==UNKNOWN

def test_conflicting_owner_veto():
    r=rows(f'{A} bình tĩnh nói: ','“Ta sợ thua.”','\n','“Ta đi đây.”',f'\nNói đến đây, giọng {A} trầm xuống, nghiêm túc nói: ','“Lần này chúng ta đánh cược.”')
    r[3].speaker=B;r[3].method='manual';r[3].review='confirmed'
    assert solve(r)=={5:A};assert r[3].speaker==B and r[3].review=='confirmed'

def test_author_voice_transition():
    r=rows('Mọi người im lặng.\nNói đến đây, giọng La Thiên chuyển sang lạnh lùng: ','“Đi thôi.”')
    assert solve(r)=={1:A}

def test_bare_newline_not_proof():
    r=rows(f'{A} bình tĩnh nói: ','“Đi thôi.”','\n','“Ta biết.”')
    assert not solve(r)

def test_named_connective_between_source_anchors():
    r=rows(f'{A} bình tĩnh nói: ','“Ta đi đây.”','\n','“Bất quá...”','\n','“Ta còn việc.”',f' {A} nói.')
    assert solve(r)=={3:A}

def test_cancellation():
    e=Event();e.set();r=rows(f'{A} nói: ','“Đi thôi.”')
    with pytest.raises(InterruptedError):resolve_author_runs(r,CharacterIndex(r,KNOWN,include_anchors=False),e)

def test_integration_and_preserve():
    text=f'{A} thản nhiên nói: “Mọi người lui đi.”\n“Không thể lui!”\n“Đúng vậy.”'
    r=parse_story(text,known_names=[A,B]); assert ''.join(x.text for x in r)==text
    assert [x.speaker for x in r if x.kind=='dialogue']==[A,UNKNOWN,UNKNOWN]
