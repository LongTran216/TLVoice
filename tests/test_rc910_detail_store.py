from vnvoice.composer_detail_store import DetailStore
from vnvoice.composer_visualization import collect_detail
from test_rc906_visualization import info
from unittest.mock import patch

def test_accumulate_overlap_and_clear():
    s=DetailStore(); s.put((1,'a',0,100),1); s.put((1,'a',50,150),2)
    assert s.ranges(1,'a',70,80)==[(0,100,1),(50,150,2)]
    assert s.ranges(1,'a',150,200)==[]
    s.clear(); assert not s.keys()

def test_bounded_replace():
    s=DetailStore(2); a=(0,'a',0,1); b=(0,'b',0,1); c=(0,'c',0,1)
    s.put(a,1); s.put(b,2); s.put(a,3); s.put(c,4)
    assert s.keys()==(a,c)

def test_skip_known_exact_range(tmp_path):
    p=tmp_path/'a'; p.touch(); data=info([p],[3600]); key=(0,str(p),1800000,1810000)
    with patch('vnvoice.composer_visualization.viewport_thumbnails') as v,patch('vnvoice.timeline_media.viewport_audio',return_value=[.2]*512) as a:
        result=collect_detail(data,(1800,1810),existing=(key,)); assert len(result)==1
        v.assert_not_called(); a.assert_called_once()
