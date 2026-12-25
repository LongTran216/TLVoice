import pytest
from test_rc547_av_resolution import fixture
from vnvoice.unified_av_resolution import proposals, review_queue, resolve

@pytest.mark.parametrize('row,start,end', [(1,-1,1600),(2,2000,2000),(2,4000,3600),(1,True,1600),(1,0,1600.5)])
def test_invalid_intervals_rejected_at_apply(row,start,end):
    a,b,c=fixture()
    a['rows'][row-1].update(start_ms=start,end_ms=end)
    c[row-1].start_ms=start; c[row-1].end_ms=end
    assert proposals(a,b)['results']==[]
    assert review_queue(a,b)==[]
    with pytest.raises(ValueError): resolve(a,b,[2],c,[],{})

@pytest.mark.parametrize('identity',['A','X'])
def test_repeated_anchor_not_evidence(identity):
    a,b,c=fixture(); b['acoustic']['anchors'].append(dict(row=1,identity=identity))
    assert proposals(a,b)['results']==[]
    with pytest.raises(ValueError): resolve(a,b,[2],c,[],{})

def test_duplicate_report_rows_rejected():
    a,b,c=fixture(); a['rows'].append(dict(a['rows'][0]))
    with pytest.raises(ValueError): review_queue(a,b)

def test_valid_queue_and_apply_match():
    a,b,c=fixture(); assert review_queue(a,b)[0]['row']==2
    assert resolve(a,b,[2],c,[],{})==[(1,'A')]
