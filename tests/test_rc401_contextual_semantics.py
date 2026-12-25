import pytest
from vnvoice.character_director import Segment, parse_story
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.story_coreference import explicit_post, enrich_explicit_post, enrich_coreference

KNOWN={'trương phàm':'Trương Phàm','dương linh':'Dương Linh'}
def idx():return CharacterIndex([],KNOWN,include_anchors=False)

@pytest.mark.parametrize('body',['\nNgười nói là Trương Phàm.',' Người vừa nói chính là Trương Phàm.','\nTrương Phàm sĩ diện nói.','\nTrương Phàm quay đầu nhìn cô gái, thản nhiên nói.','\nTrương Phàm gật đầu, chậm rãi nói.'])
def test_explicit_post(body):assert explicit_post(body,idx())=='Trương Phàm'

@pytest.mark.parametrize('body',['\n\nNgười nói là Trương Phàm.','\nNgười nói là Trương Phàm hoặc Dương Linh.','\nTrương Phàm không định nói.','\nTrương Phàm nhìn Dương Linh nói.','\nTrương Phàm gật đầu, cô nói.','\nTrương Phàm nghe Dương Linh nói.','\nTrương Phàm gật đầu. Dương Linh nói.','\nTrương Phàm chậm rãi nói:'])
def test_no_guess(body):assert explicit_post(body,idx()) is None

@pytest.mark.parametrize('speaker,method,review,expected',[(UNKNOWN,'unknown','pending','Trương Phàm'),('Dương Linh','manual','confirmed','Dương Linh'),('Dương Linh','rule','suggested',UNKNOWN),('Dương Linh','external-import','suggested','Dương Linh'),(UNKNOWN,'conflict','pending',UNKNOWN)])
def test_protection(speaker,method,review,expected):
    rows=[Segment(0,5,'“Được.”','dialogue',speaker,method,review),Segment(5,100,'\nNgười nói là Trương Phàm.','narration')]
    enrich_explicit_post(rows,idx());assert rows[0].speaker==expected

def test_experimental_coreference():
    rows=[Segment(0,20,'Trương Phàm gật đầu.\n','narration'),Segment(20,27,'“Được.”','dialogue',UNKNOWN,'unknown','pending'),Segment(27,50,'\nHắn khẽ nói.','narration')]
    enrich_coreference(rows,idx());assert rows[1].speaker=='Trương Phàm'

@pytest.mark.parametrize('before',['Dương Linh nhìn Trương Phàm. Trương Phàm gật đầu.\n','Trương Phàm gật đầu.\n…\n','Trương Phàm nhìn cô gái.\n'])
def test_experimental_coreference_veto(before):
    rows=[Segment(0,20,before,'narration'),Segment(20,27,'“Được.”','dialogue',UNKNOWN,'unknown','pending'),Segment(27,50,'\nHắn khẽ nói.','narration')]
    enrich_coreference(rows,idx());assert rows[1].speaker==UNKNOWN

def test_lossless():
    text='“Được.”\nNgười nói là Trương Phàm.'
    rows=parse_story(text,known_names=KNOWN.values());assert ''.join(x.text for x in rows)==text;assert rows[0].speaker=='Trương Phàm'

def test_top_three_equivalence():
    from heapq import nsmallest
    import random
    rng=random.Random(401)
    for n in (0,1,3,4,1000):
        targets=[(a:=rng.randrange(100),a+rng.randrange(1,100)) for _ in range(n)]
        key=lambda t:(-(t[1]-t[0]),t[0])
        assert nsmallest(3,targets,key=key)==sorted(targets,key=key)[:3]
