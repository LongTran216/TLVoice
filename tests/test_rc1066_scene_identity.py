import pytest
from threading import Event
from vnvoice.character_director import Segment, parse_story
from vnvoice.story_scene_identity import resolve_scene_identity
from vnvoice.story_unified import CharacterIndex,UNKNOWN

def make(left,right='',speaker=UNKNOWN,method='unknown',review='pending'):
    q='“Đi thôi.”'; out=[]; pos=0
    for t,k,s,m,v in [(left,'narration','Người kể chuyện','rule','confirmed'),(q,'dialogue',speaker,method,review),(right,'narration','Người kể chuyện','rule','confirmed')]:
        out.append(Segment(pos,pos+len(t),t,k,s,m,v,k));pos+=len(t)
    return out

def run(r,cancel=None):
    return resolve_scene_identity(r,CharacterIndex(r,{'la lâm':'La Lâm','la thiên':'La Thiên'},include_anchors=False),cancel)

@pytest.mark.parametrize('left,right',[('Thiếu niên tuấn lãng tên là La Lâm. Thiếu niên tuấn lãng nhíu mày, lạnh lùng quát: ',''),('Thiếu niên tuấn lãng nói: ','\nThiếu niên tuấn lãng tên là La Lâm.'),('Thiếu niên tuấn lãng tên là La Lâm. ',' Thiếu niên tuấn lãng nói.')])
def test_exact_intro(left,right):
    r=make(left,right); before=[(x.start,x.end,x.text) for x in r];assert run(r)=={1:'La Lâm'};assert r[1].review=='suggested';assert [(x.start,x.end,x.text) for x in r]==before

@pytest.mark.parametrize('left,right',[('Thiếu niên tuấn lãng nói: ',''),('Thiếu niên tuấn lãng tên là La Lâm. Thiếu niên tuấn lãng định nói: ',''),('Thiếu niên tuấn lãng tên là La Lâm. Thiếu niên tuấn lãng nhìn La Thiên nói: ',''),('Thiếu niên tuấn lãng tên là La Lâm. Thiếu niên nói: ',''),('Thiếu niên tuấn lãng tên là La Lâm.\nChương 2\nThiếu niên tuấn lãng nói: ',''),('Thiếu niên tuấn lãng tên là La Lâm. Thiếu niên tuấn lãng tên là La Thiên. Thiếu niên tuấn lãng nói: ',''),('Thiếu niên tuấn lãng tên là La Lâm. La Lâm rời đi. Thiếu niên tuấn lãng nói: ',''),('Thiếu niên tuấn lãng tên là La Lâm. Thiếu niên tuấn lãng nói: ',' Cô gái hỏi.'),('Thiếu niên tuấn lãng nói: ','\n'+('a'*3600)+'\nThiếu niên tuấn lãng tên là La Lâm.')])
def test_abstain(left,right):
    r=make(left,right);assert not run(r);assert r[1].speaker==UNKNOWN

@pytest.mark.parametrize('method,review,speaker',[('manual','confirmed','La Thiên'),('conflict','pending',UNKNOWN)])
def test_lock(method,review,speaker):
    r=make('Thiếu niên tuấn lãng tên là La Lâm. Thiếu niên tuấn lãng nói: ',speaker=speaker,method=method,review=review);assert not run(r);assert r[1].speaker==speaker

def test_cancel():
    e=Event();e.set()
    with pytest.raises(InterruptedError):run(make('Thiếu niên tuấn lãng nói: '),e)

@pytest.mark.parametrize('left,right,expected',[('La Thiên xoay người, hướng La Lâm cười nói: ','',True),('La Thiên liếc La Lâm một cái, nói: ','',True),('La Thiên nghe La Lâm nói: ','',False),('La Thiên nhìn La Lâm định nói: ','',False),('La Thiên nhìn La Lâm nói: ',' La Lâm đáp.',False),('La Thiên nhìn La Lâm nói: ',' Cô gái nói.',False),('La Thiên nhìn La Lâm nói: ','',False)])
def test_addressed_subject(left,right,expected):
    from vnvoice.story_scene_identity import resolve_addressed_subject
    r=make(left,right);idx=CharacterIndex(r,{'la lâm':'La Lâm','la thiên':'La Thiên'},include_anchors=False)
    assert bool(resolve_addressed_subject(r,idx))==expected
    assert r[1].speaker==('La Thiên' if expected else UNKNOWN)
