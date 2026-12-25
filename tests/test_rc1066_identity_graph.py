import pytest
from vnvoice.story_identity_graph import IdentityGraph
from vnvoice.story_discourse_grounding import resolve,evidence
from vnvoice.story_reader_author import collect
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.story_scene_ai import scene_review
from test_rc1066_author_continuity import rows

A='Lý Tuyết Nhi';B='La Thiên';C='La Lâm'
KNOWN={x.casefold():x for x in (A,B,C)}
def idx(r):return CharacterIndex(r,KNOWN,include_anchors=False)
RENAME='Cô gái áo trắng... Không đúng, bây giờ phải gọi là cô gái yếm trắng.'
NAME=f'Cô gái yếm trắng tên là {A}.'

def test_scoped_rename_then_name():
    r=rows('Cô gái áo trắng gật đầu, nói: ','“Đi thôi.”','\n'+RENAME+' '+NAME)
    graph=IdentityGraph(r,idx(r));assert {e.kind for e in graph.edges}=={'rename','name'}
    p=graph.paths('cô gái áo trắng',0);assert len(p)==1 and p[0][0]==A
    _,_,facts=evidence(r,idx(r));assert {f.rule for f in facts[1]}>={'world-scoped-before','world-identity-intro','world-identity-rename'}
    original=''.join(x.text for x in r);resolve(r,idx(r));assert r[1].speaker==A and r[1].review=='suggested'
    assert ''.join(x.text for x in r)==original
    l=collect(r,idx(r),grounded=True)[1];assert any(f.role=='identity' and f.pattern.endswith('world-identity-rename') for f in l.evidence)
    assert all(original[f.start:f.end].strip() for f in l.evidence)

@pytest.mark.parametrize('barrier',['\nChương 2\n','\n***\n',' Một cô gái xuất hiện. ',' Cô gái áo trắng rời đi. '])
def test_barrier_stops_graph(barrier):
    r=rows('Cô gái áo trắng gật đầu, nói: ','“Đi thôi.”','\n'+barrier+RENAME+' '+NAME)
    assert not IdentityGraph(r,idx(r)).paths('cô gái áo trắng',0)
    resolve(r,idx(r));assert r[1].speaker==UNKNOWN

def test_conflicting_names_block_new_link():
    r=rows('Cô gái áo trắng gật đầu, nói: ','“Đi thôi.”','\n'+RENAME+' '+NAME+' Cô gái yếm trắng tên là La Thiên.')
    resolve(r,idx(r));assert r[1].speaker==UNKNOWN

def test_confirmed_unchanged():
    r=rows('Cô gái áo trắng gật đầu, nói: ','“Đi thôi.”','\n'+RENAME+' '+NAME)
    r[1].speaker=B;r[1].review='confirmed';r[1].method='manual'
    resolve(r,idx(r));assert r[1].speaker==B and r[1].review=='confirmed'

def test_quote_is_not_author_rename():
    r=rows('Cô gái áo trắng gật đầu, nói: ','“'+RENAME+' '+NAME+'”')
    assert not IdentityGraph(r,idx(r)).edges

def test_short_name_is_only_retrieval_hint_and_offsets():
    r=rows('Mọi người im lặng.','“Tuyết Nhi, nghe ta!”',f'\n{A} bước tới. {A} nhíu mày.')
    graph=IdentityGraph(r,idx(r));h=graph.hints(0,2)
    assert len(h)==1 and h[0]['candidate']==A and h[0]['status']=='unverified-short-name'
    source=''.join(x.text for x in r);assert source[h[0]['name_start']:h[0]['name_end']]==A
    assert not graph.hints(2,3)

def test_ambiguous_short_name_rejected():
    r=rows('Mọi người im lặng.','“Tuyết Nhi, nghe ta!”',f'\n{A} bước tới. Trần Tuyết Nhi nhíu mày.')
    i=CharacterIndex(r,{**KNOWN,'trần tuyết nhi':'Trần Tuyết Nhi'},include_anchors=False)
    assert not IdentityGraph(r,i).hints(0,2)

def test_retrospective_event_hint_is_not_ownership():
    r=rows('Cô gái gật đầu, nói: ','“Ta đồng ý luyện kiếm cùng ngươi.”',f'\nChương 2\nKể từ khi {A} đồng ý luyện kiếm cùng {C}, mọi người đã biết. {A} nói chuyện. {C} nhíu mày.')
    g=IdentityGraph(r,idx(r));h=g.event_hints([1]);assert len(h)==1 and h[0]['candidate']==A and h[0]['partner_candidate']==C
    assert h[0]['status']=='unverified-event-match'
    s=''.join(x.text for x in r);assert s[h[0]['event_start']:h[0]['event_end']]==h[0]['event_quote']
    resolve(r,idx(r));assert r[1].speaker==UNKNOWN

def test_competing_retrospective_events_rejected():
    r=rows('Cô gái gật đầu, nói: ','“Ta đồng ý luyện kiếm cùng ngươi.”',f'\nKể từ khi {A} đồng ý luyện kiếm cùng {C}, mọi người đã biết. Sau khi {B} đồng ý luyện kiếm cùng {C}, họ rời đi.')
    assert not IdentityGraph(r,idx(r)).event_hints([1])

def test_hints_not_validation_or_second_pass():
    r=rows(f'{B} bước tới. {B} nhíu mày. Cô gái gật đầu, nói: ','“Ta đồng ý luyện kiếm cùng ngươi, Tuyết Nhi.”',f'\nChương 2\nKể từ khi {A} đồng ý luyện kiếm cùng {C}, mọi người đã biết. Cô gái tên là {A}. Thiếu niên tên là {C}.')
    prompts=[]
    def fake(e,m,p,verify=False):
        if 1 not in p['targets']:return {'results':[]}
        prompts.append((verify,p))
        # Provisional response with an actual local direct source citation.
        a=next(x for x in p['anonymous_candidates'] if x['target']==1)
        return {'results':[{'id':1,'speaker':a['label'],'evidence':[{'id':a['evidence_row'],'quote':a['quote']}]}]}
    source=''.join(x.text for x in r);out,stats=scene_review(source,r,endpoint='x',model='x',budget=10,probe=False,request=fake,chronological=True)
    assert len(prompts)==2 and prompts[0][1]['identity_event_hints'] and prompts[0][1]['identity_retrieval_hints']
    assert not prompts[1][1].get('identity_event_hints') and not prompts[1][1].get('identity_retrieval_hints')
    assert out[1].speaker!=A and A not in prompts[0][1]['candidates']
    assert stats['anonymous_accepted']==1

def test_feedback_exports_identity_graph(tmp_path):
    import json,zipfile
    from contextlib import closing
    from vnvoice.character_director import project_db,save_chapter,parse_story
    from vnvoice.story_feedback import export_feedback
    s='Cô gái áo trắng gật đầu, nói: “Đi thôi.”\n'+RENAME+' '+NAME
    path=tmp_path/'project.db'
    with closing(project_db(path)) as db:
        save_chapter(db,'1',s,parse_story(s))
    dest=tmp_path/'feedback.zip';export_feedback(path,'1',dest)
    with zipfile.ZipFile(dest) as z:
        data=json.loads(z.read('identity_graph.json'))
        assert z.read('source.txt').decode()==s
    assert data['weak_hints_are_not_confirmed'] and any(e['kind']=='rename' for e in data['edges'])
