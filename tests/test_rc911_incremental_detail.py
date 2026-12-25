from unittest.mock import patch
from vnvoice.composer_visualization import uncovered_audio_ranges, incremental_detail_plan, collect_detail
from test_rc906_visualization import info

def test_union_and_scope():
    known=[(1,'a',0,400),(1,'a',300,600),(1,'a',800,900),(0,'a',0,1000),(1,'b',0,1000)]
    assert list(uncovered_audio_ranges('a',100,1000,known))==[(600,800),(900,1000)]

def test_full_coverage():
    assert list(uncovered_audio_ranges('a',100,200,[(1,'a',0,150),(1,'a',150,300)]))==[]

def test_partial_decode(tmp_path):
    p=tmp_path/'a'; p.touch(); data=info([p],[3600]); path=str(p)
    known=[(0,path,1800000,1810000),(1,path,1800000,1806000)]
    with patch('vnvoice.timeline_media.viewport_audio',return_value=[.2]*512) as a:
        result=collect_detail(data,(1800,1810),existing=known)
        a.assert_called_once_with(path,'composer-detail',1806000,1810000,512)
        assert list(result)==[(1,path,1806000,1810000)]

def test_fragment_budget(tmp_path):
    p=tmp_path/'a'; p.touch(); path=str(p)
    known=[(1,path,i,i+500) for i in range(1000,19000,1000)]
    plan=list(incremental_detail_plan(info([p],[3600]),(0,20),known))
    assert sum(m==1 for m,*_ in plan)==8
    for m,p,a,b in plan:
        if m==1: assert not any(k==1 and q==p and a<y and b>x for k,q,x,y in known)
