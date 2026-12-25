import pytest
from vnvoice.story_narrative_v2 import review, validate
from vnvoice.story_reader_author import collect
from vnvoice.story_dynamic_identity import inspect_identities
from test_rc1066_identity_authorization import fixture,packet,answer,A,B
from test_rc1066_author_continuity import rows


def test_remote_identity_requires_separate_local_ownership():
    r=fixture();p,ix,an=packet(r);item=answer(p,an)
    ledger=collect(r,ix,grounded=True)
    result,reasons=validate({'results':[item]},p,r,'hash',ledger,an)
    assert result[1][0]==A and reasons[1]=='accepted_identity_link'
    assert len(result[1][1])==4

@pytest.mark.parametrize('mutation',['no_identity','one_address','fake_quote','other_row','remote_local','wrong_local','wrong_name','duplicate','no_anchor'])
def test_remote_veto(mutation):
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
    assert not validate({'results':[item]},p,r,'hash',collect(r,ix,grounded=True),an)[0]


def test_direct_anonymous_identity_is_stable_and_blocks_named_object():
    r=fixture();p,ix,an=packet(r);p['targets']=[1];ledger=collect(r,ix,grounded=True)
    item=dict(id=1,speaker='Cô gái',identity_type='description',evidence=[dict(id=an[1].evidence_row,quote=an[1].quote)])
    assert validate({'results':[item]},p,r,'hash',ledger,an)[0][1][0]==an[1].label
    item.update(speaker=B,identity_type='name')
    assert not validate({'results':[item]},p,r,'hash',ledger,an)[0]


def test_integration_blind_source_memory(tmp_path):
    r=fixture();source=''.join(x.text for x in r);seen=[]
    def provider(e,m,p,verify=False):
        assert not any('known_speaker' in x for x in p['context'])
        for x in p.get('identity_source_excerpts',[]):assert source[x['start']:x['end']]==x['text']
        for x in p.get('historical_evidence',[]):
            assert source[x['start']:x['end']]==x['quote'] and x['end']<=r[p['context'][0]['id']].start
        for bridge in p.get('identity_authorizations',[]):
            if any(t['id']==1 for t in bridge['targets']):
                seen.append((verify,p))
                a=next(x for x in p['anonymous_candidates'] if x['target']==1)
                return {'results':[dict(id=1,speaker=A,evidence=[dict(id=a['evidence_row'],quote=a['quote'])],identity_evidence=[dict(id=w['id'],quote=w['quote']) for w in bridge['witnesses']])]}
        return {'results':[]}
    out,stats=review(source,r,endpoint='x',model='x',probe=False,request=provider,evidence_path=tmp_path/'evidence.db')
    assert seen[0][0] is False and seen[1][0] is True and seen[0][1]==seen[1][1]
    assert out[1].speaker==A and stats['identity_link_agreements']==1
    assert ''.join(x.text for x in out)==source and (tmp_path/'evidence.db').exists()


def test_optional_memory_trim_before_splitting(monkeypatch):
    from vnvoice.story_identity_graph import IdentityGraph
    from vnvoice.story_scene_ai import ContextTooLarge
    r=rows('La Thiên nói: ','“Đi thôi.”','\nLa Thiên đi về nhà.')
    monkeypatch.setattr(IdentityGraph,'source_excerpts',lambda *a,**kw:[dict(row=2,start=r[2].start,end=r[2].end,text=r[2].text)])
    seen=[]
    def provider(e,m,p,verify=False):
        seen.append((verify,p))
        if 'identity_source_excerpts' in p:raise ContextTooLarge(9999,8192)
        return {'results':[dict(id=1,speaker='La Thiên',evidence=[dict(id=0,quote='La Thiên nói:')])]}
    out,stats=review(''.join(x.text for x in r),r,endpoint='x',model='x',probe=False,request=provider)
    assert stats['memory_trimmed_groups']==1 and stats['overflow_replanned_groups']==0
    assert stats['completed_targets']==1 and out[1].speaker=='La Thiên'
    assert seen[-1][1]==seen[-2][1] and 'identity_source_excerpts' not in seen[-1][1]
