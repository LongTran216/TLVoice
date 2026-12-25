"""Legacy attribution paths must not consume attribute/quoted narrative facts."""
import pytest
from vnvoice.character_director import Segment, project_db, save_chapter, save_alias
from vnvoice.story_unified import CharacterIndex, UNKNOWN, unify_evidence
from vnvoice.story_actor import enrich_actors
from vnvoice.story_memory import enrich_memory
from vnvoice.story_local_evidence import enrich_local
from vnvoice.story_turn_memory import enrich_turn_memory
from vnvoice.story_event_bridge import enrich_event_bridges
from vnvoice.story_subject import enrich
from vnvoice.story_registry import DiscoveryFacts
from vnvoice.story_project_memory import load_memory

A='Lâm Phong'; B='Tô Vân'; KNOWN={A.casefold():A,B.casefold():B}

def rows(*items):
    pos=0;out=[]
    for kind,text,subtype in items:
        out.append(Segment(pos,pos+len(text),text,kind,UNKNOWN,'unknown','pending',subtype))
        pos+=len(text)
    return out

def apply(engine,r):
    if engine in (enrich_actors,enrich_memory,enrich,unify_evidence):
        engine(''.join(x.text for x in r),r,KNOWN)
    elif engine is enrich_event_bridges:
        engine(r,CharacterIndex(r,KNOWN,include_anchors=False))
    else:engine(r,KNOWN)

@pytest.mark.parametrize('engine',[enrich_actors,enrich_local,enrich,unify_evidence])
@pytest.mark.parametrize('kind',['info','narration'])
def test_direct_tag_respects_type(engine,kind):
    r=rows(('narration',f'{A} nói:',kind),('dialogue','“Đi thôi.”',''))
    original=[x.text for x in r]
    apply(engine,r)
    assert r[1].speaker==(A if kind=='narration' else UNKNOWN)
    assert [x.text for x in r]==original

@pytest.mark.parametrize('engine',[enrich_actors,enrich_local,enrich_turn_memory,unify_evidence])
@pytest.mark.parametrize('kind',['info','narration'])
def test_post_tag_respects_type(engine,kind):
    r=rows(('dialogue','“Đi thôi.”',''),('narration',f' {A} nói.',kind))
    apply(engine,r)
    assert r[0].speaker==(A if kind=='narration' else UNKNOWN)

@pytest.mark.parametrize('text,subtype',[(f'{A} đứng dậy. {A} nhìn.', 'info'),(f'Hắn đọc “Mở đầu. {A} đứng dậy. {A} nhìn.”',''),(f'Người chơi: X. {A} đứng dậy. {A} nhìn.','')])
def test_discovery_does_not_learn_false_name(text,subtype):
    r=rows(('narration',text,subtype))
    assert A not in DiscoveryFacts.collect(r).counts
    assert A.casefold() not in CharacterIndex(r,{}).names

def test_discovery_keeps_independent_name():
    r=rows(('narration',f'{A} đứng dậy. {A} nhìn.',''))
    assert DiscoveryFacts.collect(r).counts[A]==2
    assert CharacterIndex(r,{}).names[A.casefold()]==A

@pytest.mark.parametrize('subtype',['info','narration'])
def test_continuation_respects_type(subtype):
    r=rows(('dialogue','“Đi thôi.”',''),('narration',f'{A} nói tiếp:',subtype),('dialogue','“Ta biết.”',''))
    apply(enrich_turn_memory,r)
    assert r[0].speaker==(A if subtype=='narration' else UNKNOWN)

@pytest.mark.parametrize('subtype',['info','narration'])
def test_memory_reaction_respects_type(subtype):
    r=rows(('dialogue','“Đi thôi.”',''),('narration',f'{A} lắc đầu.',subtype))
    apply(enrich_memory,r)
    assert r[0].speaker==(A if subtype=='narration' else UNKNOWN)

@pytest.mark.parametrize('subtype',['info','narration'])
def test_thought_episode_respects_closing_type(subtype):
    r=rows(('narration',f'{A} thầm nghĩ:',''),('dialogue','“Ta biết.”',''),('narration',' ',' '),('dialogue','“Phải đi thôi.”',''),('narration',f'{A} hưng phấn.',subtype))
    from vnvoice.story_event_bridge import enrich_thought_episodes
    enrich_thought_episodes(r,CharacterIndex(r,KNOWN,include_anchors=False))
    assert [r[i].speaker for i in (1,3)]==([A,A] if subtype=='narration' else [UNKNOWN,UNKNOWN])

def test_ambiguous_prior_names_excluded(tmp_path):
    p=tmp_path/'p.db'; db=project_db(p)
    for i,n in enumerate((A,A.upper(),B),1):
        save_chapter(db,str(i),'“A.”',[Segment(0,4,'“A.”','dialogue',n,'manual','confirmed')])
    save_alias(db,'Phong ca',A);save_alias(db,'Vân tỷ',B);db.close()
    m=load_memory(p,'4')
    assert m.names==(B,)
    assert m.aliases==(('Vân tỷ',B),)
    assert not m.hints([{'kind':'narration','text':f'{A} đứng dậy.'}])['known_names']

def test_confirmed_role_remains_untouched():
    r=rows(('narration',f'{A} nói:','info'),('dialogue','“Đi thôi.”',''))
    r[1].speaker=B;r[1].method='manual';r[1].review='confirmed'
    for engine in (enrich_actors,enrich_memory,enrich_local,enrich,unify_evidence,enrich_turn_memory,enrich_event_bridges):apply(engine,r)
    assert (r[1].speaker,r[1].method,r[1].review)==(B,'manual','confirmed')
