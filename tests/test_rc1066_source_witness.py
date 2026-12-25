import pytest
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.story_narrative_resolution import resolve_solitary_runs
from vnvoice.story_identity_graph import IdentityGraph
from vnvoice.story_discourse_grounding import resolve
from vnvoice.story_scene_ai import scene_review
from test_rc1066_author_continuity import rows
from test_rc1066_identity_graph import A,B,C,KNOWN,idx

def solo(r):return resolve_solitary_runs(r,idx(r))

def test_positive_solitude_is_not_a_single_named_mention():
    r=rows(f'Trong đất hoang chỉ còn lại {B} một mình. {B} nhíu mày, lẩm bẩm nói: ','“Nàng là ai nhỉ?”','\n','“Thôi được!”','\n','“Bây giờ việc cấp bách là luyện tập!”','\nHắn đứng dậy.')
    original=''.join(x.text for x in r)
    assert solo(r)=={3:B,5:B}
    assert ''.join(x.text for x in r)==original and r[3].review=='suggested'

@pytest.mark.parametrize('lead,second,gap',[
    (f'{B} nhíu mày, lẩm bẩm nói: ','“Thôi được!”','\n'),
    (f'Nếu chỉ còn lại {B} một mình. {B} lẩm bẩm nói: ','“Thôi được!”','\n'),
    (f'Chỉ còn lại {B} một mình. {C} lẩm bẩm nói: ','“Thôi được!”','\n'),
    (f'Chỉ còn lại {B} một mình. {B} nói: ','“Thôi được!”','\n'),
    (f'Chỉ còn lại {B} một mình. {B} lẩm bẩm nói: ','“Vâng.”','\n'),
    (f'Chỉ còn lại {B} một mình. {B} lẩm bẩm nói: ','“Thôi được!”','\n\n'),
    (f'Chỉ còn lại {B} một mình. {B} lẩm bẩm nói: ','“Thôi được, ngươi đi đi.”','\n'),
    (f'Chỉ còn lại {B} một mình. {B} lẩm bẩm nói: ','“Ta phải nghe thấy giọng nói.”','\n'),
])
def test_solitude_veto(lead,second,gap):
    r=rows(lead,'“Ta không hiểu.”',gap,second)
    assert not solo(r)

def test_solitude_manual_competing_role_preserved():
    r=rows(f'Chỉ còn lại {B} một mình. {B} lẩm bẩm nói: ','“Ta không hiểu.”','\n','“Thôi được!”')
    r[3].speaker=C;r[3].review='confirmed';r[3].method='manual'
    assert not solo(r) and r[3].speaker==C

def test_direct_naming_uses_same_family_barriers_as_rename():
    r=rows('Cô gái áo trắng gật đầu, nói: ','“Đi!”',f'\nMột cô gái xuất hiện. Cô gái áo trắng tên là {A}.')
    resolve(r,idx(r));assert r[1].speaker==UNKNOWN

def test_direct_naming_no_barrier_still_works():
    r=rows('Cô gái áo trắng gật đầu, nói: ','“Đi!”',f'\nCô gái áo trắng tên là {A}.')
    resolve(r,idx(r));assert r[1].speaker==A

def test_source_excerpts_preserve_original_and_are_not_candidates():
    r=rows(f'{B} bước tới. {B} nhíu mày. Cô gái gật đầu, nói: ','“Ta đồng ý luyện kiếm cùng ngươi, Tuyết Nhi.”',f'\nChương 2\nKể từ khi {A} đồng ý luyện kiếm cùng {C}, mọi người đã biết. Cô gái tên là {A}. Thiếu niên tên là {C}.')
    source=''.join(x.text for x in r); seen=[]
    def fake(e,m,p,verify=False):
        if 1 not in p['targets']:return {'results':[]}
        seen.append((verify,p))
        a=next(x for x in p['anonymous_candidates'] if x['target']==1)
        return {'results':[{'id':1,'speaker':a['label'],'evidence':[{'id':a['evidence_row'],'quote':a['quote']}]}]}
    out,stats=scene_review(source,r,endpoint='x',model='x',budget=10,probe=False,request=fake,chronological=True)
    assert len(seen)==2 and stats['identity_source_groups']>=1
    p,q=seen[0][1],seen[1][1];assert p['identity_source_excerpts']==q['identity_source_excerpts']
    assert not q.get('identity_event_hints') and not q.get('identity_retrieval_hints') and A not in q['candidates']
    for e in q['identity_source_excerpts']:assert source[e['start']:e['end']]==e['text'] and 'candidate' not in e
    assert out[1].speaker!=A

def test_remote_quote_cannot_be_local_attribution():
    r=rows(f'{B} bước tới. {B} nhíu mày. Cô gái gật đầu, nói: ','“Ta đồng ý luyện kiếm cùng ngươi, Tuyết Nhi.”',f'\nChương 2\nKể từ khi {A} đồng ý luyện kiếm cùng {C}, mọi người đã biết. Cô gái tên là {A}. Thiếu niên tên là {C}.')
    def fake(e,m,p,verify=False):
        if 1 not in p['targets']:return {'results':[]}
        return {'results':[{'id':1,'speaker':A,'evidence':[{'id':v['row'],'quote':v['text']} for v in p['identity_source_excerpts']]}]}
    out,stats=scene_review(''.join(x.text for x in r),r,endpoint='x',model='x',budget=10,probe=False,request=fake)
    assert out[1].speaker==UNKNOWN and stats['accepted']==0

def test_validation_diagnostics_distinguish_abstention_invalid_and_missing():
    from vnvoice.story_scene_ai import validated
    r=rows(f'{B} đứng dậy.','“Đi!”','\n','“Về!”','\n','“Đợi!”')
    p={'context':[{'id':i,'kind':x.kind,'type':x.subtype,'text':x.text} for i,x in enumerate(r)],'targets':[1,3,5],'candidates':[B]}
    reasons={};out=validated({'results':[{'id':1,'speaker':None},{'id':3,'speaker':B,'evidence':[{'id':0,'quote':'không tồn tại'}]}]},p,r,idx(r),diagnostics=reasons)
    assert not out and reasons=={1:'abstained',3:'invalid_citation',5:'omitted'}

def test_report_separate_reader_and_author_outcomes():
    r=rows('Cô gái nói: ','“Đi!”')
    def fake(e,m,p,verify=False):
        a=p['anonymous_candidates'][0]
        return {'results':[{'id':1,'speaker':None if verify else a['label'],'evidence':[{'id':a['evidence_row'],'quote':a['quote']}]}]}
    _,stats=scene_review(''.join(x.text for x in r),r,endpoint='x',model='x',budget=2,probe=False,request=fake)
    assert stats['validation_reasons']=={'reader':{'accepted':1},'author':{'abstained':1}}
    assert stats['agreement_outcomes']['author_not_accepted']==1
