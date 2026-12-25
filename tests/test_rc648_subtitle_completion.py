from types import SimpleNamespace as C
from vnvoice.subtitle_completion import completion_status,selection_indices

def cue(a,b,t='lời'): return C(start_ms=a,end_ms=b,text=t)

def test_missing_and_invalid_map():
    assert completion_status(None,[])['stage']=='scan'
    assert completion_status([],[])['total_ms']==0
    assert completion_status([(0,1000)],[cue(0,400)])['gaps']==((400,1000),)
    assert completion_status([(0,1000)],[cue(0,1000)])['stage']=='verify'

def test_placeholder_not_coverage():
    assert completion_status([(0,1000)],[cue(0,1000,'Phụ đề mới')])['missing_ms']==1000

def test_bulk_selection_modes():
    rows=[cue(0,100),cue(100,200),cue(200,300)]
    risk={(200,300,'lời')}
    assert selection_indices(rows,{1},risk,'all')=={0,1,2}
    assert selection_indices(rows,{1},risk,'safe')=={0}
    assert selection_indices(rows,{1},risk,'none')==set()
