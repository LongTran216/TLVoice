from vnvoice.story_scoring import rank,Evidence,enrich_scoring
from vnvoice.character_director import parse_story
from vnvoice.story_unified import UNKNOWN,CharacterIndex
from test_rc406_sequence_reasoning import make,IDX,A,B,C

def ev(a,f,w):return Evidence(a,f,w,f)
def test_duplicate():
    d=rank(1,[ev(A,'coreference',55)]*10);assert d.scores==((A,55),) and not d.proposal

def test_mention_no_candidate():assert not rank(1,[],mentioned=[A],active=[B]).scores

def test_conflicting_direct():assert rank(1,[ev(A,'direct',100),ev(B,'direct',100)]).reason=='conflict'

def test_blocked():assert not rank(1,[ev(A,'direct',100)],blocked=[A]).proposal

def test_margin():assert not rank(1,[ev(A,'direct',100),ev(B,'sequence',85)]).proposal

def test_fusion():assert rank(1,[ev(A,'coreference',55),ev(A,'sequence',65)]).proposal==A

def test_direct_self_mention():assert rank(1,[ev(A,'direct',100)],mentioned=[A]).proposal==A

def test_observer():
    s=''.join(x.text for x in make()); facts=[]
    assert parse_story(s,known_names=[A,B,C],scoring_observer=facts.append)==parse_story(s,known_names=[A,B,C]);assert facts[0]

def test_protected():
    r=make();r[3].speaker=C;r[3].review='confirmed';enrich_scoring(r,IDX,experimental=True);assert r[3].speaker==C

def test_no_single_sequence():
    r=make();enrich_scoring(r,IDX,experimental=True);assert r[3].speaker==UNKNOWN

def test_shared_snapshots():
    from vnvoice.story_interaction import graph
    from vnvoice.story_scene_memory import scene_snapshots
    from vnvoice.story_sequence_reasoning import collect_sequence
    r=make();t=graph(r,IDX);s=scene_snapshots(r,IDX,turns=t)
    assert s==scene_snapshots(r,IDX)
    assert collect_sequence(r,IDX,turns=t,snapshots=s)==collect_sequence(r,IDX)
