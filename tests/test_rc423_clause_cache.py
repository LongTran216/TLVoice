from unittest.mock import patch
from vnvoice import story_clause as c
from vnvoice.character_director import parse_story, Segment
from vnvoice.story_unified import CharacterIndex
from vnvoice.story_interaction import graph


def test_negative_and_directional_cache():
    rows=[Segment(0,1,'x','narration'),Segment(1,2,'“a”','dialogue'),Segment(2,3,'Tần Dịch nói.','narration'),Segment(3,4,'“b”','dialogue')]
    idx=CharacterIndex(rows,{'tần dịch':'Tần Dịch'},include_anchors=False)
    cache=c.ClauseEvidence(rows,idx)
    with patch.object(c,'before_roles',wraps=c.before_roles) as before,patch.object(c,'post_roles',wraps=c.post_roles) as after:
        assert cache.pair(1)==cache.pair(1)
        assert cache.pair(3)==cache.pair(3)
        assert before.call_count==2 and after.call_count==1
    assert graph(rows,idx,evidence=cache)==graph(rows,idx)


def test_default_does_not_parse_resolved_clause():
    rows=[Segment(0,1,'x','narration'),Segment(1,2,'“a”','dialogue',speaker='Tần Dịch',method='rule',review='suggested')]
    with patch.object(c,'before_roles',side_effect=AssertionError):
        c.enrich_clauses(rows,None)


def test_observer_reuses_clause_facts():
    text='Tần Dịch hỏi Tiểu Hi: “Có không?”\n“Vâng.”\nTần Dịch nói: “Được.”'
    obs=[]
    assert parse_story(text,known_names=['Tần Dịch','Tiểu Hi'],scene_observer=obs.append)==parse_story(text,known_names=['Tần Dịch','Tiểu Hi'])
    assert obs
