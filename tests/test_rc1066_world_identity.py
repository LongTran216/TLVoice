import pytest
from threading import Event
from vnvoice.story_discourse_grounding import evidence,resolve
from vnvoice.story_reader_author import collect
from vnvoice.story_world_identity import location_events
from vnvoice.story_unified import UNKNOWN
from test_rc1066_discourse_grounding import make,idx

@pytest.mark.parametrize('lead,tail',[
 ('Thiếu niên tuấn lãng tên là An Nhiên. Thiếu niên tuấn lãng nhíu mày, ánh mắt sáng rực, trịnh trọng nói: ',''),
 ('Thiếu niên tuấn lãng nhíu mày, ánh mắt sáng rực, trịnh trọng nói: ','\nThiếu niên tuấn lãng tên là An Nhiên.'),
 ('Thiếu niên tuấn lãng có tên là An Nhiên. Thiếu niên tuấn lãng chặn đường Bạch Vân, cười lạnh nói: ',''),
])
def test_link_intro(lead,tail):
 r=make(('narration',lead),('dialogue','“Đi thôi.”'),('narration',tail)); _,_,facts=evidence(r,idx(r)); assert {f.rule for f in facts[1]} >= {'world-scoped-before','world-identity-intro'}
 resolve(r,idx(r));assert r[1].speaker=='An Nhiên' and r[1].review=='suggested'
 ledger=collect(r,idx(r),grounded=True)[1];assert any(f.role=='identity' for f in ledger.evidence)
 src=''.join(x.text for x in r);assert all(0<=f.start<f.end<=len(src) for f in facts[1])

@pytest.mark.parametrize('lead',[
 'Thiếu niên tuấn lãng tên là An Nhiên. Một thiếu niên tuấn lãng xuất hiện. Thiếu niên tuấn lãng trịnh trọng nói: ',
 'Thiếu niên tuấn lãng tên là An Nhiên. Thiếu niên tuấn lãng tên là Bạch Vân. Thiếu niên tuấn lãng trịnh trọng nói: ',
 'Thiếu niên tuấn lãng tên là An Nhiên. An Nhiên rời đi. Thiếu niên tuấn lãng trịnh trọng nói: ',
 'Thiếu niên tuấn lãng tên là An Nhiên.\nChương 2\nThiếu niên tuấn lãng trịnh trọng nói: ',
 'Thiếu niên tuấn lãng tên là An Nhiên. Thiếu niên tuấn lãng định nói: ',
 'Thiếu niên tuấn lãng tên là An Nhiên. Thiếu niên trịnh trọng nói: ',
])
def test_link_abstain(lead):
 r=make(('narration',lead),('dialogue','“Đi thôi.”')); _,_,facts=evidence(r,idx(r));assert not any(f.rule.startswith('world-') for f in facts.get(1,()))

def test_fronted_event():
 r=make(('narration','Nhìn bóng lưng Bạch Vân đi xa, An Nhiên nhíu mày, lẩm bẩm nói: '),('dialogue','“Đi thôi.”'));resolve(r,idx(r));assert r[1].speaker=='An Nhiên'

def test_fronted_hypothetical():
 r=make(('narration','Nhìn Bạch Vân như thể muốn nói, An Nhiên nhíu mày, trịnh trọng nói: '),('dialogue','“Đi thôi.”'));_,_,f=evidence(r,idx(r));assert not any(a.rule=='world-event-main-clause' for a in f.get(1,()))

def test_confirmed():
 r=make(('narration','Thiếu niên tuấn lãng tên là An Nhiên. Thiếu niên tuấn lãng trịnh trọng nói: '),('dialogue','“Đi thôi.”'));r[1].speaker='Bạch Vân';r[1].review='confirmed';r[1].method='manual';resolve(r,idx(r));assert r[1].speaker=='Bạch Vân'

def test_persistent_presence_and_exit():
 r=make(('narration','An Nhiên đang ở đây. '),*[('dialogue','“Đi thôi.”')]*12,('narration',' An Nhiên đã rời đi. '),('dialogue','“Ai vậy?”'))
 l=collect(r,idx(r));assert l[12].explicit_presence==('An Nhiên',) and not l[12].action_evidence;assert not l[14].explicit_presence and l[14].departed==('An Nhiên',)

def test_presence_reset():
 r=make(('narration','An Nhiên đang ở đây.\nChương 2\n'),('dialogue','“Đi thôi.”'));assert not collect(r,idx(r))[1].explicit_presence

def test_location_not_presence():
 r=make(('narration','An Nhiên đi vào sân nhỏ, tròng mắt mở to. '),('dialogue','“Bạch Vân đi vào nhà kho.”'));l=collect(r,idx(r))[1];assert l.location_observations==(('An Nhiên','location:arrival:sân nhỏ'),);assert not l.explicit_presence

def test_unreal_location():
 r=make(('narration','Nếu An Nhiên đi vào sân nhỏ. Bạch Vân muốn bước vào đại sảnh. '),('dialogue','“Đi thôi.”'));assert not collect(r,idx(r))[1].location_observations

def test_location_reset():
 r=make(('narration','An Nhiên đi vào sân nhỏ.\nChương 2\n'),('dialogue','“Đi thôi.”'));assert not collect(r,idx(r))[1].location_observations

def test_cancellation():
 r=make(('narration','An Nhiên nói: '),('dialogue','“Đi thôi.”'));e=Event();e.set()
 with pytest.raises(InterruptedError):evidence(r,idx(r),e)

def test_location_exit_clears_last_presence_without_global_absence():
 r=make(('narration','An Nhiên đang ở đây. An Nhiên đi ra khỏi sân nhỏ. '),('dialogue','“Đi thôi.”'));l=collect(r,idx(r))[1];assert not l.explicit_presence and not l.departed;assert l.location_observations==(('An Nhiên','location:exit:sân nhỏ'),)
