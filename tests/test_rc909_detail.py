from unittest.mock import patch
from test_rc906_visualization import info
from vnvoice.composer_visualization import detail_plan, collect_detail

def test_long_source(tmp_path):
    p=tmp_path/'a'; p.touch(); data=info([p],[3600])
    assert detail_plan(data,(1800,1810))==[(0,str(p),1800000,1810000),(1,str(p),1800000,1810000)]

def test_budget(tmp_path):
    paths=[tmp_path/str(i) for i in range(10)]
    for p in paths:p.touch()
    plan=detail_plan(info(paths,[1000]*10),(0,10000))
    assert sum(b-a for m,p,a,b in plan if m==1)==600000
    assert sum(m==0 for m,*_ in plan)==8

def test_local_range(tmp_path):
    p=tmp_path/'a'; p.touch(); data=info([p],[3600])
    with patch('vnvoice.composer_visualization.viewport_thumbnails',return_value=[(1805000,b'\xff\xd8ok')]),patch('vnvoice.timeline_media.viewport_audio',return_value=[.2]*512) as a:
        result=collect_detail(data,(1800,1810)); assert len(result)==2
        a.assert_called_once_with(str(p),'composer-detail',1800000,1810000,512)
