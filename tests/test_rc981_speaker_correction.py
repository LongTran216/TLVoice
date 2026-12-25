from test_rc547_av_resolution import fixture
from vnvoice.unified_av_resolution import proposals, resolve
import pytest

@pytest.mark.parametrize('case',['overlap','duplicate','reversed_duplicate'])
def test_nonindependent_pair_cannot_authorize_change(case):
    a,b,c=fixture()
    p=b['pairs'][0]
    if case=='overlap': a['rows'][1]['start_ms']=1000
    elif case=='duplicate': b['pairs'].append(dict(p))
    else: b['pairs'].append(dict(p,rows=[2,1],labels=['B','A']))
    assert proposals(a,b)['results']==[]

def test_touching_pair_allows_explicit_approval():
    a,b,c=fixture(); a['rows'][1]['start_ms']=1600; c[1].start_ms=1600
    assert resolve(a,b,[2],c,[],{})==[(1,'A')]
