import numpy as np
import pytest
from vnvoice.visual_active_speaker import prepare_audio, inspect_asd, LightASDCPU
from vnvoice.visual_motion_evidence import scan_motion


def rows(nfaces=1):
    crop=np.zeros((112,112),np.uint8)
    return [dict(actual_ms=i*40,status='face_present',faces=[dict(tracklet=j,_asd_crop=crop) for j in range(nfaces)]) for i in range(40)]


def test_full_track_and_raw_scores():
    def backend(frames,pcm):
        assert frames.shape==(40,112,112) and len(pcm)==25600
        return np.arange(40)/10
    out=inspect_asd(rows(2),np.ones(25600),0,1600,40,backend,2)
    assert out['calls']==2 and out['status']=='experimental_scores'
    assert len(out['tracks'])==2 and out['tracks'][0]['raw_logits'][-1]==3.9


def test_missing_or_incomplete_evidence():
    r=rows(); pcm=np.ones(25600)
    def forbidden(*a): pytest.fail('must not infer')
    for a in (None,pcm[:-1]): assert inspect_asd(r,a,0,1600,40,forbidden,2)['calls']==0
    r[20]['faces']=[]
    assert inspect_asd(r,pcm,0,1600,40,forbidden,2)['calls']==0
    r=rows(); r[20]['actual_ms']+=11
    assert inspect_asd(r,pcm,0,1600,40,forbidden,2)['calls']==0
    assert inspect_asd(rows(2),pcm,0,1600,40,forbidden,1)['status']=='budget_deferred'
    assert inspect_asd(rows(),pcm,0,1600,40,forbidden,1,cancel=lambda:True)['status']=='cancelled'


def test_audio_frontend_contract():
    def mfcc(a,rate,**kw):
        assert a.dtype==np.int16 and rate==16000 and kw==dict(numcep=13,winlen=.025,winstep=.01)
        return np.arange(159*13).reshape(159,13)
    x=prepare_audio(np.ones(25600)*.2,40,mfcc)
    assert x.shape==(160,13) and x.dtype==np.float32 and np.array_equal(x[-1],x[0])
    assert prepare_audio(np.zeros(25600),40,mfcc) is None


def test_bad_model_output():
    with pytest.raises(ValueError): inspect_asd(rows(),np.ones(25600),0,1600,40,lambda *a:[float('nan')]*40,1)


def test_scan_integration_no_crops_in_report():
    frame=np.zeros((120,160,3),np.uint8)
    out=scan_motion([(0,3200)],lambda ms:(frame,ms),lambda f:[(.1,.1,.5,.8)],lambda *a:None,lambda a,b:np.ones(25600),step_ms=40,limit=80,scene_cut=lambda *a:False,asd=lambda *a:np.ones(40),asd_limit=1)
    assert out['schema']==4 and out['bursts'][0]['asd']['calls']==1
    assert out['bursts'][1]['asd']['status']=='budget_deferred'
    assert all('_asd_crop' not in f for b in out['bursts'] for row in b['frames'] for f in row['faces'])


def test_cpu_checkpoint_loader_synthetic(tmp_path,monkeypatch):
    import sys,types
    torch=pytest.importorskip('torch')
    repo=tmp_path/'repo'; package=repo/'model'; package.mkdir(parents=True); (package/'__init__.py').write_text('')
    (package/'Model.py').write_text('''import torch
class ASD_Model(torch.nn.Module):
    def __init__(self):
        super().__init__(); self.scale=torch.nn.Parameter(torch.ones(1))
    def forward_audio_frontend(self,x): return x
    def forward_visual_frontend(self,x): return x
    def forward_audio_visual_backend(self,a,v): return torch.ones((v.shape[1],128))*self.scale
''')
    mf=types.ModuleType('python_speech_features'); mf.mfcc=lambda *a,**k:np.ones((160,13)); monkeypatch.setitem(sys.modules,'python_speech_features',mf)
    path=tmp_path/'weights.model'; torch.save({'model.scale':torch.ones(1),'lossAV.FC.weight':torch.zeros((2,128)),'lossAV.FC.bias':torch.tensor([0.,2.])},path)
    # Clean only synthetic module names after standalone-style load.
    try:
        engine=LightASDCPU(repo,path)
        assert np.all(engine(np.zeros((40,112,112),np.uint8),np.ones(25600)*.1)==2)
        assert next(engine.model.parameters()).device.type=='cpu'
        second=LightASDCPU(repo,path)
        assert np.all(second(np.zeros((40,112,112),np.uint8),np.ones(25600)*.1)==2)
    finally:
        for k in ('model.Model','model'): sys.modules.pop(k,None)
