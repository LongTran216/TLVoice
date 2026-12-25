import pytest
from threading import Event
from vnvoice.character_director import parse_story

@pytest.mark.parametrize('source,expected', [
 ('Lan hỏi Mai: “Bạn khỏe không?”\n“Khỏe.”\nLan nói: “Tốt.”', ['Lan','Mai','Lan']),
 ('Lan hỏi Mai: “Bạn khỏe không?”\n“Khỏe.”\nHoa nói: “Tốt.”', ['Lan','Chưa xác định','Hoa']),
 ('Lan hỏi Mai: “Bạn khỏe không?”\n\n“Khỏe.”\nLan nói: “Tốt.”', ['Lan','Chưa xác định','Lan']),
 ('Lan hỏi Mai: “Bạn khỏe không?”\n“Khỏe.”\nMột lúc sau. Lan nói: “Tốt.”', ['Lan','Chưa xác định','Lan']),
 ('Lan nói: “A.”\nCô ấy nói tiếp: “B.”\nCô ấy nói tiếp: “C.”', ['Lan','Lan','Chưa xác định']),
 ('Lan nói: “A?”\nCô ấy nói tiếp: “B.”', ['Lan','Chưa xác định']),
 ('Lan nói: “A.”\n\nCô ấy nói tiếp: “B.”', ['Lan','Chưa xác định']),
 ('Lan nói: “A”, Mai đáp.\nCô ấy nói tiếp: “B.”', ['Chưa xác định','Chưa xác định']),
 ('Lan nói: “A.”\nMai bước vào. Cô ấy nói tiếp: “B.”', ['Lan','Chưa xác định']),
])
def test_context(source,expected):
    rows=parse_story(source)
    assert [r.speaker for r in rows if r.kind=='dialogue']==expected
    assert ''.join(r.text for r in rows)==source
    assert all(r.review!='confirmed' for r in rows if r.kind=='dialogue')

def test_progress_and_cancel():
    text=('Lan hỏi Mai: “Khỏe không?”\n“Khỏe.”\nLan nói: “Tốt.”\n')*1000
    events=[]
    parse_story(text,progress=lambda *args:events.append(args))
    assert events[-1][0]==events[-1][1]
    assert all(a[0]<=b[0] for a,b in zip(events,events[1:]))
    event=Event()
    def stop(a,b,stage):
        if stage=='Đối chiếu hội thoại':event.set()
    with pytest.raises(InterruptedError):parse_story(text,cancel=event,progress=stop)
