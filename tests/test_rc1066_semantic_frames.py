from threading import Event
import pytest
from vnvoice.story_semantic_frames import parse_frame, collect
from vnvoice.story_discourse_grounding import resolve
from vnvoice.story_reader_author import collect as ledger, rejection
from vnvoice.story_structure import row_narrative_evidence
from test_rc1066_discourse_grounding import make,idx
from vnvoice.story_unified import UNKNOWN

@pytest.mark.parametrize('lead',[
    'An Nhiên kinh ngạc, không chút do dự từ chối: ',
    'An Nhiên nhíu mày, ánh mắt sáng rực, trịnh trọng nói: ',
    'An Nhiên ngăn Bạch Vân lại, cười nhạt một tiếng, nói: ',
    'An Nhiên chặn đường Bạch Vân và Trần Phong, cười lạnh nói: ',
])
def test_frame_subject(lead):
    r=make(('narration',lead),('dialogue','“Không được.”'))
    assert resolve(r,idx(r))['proposals'] and r[1].speaker=='An Nhiên'
    assert r[1].review=='suggested'

def test_object_distinct_from_actor():
    r=make(('narration','An Nhiên chặn đường Bạch Vân và Trần Phong, cười lạnh nói: '),('dialogue','“Không được.”'))
    assert parse_frame(r[0].text.strip()[:-1],idx(r))==('An Nhiên',('Bạch Vân','Trần Phong'))
    a=ledger(r,idx(r),grounded=True)[1]
    assert rejection(a,'Bạch Vân')=='different_explicit_speaker'
    assert 'Bạch Vân' not in a.addressee_candidates
    assert {f.actor for f in a.evidence if f.role=='action-object'}=={'Bạch Vân','Trần Phong'}

@pytest.mark.parametrize('lead',[
    'An Nhiên nhìn Bạch Vân nói: ',
    'An Nhiên nhíu mày, Bạch Vân trịnh trọng nói: ',
    'An Nhiên nhíu mày, nàng trịnh trọng nói: ',
    'Nếu An Nhiên nhíu mày, trịnh trọng nói: ',
    'An Nhiên nhíu mày, giả vờ nói: ',
    'An Nhiên nhíu mày, chưa kịp nói: ',
    'An Nhiên nghe Bạch Vân nói: ',
    'An Nhiên nhíu mày, một người khác nói: ',
    'An Nhiên nhíu mày, hắn định nói: ',
    'An Nhiên nhíu mày, nói về Bạch Vân: ',
])
def test_abstain_unknown_syntax(lead):
    r=make(('narration',lead),('dialogue','“Không được.”'))
    assert not collect(r,idx(r),{0:row_narrative_evidence(r[0])})

def test_completed_post_before_next_tag():
    r=make(('narration','\n'),('dialogue','“Không.”'),('narration',' An Nhiên cảm kích nói, Bạch Vân trịnh trọng nói: '),('dialogue','“Đi thôi.”'))
    frames=collect(r,idx(r),{i:row_narrative_evidence(x) for i,x in enumerate(r) if x.kind=='narration'})
    assert frames[1][0].actor=='An Nhiên'
    assert frames[3][0].actor=='Bạch Vân'
    assert r[2].text[frames[1][0].start-r[2].start:frames[1][0].end-r[2].start]=='An Nhiên cảm kích nói'

def test_post_colon_not_previous_speaker():
    r=make(('narration','\n'),('dialogue','“Không.”'),('narration',' An Nhiên nhíu mày, trịnh trọng nói: '),('dialogue','“Đi thôi.”'))
    f=collect(r,idx(r),{0:r[0].text,2:r[2].text})
    assert 1 not in f and f[3][0].actor=='An Nhiên'

def test_post_whitespace_newline():
    r=make(('narration','\n'),('dialogue','“Không.”'),('narration',' \nAn Nhiên cảm kích nói.'))
    assert not collect(r,idx(r),{0:r[0].text,2:r[2].text})

def test_conflicting_explicit_anchors():
    r=make(('narration','Bạch Vân phân phó: '),('dialogue','“Không.”'),('narration',' An Nhiên cảm kích nói.'))
    assert not resolve(r,idx(r))['proposals'] and r[1].speaker==UNKNOWN

def test_confirmed_immutable():
    r=make(('narration','An Nhiên nhíu mày, trịnh trọng nói: '),('dialogue','“Không.”'))
    r[1].speaker='Bạch Vân';r[1].method='manual';r[1].review='confirmed'
    resolve(r,idx(r));assert r[1].speaker=='Bạch Vân'

def test_cancel():
    r=make(('narration','An Nhiên nhíu mày, trịnh trọng nói: '),('dialogue','“Không.”'))
    e=Event();e.set()
    with pytest.raises(InterruptedError):collect(r,idx(r),{0:r[0].text},e)
