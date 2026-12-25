import hashlib
import pytest
from vnvoice.character_director import Segment
from vnvoice.story_adaptive import evaluate, replay

S='“A.” “B.” “C.”'

def fixture():
    rows=[Segment(0,4,S[:4],'dialogue','An','rule','suggested'),Segment(4,5,' ','narration'),Segment(5,9,S[5:9],'dialogue','Bình','rule','suggested'),Segment(9,10,' ','narration'),Segment(10,14,S[10:],'dialogue')]
    p=dict(schema=1,source_hash=hashlib.sha256(S.encode()).hexdigest(),current=[dict(start=a,end=b,kind='dialogue',speaker=n,method='manual',review='confirmed') for a,b,n in [(0,4,'An'),(5,9,'Chi'),(10,14,'An')]])
    return rows,p

def test_metrics_and_replay():
    r,p=fixture(); e=evaluate(S,r,p)
    assert (e.correct,e.incorrect,e.unknown,e.unmatched)==(1,1,1,0)
    assert e.precision==.5 and e.coverage==2/3
    new=replay(S,r,p);assert new[2].speaker=='Chi' and new[4].speaker=='An'
    assert r[2].speaker=='Bình' and ''.join(x.text for x in new)==S
    with pytest.raises(ValueError):evaluate(S,new,p)

def test_no_labels():
    r,p=fixture();p['current']=[]; e=evaluate(S,r,p)
    assert e.precision is None and e.coverage is None

def test_protection():
    r,p=fixture();r[2].method='external-import';r[4].review='confirmed'
    new=replay(S,r,p);assert new[2].speaker=='Bình' and new[4].speaker=='Chưa xác định'

def test_source_and_alignment():
    r,p=fixture();p['current'][0]['end']=3
    assert evaluate(S,r,p).unmatched==1
    with pytest.raises(ValueError):replay(S+'!',r,p)
    r[0].text='bad'
    with pytest.raises(ValueError):evaluate(S,r,p)

def test_parse_integration():
    from vnvoice.character_director import parse_story
    s='“Xin chào!”'
    p=dict(schema=1,source_hash=hashlib.sha256(s.encode()).hexdigest(),current=[dict(start=0,end=len(s),kind='dialogue',speaker='An',method='manual',review='confirmed')])
    r=parse_story(s,confirmed_feedback_payload=p)
    assert r[0].speaker=='An' and r[0].review=='confirmed'
    assert parse_story(s)[0].speaker=='Chưa xác định'
