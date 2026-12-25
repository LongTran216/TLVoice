import io,wave,threading
import pytest
from vnvoice.character_director import Segment,parse_story
from vnvoice.story_relationship import enrich_relationships
from vnvoice.deep_gap_recovery import has_pcm_signal

@pytest.mark.parametrize('lead,expected',[
 ('Mẹ hắn, Dương Linh, đang đợi. Mẹ hắn khẽ nói: ','Dương Linh'),
 ('Mẹ hắn, Dương Linh, đang đợi. Bố hắn khẽ nói: ','Chưa xác định'),
 ('Mẹ hắn, Dương Linh, đang đợi. Mẹ hắn không nói: ','Chưa xác định'),
 ('Mẹ hắn, Dương Linh, đang đợi. Mẹ hắn, Vương Tuệ, bước tới. Mẹ hắn nói: ','Chưa xác định'),
 ('Mẹ hắn, Dương Linh, đang đợi. Trương Phàm đi tới. Mẹ hắn nói: ','Chưa xác định'),
])
def test_local_relation(lead,expected):
 rows=[Segment(0,len(lead),lead,'narration'),Segment(len(lead),len(lead)+3,'“A”','dialogue',method='unknown')]
 enrich_relationships(rows,{n.casefold():n for n in ['Dương Linh','Vương Tuệ','Trương Phàm']})
 assert rows[-1].speaker==expected

def test_relation_manual():
 lead='Mẹ hắn, Dương Linh, đang đợi. Mẹ hắn khẽ nói: '
 rows=[Segment(0,len(lead),lead,'narration'),Segment(len(lead),len(lead)+3,'“A”','dialogue','Lan','manual','confirmed')]
 enrich_relationships(rows,{'dương linh':'Dương Linh'})
 assert rows[-1].speaker=='Lan'

@pytest.mark.parametrize('sample',[0,1,-1,256,-32768])
def test_signal(sample):
 f=io.BytesIO()
 with wave.open(f,'wb') as w:
  w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(b'\0\0'*65536+sample.to_bytes(2,'little',signed=True))
 f.seek(0)
 with wave.open(f,'rb') as w:
  assert has_pcm_signal(w,0,65537)==bool(sample)
  assert not has_pcm_signal(w,0,65536)
  with pytest.raises(ValueError):has_pcm_signal(w,0,65538)
  event=threading.Event();event.set()
  with pytest.raises(InterruptedError):has_pcm_signal(w,0,65537,event)
