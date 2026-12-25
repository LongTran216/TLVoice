from vnvoice.visual_tracklets import Tracklets
from vnvoice.visual_speech_probe import scan
import pytest
A=(.1,.1,.2,.2); B=(.6,.1,.2,.2)

def test_reorder():
    t=Tracklets(); assert [x['tracklet'] for x in t.update(0,[A,B])]==[1,2]
    assert [x['tracklet'] for x in t.update(500,[B,A])]==[2,1]

def test_cut_and_gap():
    t=Tracklets(); t.update(0,[A]); assert t.update(500,[A],cut=True)[0]['tracklet']==2
    assert t.update(1500,[A])[0]['tracklet']==3

def test_ambiguous():
    t=Tracklets(); t.update(0,[A,A]); assert t.update(500,[A])[0]['tracklet']==3

def test_no_face_break():
    t=Tracklets(); t.update(0,[A]); t.update(500,[]); assert t.update(700,[A])[0]['tracklet']==2

def test_invalid():
    with pytest.raises(ValueError): Tracklets().update(0,[(0,0,0,1)])

def test_scan_missing():
    out=scan([(0,1500)],lambda ms:(None,None) if ms==750 else (object(),ms),lambda f:[A],track=True,scene_cut=lambda a,b:False)
    assert out['schema']==2 and out['frames'][0]['faces'][0]['tracklet']==1 and out['frames'][2]['faces'][0]['tracklet']==2
    assert 'not active speaker' in out['scope']

def test_scan_cut():
    out=scan([(0,1000)],lambda ms:(object(),ms),lambda f:[A],track=True,scene_cut=lambda a,b:True)
    assert [r['faces'][0]['tracklet'] for r in out['frames']]==[1,2]
