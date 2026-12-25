import pytest
from vnvoice.character_director import Segment,parse_story
from vnvoice.story_retrospective import enrich_retrospective

KNOWN={'trương phàm':'Trương Phàm','dương linh':'Dương Linh'}
UNKNOWN='Chưa xác định'
@pytest.mark.parametrize('after', [' Nói đến đây, Trương Phàm nhìn về phía Dương Linh.', '\nNói xong, Trương Phàm liền ngậm miệng.', '\nNói đến đây, sắc mặt Trương Phàm lạnh đi.', '\nGiọng của Trương Phàm lạnh nhạt.', '\nGiọng Trương Phàm run rẩy, Dương Linh ngẩng đầu.'])
def test_retrospective(after):
    r=[Segment(0,5,'“Được.”','dialogue',UNKNOWN,'unknown','pending'),Segment(5,100,after,'narration')]
    enrich_retrospective(r,KNOWN)
    assert r[0].speaker=='Trương Phàm' and r[0].review=='suggested'
@pytest.mark.parametrize('after', ['\nNói xong, không đợi Trương Phàm trả lời, Dương Linh đi.', '\nGiọng Trương Phàm lạnh nhạt:', '\nDương Linh gật đầu.', '\n\nNói xong, Trương Phàm nhìn về phía Dương Linh.', '\nNghe Trương Phàm nói, Dương Linh lạnh lùng.'])
def test_no_guess(after):
    r=[Segment(0,5,'“Được.”','dialogue',UNKNOWN,'unknown','pending'),Segment(5,100,after,'narration')]
    enrich_retrospective(r,KNOWN)
    assert r[0].speaker==UNKNOWN
@pytest.mark.parametrize('speaker,method,review,expected',[('Dương Linh','manual','confirmed','Dương Linh'),('Dương Linh','rule','suggested',UNKNOWN),('Dương Linh','external-import','suggested','Dương Linh'),(UNKNOWN,'conflict','pending',UNKNOWN)])
def test_protection(speaker,method,review,expected):
    r=[Segment(0,5,'“Được.”','dialogue',speaker,method,review),Segment(5,100,' Nói đến đây, Trương Phàm nhìn về phía Dương Linh.','narration')]
    enrich_retrospective(r,KNOWN)
    assert r[0].speaker==expected

def test_voice_introduces_next_only():
    r=[Segment(0,5,'“Được.”','dialogue',UNKNOWN,'unknown','pending'),Segment(5,100,'\nGiọng Dương Linh run rẩy: ','narration'),Segment(100,105,'“Không!”','dialogue',UNKNOWN,'unknown','pending')]
    enrich_retrospective(r,KNOWN)
    assert r[0].speaker==UNKNOWN and r[2].speaker=='Dương Linh'

def test_lossless_and_shared_index(monkeypatch):
    from vnvoice.story_unified import CharacterIndex
    original=CharacterIndex.__init__; calls=[]
    def spy(self,*args,**kw):
        calls.append(kw.get('include_anchors',True)); original(self,*args,**kw)
    monkeypatch.setattr(CharacterIndex,'__init__',spy)
    t='“Được.”\nNói đến đây, Trương Phàm nhìn về phía Dương Linh.'
    r=parse_story(t,known_names=KNOWN.values())
    assert ''.join(x.text for x in r)==t
    assert calls.count(False)==1

def test_quiet_prefix_matches_original(tmp_path):
    import wave, numpy as np
    from vnvoice.recovery_policy import split_at_quiet_boundaries,split_long_targets
    rng=np.random.default_rng(400)
    length=49000; a=rng.integers(-100,100,length*16,dtype=np.int16); a[24100*16:24300*16]=0
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes(a.astype('<i2').tobytes())
    nominal=split_long_targets([(0,length)])[0][1]; lower=max(length-25000,nominal-500);upper=min(25000,nominal+500)
    expected=next((c for c in sorted(range(lower,upper+1,10),key=lambda v:abs(v-nominal)) if not np.any(a[c*16-640:c*16+640])),nominal)
    with wave.open(str(p),'rb') as f: assert split_at_quiet_boundaries([(0,length)],f)==[(0,expected),(expected,length)]

@pytest.mark.parametrize('before',['Trương Phàm hít một hơi thật sâu, cầm lấy ống tiêm hỏi: ','Trương Phàm lập tức nói: ','Lúc này, Trương Phàm xua tay, hừ lạnh nói: ','Trương Phàm xoa đầu Dương Linh, cưng chiều nói: '])
def test_action_intro(before):
    r=[Segment(0,100,before,'narration'),Segment(100,105,'“Được.”','dialogue',UNKNOWN,'unknown','pending')]
    enrich_retrospective(r,KNOWN)
    assert r[1].speaker=='Trương Phàm'

@pytest.mark.parametrize('before',['Trương Phàm nhìn Dương Linh nói: ','Trương Phàm nhìn Dương Linh, cô nói: ','Trương Phàm gật đầu, Dương Linh nói: ','Trương Phàm không định nói: ','Trương Phàm nghe Dương Linh nói: ','Trương Phàm muốn nói: '])
def test_action_intro_ambiguous(before):
    from vnvoice.story_retrospective import action_intro
    from vnvoice.story_unified import CharacterIndex
    assert action_intro(before,CharacterIndex([],KNOWN,include_anchors=False),KNOWN) is None

def test_same_line_voice_bridge():
    r=[Segment(0,5,'“Được.”','dialogue',UNKNOWN,'unknown','pending'),Segment(5,100,' Giọng Trương Phàm lạnh nhạt. ','narration'),Segment(100,105,'“Không!”','dialogue',UNKNOWN,'unknown','pending')]
    enrich_retrospective(r,KNOWN)
    assert [r[0].speaker,r[2].speaker]==['Trương Phàm','Trương Phàm']

def test_review_evidence():
    from vnvoice.character_director import story_evidence
    for method in ('context-retrospective-post','context-retrospective-voice','context-retrospective-intro','context-retrospective-bridge'):
        assert story_evidence(Segment(0,5,'“Được.”','dialogue','Trương Phàm',method,'suggested'))[0]!='Gián tiếp'
