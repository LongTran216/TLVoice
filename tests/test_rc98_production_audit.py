from vnvoice.production_audit import audit, make_stamp, stamp_status
from vnvoice.video_tools import Cue
import json


def test_stamp_roundtrip(tmp_path):
    a=tmp_path/'a.mp4'; b=tmp_path/'b.wav'; a.write_bytes(b'a'); b.write_bytes(b'b')
    s=json.loads(json.dumps(make_stamp(a,b,'x')))
    assert stamp_status(s,a,b,'x')=='current'
    assert stamp_status(s,a,b,'y')=='stale'
    b.write_bytes(b'changed')
    assert stamp_status(s,a,b,'x')=='stale'
    c=tmp_path/'c.wav'; c.write_bytes(b'c')
    assert stamp_status(s,a,c,'x')=='unknown'
    assert stamp_status(None,a,b,'x')=='unknown'


def test_structure():
    cues=[Cue(0,500,'我'),Cue(300,800,'朋友'),Cue(3000,4000,'你好世界')]
    r=audit(cues)
    assert r['caption_union_ms']==1800
    assert r['overlap_excess_ms']==200
    assert r['internal_gaps_2s']==1
    assert r['short_under_1s']==2
    assert r['one_two_chars']==2
    assert cues[0].text=='我'


def test_empty():
    assert audit([])['cue_count']==0


def test_benchmark_p95():
    from vnvoice.subtitle_benchmark import boundary_metrics
    r=boundary_metrics([Cue(0,1000,'abc')],[Cue(50,1100,'abc')])
    assert r['onset']['p95_absolute_ms']==50
    assert r['offset']['p95_absolute_ms']==100
