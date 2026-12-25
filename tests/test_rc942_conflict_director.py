import wave
from test_rc356_deep_recall import Model,wav
from test_rc937_confidence_conflict import hypothesis
from vnvoice.conflict_verification import verify_conflicts
from vnvoice.recovery_policy import DecodeBudget
from vnvoice.video_tools import Cue


def run(tmp_path, conflicts, cues, rows, budget=5):
    m=Model([rows]); b=DecodeBudget(1,budget)
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(m,f,conflicts,cues,'zh',b)
    return r,m,b


def test_multiple_distinct_alternatives_rank_first(tmp_path):
    c={(1000,1500,1000,1500,'A','B'),(4000,4500,4000,4500,'C','D'),(4000,4500,4000,4500,'C','E')}
    cues=[Cue(1000,1500,'A'),Cue(4000,4500,'C')]
    r,m,b=run(tmp_path,c,cues,[hypothesis(.6,1.1,'D',.95)])
    assert r['examples'][0]['start_ms']==4000
    assert r['examples'][0]['action']=='review_alternative_exact'
    assert r['examples'][0]['matched_start_ms']==4000
    assert r['review_actions']=={'review_alternative_exact':1}
    assert r['deferred']==1 and b.calls==1 and cues[1].text=='C'


def test_duplicate_text_does_not_raise_priority(tmp_path):
    c={(1000,1800,1000,1800,'A','B'),(1000,1800,1100,1800,'A',' B '),(4000,4500,4000,4500,'C','D')}
    r,m,b=run(tmp_path,c,[Cue(1000,1800,'A'),Cue(4000,4500,'C')],[hypothesis(.6,1.1,'C',.95)])
    assert r['examples'][0]['start_ms']==4000 and r['review_actions']=={'review_kept_supported':1}
    assert b.seconds==1.7


def test_shifted_alternative_is_review_only(tmp_path):
    cues=[Cue(1000,1500,'A')]
    r,m,b=run(tmp_path,{(1000,1500,1100,1600,'A','B')},cues,[hypothesis(.7,1.2,'B',.95)])
    assert r['examples'][0]['action']=='review_alternative_shifted'
    assert r['examples'][0]['matched_start_ms']==1100
    assert cues[0].text=='A' and cues[0].start_ms==1000
