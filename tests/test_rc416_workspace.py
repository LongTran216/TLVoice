from unittest.mock import patch
from vnvoice.character_director import parse_story
from vnvoice import story_interaction, story_scene_memory, story_context_coreference
from vnvoice.story_engine import NarrativeEvidenceWorkspace
from vnvoice.story_unified import CharacterIndex
from vnvoice.character_director import Segment
import pytest

TEXT='Tần Dịch hỏi Tiểu Hi: “Có không?”\n“Vâng.”\nTần Dịch nói: “Được.”'

def test_shared_observers():
    obs=[]
    with patch.object(story_interaction,'graph',wraps=story_interaction.graph) as g, patch.object(story_scene_memory,'scene_snapshots',wraps=story_scene_memory.scene_snapshots) as s, patch.object(story_context_coreference,'collect',wraps=story_context_coreference.collect) as c:
        actual=parse_story(TEXT,known_names=['Tần Dịch','Tiểu Hi'],scoring_observer=obs.append,coreference_observer=obs.append,scene_observer=obs.append,sequence_observer=obs.append,relationship_observer=obs.append,global_solver_observer=obs.append)
        assert (g.call_count,s.call_count,c.call_count)==(1,1,1)
    assert len(obs)==6 and actual==parse_story(TEXT,known_names=['Tần Dịch','Tiểu Hi'])

def test_default_lazy():
    with patch.object(story_interaction,'graph',side_effect=AssertionError('unexpected graph')):
        assert ''.join(r.text for r in parse_story(TEXT))==TEXT

def test_invalidation():
    rows=[Segment(0,3,'“A”','dialogue',method='context-thought')]
    w=NarrativeEvidenceWorkspace(rows,CharacterIndex(rows,(),include_anchors=False))
    assert not w.turns
    before=w.types();rows[0].method='conflict';w.invalidate_if_types_changed(before)
    assert 0 in w.turns

def test_cancel():
    import threading
    c=threading.Event();c.set()
    with pytest.raises(InterruptedError):parse_story(TEXT,cancel=c,global_solver_observer=lambda x:None)
