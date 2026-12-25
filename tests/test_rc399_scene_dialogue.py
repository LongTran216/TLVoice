import pytest
from vnvoice.character_director import Segment
from vnvoice.story_scene_dialogue import enrich_scene_dialogue
from vnvoice.recovery_policy import split_at_quiet_boundaries

@pytest.mark.parametrize('tag',['nói với','khẽ hỏi','thản nhiên trả lời','đáp lời'])
def test_recipient(tag):
    rows=[Segment(0,5,'“Được.”','dialogue','Chưa xác định','unknown','pending'),Segment(5,50,'\nTrương Phàm '+tag+' Dương Linh.','narration')]
    enrich_scene_dialogue(rows,{'trương phàm':'Trương Phàm','dương linh':'Dương Linh'})
    assert rows[0].speaker=='Trương Phàm'

@pytest.mark.parametrize('tag',['không nói với','định hỏi','nghe','nhìn','hỏi Dương Linh:','hỏi Dương Linh rồi đi.'])
def test_no_guess(tag):
    rows=[Segment(0,5,'“Được.”','dialogue','Chưa xác định','unknown','pending'),Segment(5,50,'\nTrương Phàm '+tag+' Dương Linh.','narration')]
    enrich_scene_dialogue(rows,{'trương phàm':'Trương Phàm','dương linh':'Dương Linh'})
    assert rows[0].speaker=='Chưa xác định'

@pytest.mark.parametrize('length',[25001,49000,50000,50001,100001])
def test_quiet_split(tmp_path,length):
    import wave,numpy as np
    path=tmp_path/'a.wav';audio=np.full(length*16,1000,dtype='<i2')
    if length==49000:audio[24100*16:24300*16]=0
    with wave.open(str(path),'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes(audio.tobytes())
    with wave.open(str(path),'rb') as f: pieces=split_at_quiet_boundaries([(0,length)],f)
    assert pieces[0][0]==0 and pieces[-1][1]==length
    assert all(0<b-a<=25000 for a,b in pieces)
    assert all(x[1]==y[0] for x,y in zip(pieces,pieces[1:]))
    if length==49000:assert 24140<=pieces[0][1]<=24260

@pytest.mark.parametrize('before',['Trương Phàm gật đầu, nói với Dương Linh: ','Lúc này, Trương Phàm hỏi Dương Linh: '])
def test_pre_recipient(before):
    rows=[Segment(0,10,before,'narration'),Segment(10,20,'“Được.”','dialogue','Chưa xác định','unknown','pending')]
    enrich_scene_dialogue(rows,{'trương phàm':'Trương Phàm','dương linh':'Dương Linh'})
    assert rows[1].speaker=='Trương Phàm'

def test_conflict_and_manual():
    known={'trương phàm':'Trương Phàm','dương linh':'Dương Linh'}
    for review,method,speaker,expected in [('pending','unknown','Chưa xác định','Chưa xác định'),('confirmed','manual','Trương Phàm','Trương Phàm')]:
        rows=[Segment(0,10,'Trương Phàm hỏi Dương Linh: ','narration'),Segment(10,20,'“Được.”','dialogue',speaker,method,review),Segment(20,30,' Dương Linh nói với Trương Phàm.','narration')]
        enrich_scene_dialogue(rows,known)
        assert rows[1].speaker==expected
        assert rows[1].method==('manual' if review=='confirmed' else 'conflict')

def test_temporal_vocal():
    rows=[Segment(0,5,'“A!”','dialogue','Chưa xác định','unknown','pending'),Segment(5,50,'\nNgay khi hai người gặp nhau, Dương Linh bỗng thét lên một tiếng kinh hãi.','narration')]
    enrich_scene_dialogue(rows,{'dương linh':'Dương Linh'})
    assert rows[0].speaker=='Dương Linh'
