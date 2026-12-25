import pytest
from vnvoice.av_resolution_history import ResolutionHistory


def setup():
    args=('source',(1,2), (('id','new'),), {2}, {'A':'voice'})
    return args, ResolutionHistory.capture(*args, {'rows':[{'label':'B'}]}, [(0,'A')])


def test_restore_after_dialog_closed():
    args,h=setup()
    assert h.restore(*args)==[(0,'B')]

@pytest.mark.parametrize('index,value',[(0,'other'),(1,(1,3)),(2,(('id','edited'),)),(3,{0,2}),(4,{'A':'different'})])
def test_stale(index,value):
    args,h=setup(); args=list(args); args[index]=value
    with pytest.raises(ValueError): h.restore(*args)


def test_empty():
    args,_=setup()
    with pytest.raises(ValueError): ResolutionHistory.capture(*args,{'rows':[]},[])
