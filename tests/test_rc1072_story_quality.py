from test_rc1066_narrative_v2 import fixture, run, provider


def test_empty_reader_preserves_result_and_saves_call():
    def p(e,m,prompt,verify=False):
        return provider(e,m,prompt,verify) if verify else {'results': []}
    old,a=run(fixture(),p)
    new,b=run(fixture(),p,skip_empty_verification=True)
    assert new==old
    assert a['calls']==2 and b['calls']==1
    assert b['verification_skipped_empty_reader']==1
    assert a['agreement_outcomes']==b['agreement_outcomes']


def test_valid_reader_still_requires_blind_author():
    old,a=run(fixture())
    new,b=run(fixture(),skip_empty_verification=True)
    assert new==old and a['calls']==b['calls']==2
    assert b['verification_skipped_empty_reader']==0


def test_confirmed_preserved():
    r=fixture();r[1].review='confirmed'
    out,s=run(r,lambda *a,**kw:{'results':[]},skip_empty_verification=True)
    assert out[1]==r[1] and s['calls']==1
