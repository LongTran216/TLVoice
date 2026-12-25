"""Attribution paths must use actual narrative evidence, not embedded text."""
import pytest
from vnvoice.character_director import Segment
from vnvoice.story_unified import CharacterIndex, UNKNOWN, guard_actor_switch
from vnvoice.story_dialogue_context import enrich_dialogue_context
from vnvoice.story_semantic_attribution import enrich_semantic_attribution
from vnvoice.story_scene_dialogue import enrich_scene_dialogue
from vnvoice.story_retrospective import enrich_retrospective
from vnvoice.story_coreference import enrich_coreference, enrich_explicit_post
from vnvoice.story_evidence_fusion import enrich_evidence_fusion
A='Lâm Phong'; B='Tô Vân'; KNOWN={n.casefold():n for n in (A,B)}

def make(before='',after='',bt='',at=''):
    items=[(before,'narration',bt),('“Đi thôi.”','dialogue',''),(after,'narration',at)]
    pos=0;out=[]
    for t,k,sub in items:
        out.append(Segment(pos,pos+len(t),t,k,UNKNOWN,'unknown','pending',sub));pos+=len(t)
    return out

def apply(engine,r):
    if engine in (enrich_coreference,enrich_explicit_post): engine(r,CharacterIndex(r,KNOWN,include_anchors=False))
    else:engine(r,KNOWN)

CASES=[(enrich_dialogue_context,'',' Lâm Phong cung kính nói.'),
       (enrich_semantic_attribution,'Lâm Phong nhìn Tô Vân, nói:',''),
       (enrich_scene_dialogue,'Lâm Phong hỏi Tô Vân:',''),
       (enrich_retrospective,'',' Lâm Phong nói xong.'),
       (enrich_explicit_post,'',' Người vừa nói chính là Lâm Phong.'),
       (enrich_evidence_fusion,'',' Lâm Phong nói với Tô Vân.'),
       (enrich_coreference,'Lâm Phong gật đầu.',' Hắn nói.')]

@pytest.mark.parametrize('engine,before,after',CASES)
@pytest.mark.parametrize('subtype',['narration','info','system'])
def test_evidence_type(engine,before,after,subtype):
    r=make(before,after,subtype,subtype)
    original=[(x.start,x.end,x.text) for x in r]
    apply(engine,r)
    assert r[1].speaker==(A if subtype=='narration' else UNKNOWN)
    assert [(x.start,x.end,x.text) for x in r]==original

@pytest.mark.parametrize('engine,before,after',CASES)
def test_manual_preserved(engine,before,after):
    r=make(before,after,'info','info');r[1].speaker=B;r[1].method='manual';r[1].review='confirmed'
    apply(engine,r)
    assert (r[1].speaker,r[1].method,r[1].review)==(B,'manual','confirmed')

@pytest.mark.parametrize('text,expected', [('Hắn đọc “Bí kíp. Lâm Phong nói:',UNKNOWN),('Hắn đọc “Bí kíp”. Lâm Phong nói:',A),('Lâm Phong nhìn “vật phẩm”, nói:',UNKNOWN)])
def test_retrospective_quote_boundaries(text,expected):
    r=make(text);apply(enrich_retrospective,r);assert r[1].speaker==expected

@pytest.mark.parametrize('text,expected',[('Hắn đọc “Bí kíp. Một người khác nói:',A),('Một người khác nói:',UNKNOWN)])
def test_switch_guard(text,expected):
    r=make(text);r[1].speaker=A;r[1].method='context-local-tag';r[1].review='suggested'
    guard_actor_switch(r);assert r[1].speaker==expected
