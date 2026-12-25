import numpy as np
import pytest
from vnvoice.visual_motion_evidence import burst_plan, inspect_burst, scan_motion, patches, correlation, decode_audio

A=(.1,.1,.3,.4); B=(.6,.1,.3,.4)

def test_dense_budget_not_thinning():
    bursts,total=burst_plan([(0,1000000000)],limit=60)
    assert total==625000 and len(bursts)==3 and sum(len(t) for _,_,t in bursts)==60
    assert all(np.diff(t).tolist()==[80]*19 for _,_,t in bursts)
    assert bursts[-1][0]>600000000

def test_short_and_merged():
    assert burst_plan([(0,100),(80,160)],limit=2)[0]==[(0,160,[0,80])]
    assert burst_plan([],limit=20)==([],0)
    with pytest.raises(ValueError): burst_plan([(0,100)],step_ms=200)

def test_motion_audio_signal_and_stationary_face():
    # Controlled changing mouth patch and RMS, static listener. Not real ASD.
    rng=np.random.default_rng(526); energy=rng.uniform(.01,.04,19)
    pcm=np.repeat(energy,1280).astype(np.float32)
    levels=np.r_[0,np.cumsum(energy)]
    out=scan_motion([(0,1600)],lambda ms:(ms//80,ms),lambda f:[A,B],
        lambda f,b:(np.full((4,4),levels[f] if b[0]<.5 else 0),np.zeros((4,4))),
        lambda a,b:pcm,scene_cut=lambda a,b:False)
    tr=out['bursts'][0]['tracks']; assert tr[0]['motion_pairs']==19
    assert tr[0]['motion_audio_correlation']>.99
    assert tr[1]['motion_audio_correlation'] is None
    assert 'not active speaker' in out['scope']
    assert all('_patch' not in f for r in out['bursts'][0]['frames'] for f in r['faces'])

def test_audio_only_not_silence():
    out=scan_motion([(0,1600)],lambda ms:(object(),ms),lambda f:[],lambda f,b:None,lambda a,b:np.ones(25600),scene_cut=lambda a,b:False)
    assert out['bursts'][0]['audio_status']=='available' and out['bursts'][0]['tracks']==[]
    assert all(r['status']=='no_face_detected' for r in out['bursts'][0]['frames'])

def test_invalid_timestamp_missing_audio_and_cut():
    out=scan_motion([(0,1600)],lambda ms:(ms,ms+100 if ms==640 else ms),lambda f:[A],lambda f,b:(np.zeros((2,2)),np.zeros((2,2))),lambda a,b:None,scene_cut=lambda a,b:b==1120)
    burst=out['bursts'][0]; assert burst['audio_status']=='unavailable'
    assert burst['frames'][8]['status']=='timestamp_mismatch'
    assert len(burst['tracks'])==3
    assert all(t['status']=='insufficient_evidence' and t['motion_audio_correlation'] is None for t in burst['tracks'])

def test_cancellation_no_audio_call():
    calls=[]
    out=scan_motion([(0,1600)],lambda ms:(object(),ms),lambda f:(calls.append(1) or []),lambda f,b:None,lambda a,b:pytest.fail('cancelled'),cancel=lambda:bool(calls))
    assert out['cancelled'] and not out['bursts']

def test_patch_and_motion_baseline():
    frame=np.zeros((100,100,3),np.uint8)
    assert patches(frame,(0,0,.1,.1)) is None
    a,b=patches(frame,(0,0,1,1)); assert a.shape==b.shape==(14,28)
    assert correlation([1]*12,list(range(12))) is None

def test_ffmpeg_audio_real(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('ffmpeg absent')
    p=tmp_path/'tone.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=2','-y',str(p)],check=True)
    pcm=decode_audio(p,200,1800)
    assert pcm is not None and len(pcm)==25600 and np.std(pcm)>.01

def test_real_video_pipeline_mock_detector(tmp_path, monkeypatch):
    import cv2, shutil, subprocess
    from vnvoice.visual_speech_probe import run
    if not shutil.which('ffmpeg'): pytest.skip('ffmpeg absent')
    clip=tmp_path/'clip.mp4'; model=tmp_path/'mock.onnx'; model.write_bytes(b'x'*2048)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=160x120:r=25:d=2','-f','lavfi','-i','sine=frequency=440:duration=2','-c:v','mpeg4','-c:a','aac','-shortest','-y',str(clip)],check=True)
    class Detector:
        def setInputSize(self,size): pass
        def detect(self,frame): return 1,np.array([[20,20,60,80,0,0,0,0,0,0,0,0,0,0,.99]],dtype=np.float32)
    monkeypatch.setattr(cv2,'FaceDetectorYN',type('Factory',(),{'create':staticmethod(lambda *a:Detector())}))
    report=run(clip,model,[(0,1600)],motion=True)
    assert report['schema']==3 and report['completed']==20
    assert report['bursts'][0]['audio_status']=='available'
    assert sum(r['status']=='face_present' for r in report['bursts'][0]['frames'])>=18
    assert report['bursts'][0]['tracks'][0]['motion_audio_correlation'] is None
