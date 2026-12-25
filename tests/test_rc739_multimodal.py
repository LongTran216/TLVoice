import pytest
from test_rc528_av_fusion import fixture, status
from vnvoice.visual_speaker_fusion import fuse

@pytest.mark.parametrize('kind',['duplicate','missing','contradictory','invalid_id','too_many'])
def test_inconsistent_faces_do_not_associate(kind):
    a,v=fixture(); f=v['bursts'][0]['frames'][4]
    if kind=='duplicate': f['faces'].append(dict(tracklet=0))
    elif kind=='missing': f['faces']=[]
    elif kind=='contradictory': f['status']='no_face_detected'
    elif kind=='invalid_id': f['faces'][0]['tracklet']=True
    else: f['faces']=[dict(tracklet=k) for k in range(9)]
    assert status(a,v)=='incomplete_visual_competitors'
    assert fuse(a,v)['results'][0]['tracklet'] is None


def test_no_face_conflicting_scores():
    a,v=fixture(())
    v['bursts'][0]['asd']['tracks']=[dict(tracklet=1,raw_logits=[3.]*40)]
    assert status(a,v)=='incomplete_visual_competitors'

def test_no_face_valid_without_scores():
    a,v=fixture(())
    v['bursts'][0]['asd']['status']='insufficient_evidence'
    assert status(a,v)=='no_visible_face_audio_retained'

def test_boolean_logit_track_id_rejected():
    a,v=fixture(); v['bursts'][0]['asd']['tracks'][1]['tracklet']=True
    with pytest.raises(ValueError): fuse(a,v)
