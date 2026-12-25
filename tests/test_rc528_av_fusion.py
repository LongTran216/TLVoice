import copy
import pytest
from vnvoice.visual_speaker_fusion import fuse


def fixture(scores=(3.,-1.)):
    audio=dict(source=['video',1,2,3,4],rows=[dict(row=1,start_ms=0,end_ms=2000,label='Speaker 1',locked=True)])
    frames=[dict(actual_ms=i*40,status='face_present' if scores else 'no_face_detected',faces=[dict(tracklet=k) for k in range(len(scores))]) for i in range(40)]
    visual=dict(source=audio['source'][:],schema=4,cancelled=False,bursts=[dict(start_ms=0,end_ms=1600,audio_status='available',frames=frames,asd=dict(status='experimental_scores',tracks=[dict(tracklet=k,raw_logits=[s]*40) for k,s in enumerate(scores)]))])
    return audio,visual


def status(a,v): return fuse(a,v)['results'][0]['status']


def test_association_read_only_locked():
    a,v=fixture(); original=copy.deepcopy((a,v)); r=fuse(a,v)['results'][0]
    assert r['status']=='experimental_association' and r['tracklet']==0 and r['locked'] and r['audio_label']=='Speaker 1'
    assert (a,v)==original


def test_no_face_keeps_audio():
    a,v=fixture(()); assert status(a,v)=='no_visible_face_audio_retained'


def test_ambiguous_scores():
    a,v=fixture((3.,2.8)); assert status(a,v)=='ambiguous_visual_evidence'
    a,v=fixture((.2,)); assert status(a,v)=='ambiguous_visual_evidence'


def test_incomplete_rival():
    a,v=fixture(); v['bursts'][0]['asd']['tracks'].pop(); assert status(a,v)=='incomplete_visual_competitors'
    a,v=fixture(); v['bursts'][0]['frames'][10]['faces'].pop(); assert status(a,v)=='incomplete_visual_competitors'


def test_overlapping_audio_and_cross_boundary():
    a,v=fixture(); a['rows'].append(dict(row=2,start_ms=900,end_ms=1800,label='Speaker 2',locked=False)); assert status(a,v)=='ambiguous_audio_window'
    a,v=fixture(); a['rows'][0]['end_ms']=1500; assert status(a,v)=='ambiguous_audio_window'


def test_invalid_source_and_cancelled():
    a,v=fixture(); v['source'][1]=42
    with pytest.raises(ValueError): fuse(a,v)
    a,v=fixture(); v['cancelled']=True
    with pytest.raises(ValueError): fuse(a,v)


def test_timestamp_and_invalid_logits():
    a,v=fixture(); v['bursts'][0]['frames'][1]['actual_ms']=55; assert status(a,v)=='insufficient_evidence'
    a,v=fixture(); v['bursts'][0]['asd']['tracks'][0]['raw_logits'][0]=float('nan')
    with pytest.raises(ValueError): fuse(a,v)
