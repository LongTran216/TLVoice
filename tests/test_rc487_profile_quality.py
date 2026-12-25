import numpy as np
from vnvoice.speaker_profile_quality import suggested_samples, diagnose
from vnvoice.speaker_acoustic_fusion import propose
from test_rc482_acoustic_fusion import fixture

def test_suggestions():
    rows=[dict(row=i,start_ms=i*4000,end_ms=i*4000+3000,label='A',group='known',locked=i==5) for i in range(1,7)]
    rows[0]['reason']='weak_model'; rows[1]['label']='Nam'
    assert suggested_samples({'rows':rows})=={'A':[5,3,4,6]}

def test_overlap():
    rows=[dict(row=i,start_ms=i*1000,end_ms=i*1000+1500,label='A',group='known') for i in range(1,4)]
    assert suggested_samples({'rows':rows})=={}

def test_diagnose():
    a=np.array([1.,0.]); b=np.array([0.,1.])
    q=diagnose([(1,a,'a'),(2,b,'b'),(3,a,'a'),(4,None,None)])
    assert q==dict(missing_rows=[4],duplicate_rows=[1,3],conflicting_pairs=[[1,2],[2,3]],unique_samples=2)

def test_fusion_reports_conflict():
    f=fixture(); r=propose(*f[:4],lambda x:[1,0]); assert r['cross_profile_conflicts']==[['A','B']]; assert r['results'][0]['identity'] is None

def test_fusion_reports_bad_anchor():
    f=fixture(); r=propose(*f[:4],lambda x:[1,0] if x[0]<.03 else [0,1]); assert r['profile_quality']['A']['conflicting_pairs']==[[1,2]]; assert r['results'][0]['identity'] is None
