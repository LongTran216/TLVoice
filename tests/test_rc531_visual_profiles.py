import pytest
from vnvoice.visual_speaker_workspace import profile_summary, valid_model_paths

def fixture():
    report={'source':['x'],'rows':[dict(row=i,start_ms=i*2000,end_ms=i*2000+1800,label=l,locked=False) for i,l in [(1,'A'),(2,'A'),(3,'B'),(4,'C')]]}
    result={'source':['x'],'results':[dict(row=i,start_ms=i*2000,end_ms=i*2000+1600,audio_label=l,status=s) for i,l,s in [(1,'A','experimental_association'),(2,'A','no_visible_face_audio_retained'),(3,'B','insufficient_evidence')]]}
    return report,result

def test_summary():
    a,b=fixture(); p={x['label']:x for x in profile_summary(a,b)}
    assert (p['A']['linked'],p['A']['no_face'],p['A']['reviewed'])==(1,1,2)
    assert p['B']['uncertain']==1 and p['C']['reviewed']==0

@pytest.mark.parametrize('kind',['source','duplicate','label','time'])
def test_invalid(kind):
    a,b=fixture()
    if kind=='source': b['source']=['y']
    elif kind=='duplicate': b['results'].append(b['results'][0])
    elif kind=='label': b['results'][0]['audio_label']='B'
    else: b['results'][0]['end_ms']=99999
    with pytest.raises(ValueError): profile_summary(a,b)

def test_paths(tmp_path):
    m=tmp_path/'a.onnx'; w=tmp_path/'a.model'; m.touch(); w.touch()
    paths=list(map(str,(m,tmp_path,w)))
    assert valid_model_paths(paths)
    w.unlink(); assert not valid_model_paths(paths)
