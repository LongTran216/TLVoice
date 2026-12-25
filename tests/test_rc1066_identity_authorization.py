"""Regression: a remote spelling is not proof of local speaker ownership."""
import pytest
from vnvoice.story_identity_graph import IdentityGraph
from vnvoice.story_identity_authorization import IdentityAuthorization
from vnvoice.story_dynamic_identity import inspect_identities
from vnvoice.story_reader_author import collect
from vnvoice.story_scene_ai import validated, scene_review
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from test_rc1066_author_continuity import rows
from test_rc1066_identity_graph import A,B,C,KNOWN,idx

def fixture(barrier='',second='“Muội muội Tuyết Nhi...”',lead='Cô gái trừng mắt nhìn La Lâm, nói: ',extra=''):
    return rows(lead,'“Đi thôi.”',f'\n{barrier}La Lâm quay người nhìn cô gái, nói: ','“Muội muội Tuyết Nhi, nghe ta!”','\nCô gái im lặng. La Lâm nói: ',second,'\nCô gái nhíu mày.\nChương 2\n'+'Cô gái tên là '+A+'. '+A+' bước tới. '+A+' nhíu mày. '+C+' nhìn quanh. '+extra)

def packet(r):
    ix=idx(r);graph=IdentityGraph(r,ix);auth=IdentityAuthorization(graph)
    p=dict(context=[dict(id=j,kind=x.kind,text=x.text,type=x.subtype) for j,x in enumerate(r[:6])],targets=[1],candidates=[B,C],identity_authorizations=auth.candidates([1],0,6))
    an={e.row:e for e in inspect_identities(r,ix)}
    return p,ix,an

def answer(p,an):
    return dict(id=1,speaker=A,evidence=[dict(id=an[1].evidence_row,quote=an[1].quote)],identity_evidence=[dict(id=w['id'],quote=w['quote']) for w in p['identity_authorizations'][0]['witnesses']])

def test_direct_local_owner_and_remote_identity_are_separate():
    r=fixture();p,ix,an=packet(r);assert p['identity_authorizations'][0]['candidate']==A and A not in p['candidates']
    assert all(''.join(x.text for x in r)[v['start']:v['end']]==v['text'] for v in p['identity_authorizations'][0]['nearby_context'])
    result=answer(p,an);why={};out=validated({'results':[result]},p,r,ix,collect(r,ix,grounded=True),an,why)
    assert out[1][0]==A and why[1]=='accepted_identity_link'
    assert len(out[1][1])==4
    assert r[1].speaker==UNKNOWN

@pytest.mark.parametrize('mutation',['no_identity','one_address','fake_quote','other_row','remote_local','wrong_local','wrong_name','duplicate','no_anchor'])
def test_link_veto(mutation):
    r=fixture();p,ix,an=packet(r);item=answer(p,an)
    if mutation=='no_identity':item.pop('identity_evidence')
    elif mutation=='one_address':item['identity_evidence'].pop(0)
    elif mutation=='fake_quote':item['identity_evidence'][0]['quote']+='!' 
    elif mutation=='other_row':item['identity_evidence'][0]['id']=1
    elif mutation=='remote_local':item['evidence']=[item['identity_evidence'][-1]]
    elif mutation=='wrong_local':item['evidence']=[dict(id=2,quote='La Lâm quay người nhìn cô gái, nói:')]
    elif mutation=='wrong_name':item['speaker']='Trần Tuyết Nhi'
    elif mutation=='duplicate':item['identity_evidence']=[item['identity_evidence'][0]]*3
    elif mutation=='no_anchor':an={}
    assert not validated({'results':[item]},p,r,ix,collect(r,ix,grounded=True),an)

@pytest.mark.parametrize('barrier',['Chương 2\n','***\n','Một cô gái xuất hiện. ','Cô gái rời đi. '])
def test_barrier_stops_name_retrieval(barrier):
    p,_,_=packet(fixture(barrier));assert not p['identity_authorizations']

def test_one_address_insufficient():
    p,_,_=packet(fixture(second='“Đi đi!”'));assert not p['identity_authorizations']

def test_competing_full_name_suffix():
    r=fixture(extra='Trần Tuyết Nhi bước tới. Trần Tuyết Nhi cười.')
    ix=CharacterIndex(r,{**KNOWN,'trần tuyết nhi':'Trần Tuyết Nhi'},include_anchors=False)
    assert not IdentityAuthorization(IdentityGraph(r,ix)).candidates([1],0,6)

def test_no_direct_owner_when_descriptor_is_object():
    r=fixture(lead='La Lâm trừng mắt nhìn cô gái, nói: ');p,ix,an=packet(r)
    assert p['identity_authorizations'] and 1 not in an
    item=dict(id=1,speaker=A,evidence=[dict(id=0,quote=r[0].text),dict(id=2,quote=r[2].text)],identity_evidence=[dict(id=w['id'],quote=w['quote']) for w in p['identity_authorizations'][0]['witnesses']])
    assert not validated({'results':[item]},p,r,ix,collect(r,ix,grounded=True),an)

def test_confirmed_and_existing_names_not_replaced_by_retrieval():
    for review in ('suggested','confirmed'):
        r=fixture();r[1].speaker=B;r[1].review=review
        p,_,_=packet(r);assert not p['identity_authorizations']

def test_integration_two_blind_passes_and_history(tmp_path):
    r=fixture();source=''.join(x.text for x in r); seen=[]
    def provider(e,m,p,verify=False):
        if 1 not in p['targets'] or not p.get('identity_authorizations'):return {'results':[]}
        bridge=next((b for b in p['identity_authorizations'] if any(t['id']==1 for t in b['targets'])),None)
        if not bridge:return {'results':[]}
        a=next(x for x in p['anonymous_candidates'] if x['target']==1)
        seen.append(verify)
        return {'results':[dict(id=1,speaker=A,evidence=[dict(id=a['evidence_row'],quote=a['quote'])],identity_evidence=[dict(id=w['id'],quote=w['quote']) for w in bridge['witnesses']])]}
    out,stats=scene_review(source,r,endpoint='x',model='x',budget=20,probe=False,request=provider,chronological=True,evidence_path=tmp_path/'evidence.db')
    assert seen==[False,True] and stats['identity_link_agreements']==1 and out[1].speaker==A and out[1].review=='suggested'
    assert ''.join(x.text for x in out)==source and len(stats['identity_link_details'][0]['reader'])==4
