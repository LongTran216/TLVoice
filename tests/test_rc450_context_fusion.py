import pytest
from vnvoice.character_director import Segment
from vnvoice.story_engine import resolve_context_proposals
from vnvoice.story_event_bridge import thought_chain_owner
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice import story_interaction, story_scene_perspective, story_event_bridge

@pytest.mark.parametrize('names,expected,method', [(['A','A','A'],'A','test-0'),(['A','B','A'],UNKNOWN,'conflict'),(['A',None,None],'A','test-0')])
def test_fusion(monkeypatch,names,expected,method):
    rows=[Segment(0,3,'"a"','dialogue',UNKNOWN,'unknown','pending')]
    for i,(mod,key) in enumerate([(story_interaction,'enrich_reaction_replies'),(story_scene_perspective,'enrich_scene_perspective'),(story_event_bridge,'enrich_event_bridges')]):
        def provider(branch,*args,i=i,**kwargs):
            assert branch[0].speaker==UNKNOWN
            if names[i]: branch[0].speaker,branch[0].method,branch[0].review=names[i],f'test-{i}','suggested'
        monkeypatch.setattr(mod,key,provider)
    resolve_context_proposals(rows,None)
    assert (rows[0].speaker,rows[0].method)==(expected,method)
    assert rows[0].text=='"a"'

@pytest.mark.parametrize('lead,expected', [('La Thiên trong lòng vô cùng phẫn nộ, hàm răng cắn ken két, trong lòng nghiến răng nghiến lợi:', 'La Thiên'), ('La Thiên trong lòng phẫn nộ, Mã Thống nghiến răng, thầm nghĩ:',None),('La Thiên trong lòng phẫn nộ, hàm răng cắn ken két, định thầm nghĩ:',None)])
def test_chain(lead,expected):
    index=CharacterIndex([],{'la thiên':'La Thiên','mã thống':'Mã Thống'},include_anchors=False)
    assert thought_chain_owner(lead,index)==expected

def test_confirmed_immutable(monkeypatch):
    rows=[Segment(0,3,'"a"','dialogue','A','manual','confirmed')]
    def provider(branch,*args,**kwargs): branch[0].speaker,branch[0].review='B','suggested'
    monkeypatch.setattr(story_interaction,'enrich_reaction_replies',provider)
    monkeypatch.setattr(story_scene_perspective,'enrich_scene_perspective',provider)
    monkeypatch.setattr(story_event_bridge,'enrich_event_bridges',provider)
    resolve_context_proposals(rows,None)
    assert (rows[0].speaker,rows[0].method,rows[0].review)==('A','manual','confirmed')
