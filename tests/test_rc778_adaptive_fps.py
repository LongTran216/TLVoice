from dataclasses import replace
import shutil, subprocess
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.parametrize('reject,expected,calls',[(None,15,6),(0,24,1),(4,24,5)])
def test_fps_consensus(monkeypatch,tmp_path,reject,expected,calls):
    seen=[]
    def trial(src,start,span,o,alternate,work,cancel):
        assert alternate.fps==15
        accepted=len(seen)!=reject; seen.append(src)
        return accepted,{}
    monkeypatch.setattr(c,'_sample_fps_window',trial)
    opts,report=c._choose_cycle_fps(['a','b'],[6,6],12,c.ComposeOptions(),tmp_path,None)
    assert opts.fps==report['fps']==expected and len(seen)==calls

@pytest.mark.parametrize('fps,duration,reason',[(10,2,'minimum_fps'),(24,.2,'insufficient_sample')])
def test_skip(tmp_path,fps,duration,reason):
    o,r=c._choose_cycle_fps(['a'],[duration],duration,c.ComposeOptions(fps=fps),tmp_path,None)
    assert o.fps==fps and r['reason']==reason

@pytest.mark.parametrize('motion',[False,True])
def test_real_fps(tmp_path,motion):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','testsrc2=size=640x360:rate=24',*(['-vf','select=eq(n\\,0),loop=loop=-1:size=1:start=0,setpts=N/24/TB'] if not motion else []),'-t','2','-c:v','libx264','-crf','10','-threads','2',str(v))
    ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','8',str(a))
    o=c.ComposeOptions(width=640,height=360,fps=24,crf=22)
    baseline=c.compose_long_video([v],a,tmp_path/'base.mp4',o)
    smart=c.compose_long_video([v],a,tmp_path/'smart.mp4',replace(o,adaptive_fps=True))
    print('FPS BENCH',motion,baseline['size_bytes'],smart['size_bytes'],smart['fps_decision'])
    assert smart['duration']==pytest.approx(8,abs=.02)
    d=smart['fps_decision']['windows'][0]
    assert d['baseline_ssim'] is not None and d['candidate_ssim'] is not None
    if smart['fps']==15:
        assert d['candidate_ssim']>=max(.97,d['baseline_ssim']-.005) and d['sample_savings']>=.05
    else: assert smart['fps']==24
    assert c._stream(c._probe(smart['path']),'video')['avg_frame_rate']==f"{smart['fps']}/1"
    ff('-i',smart['path'],'-f','null','-')

def test_real_native_low_cadence(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','testsrc=size=640x360:rate=15','-t','2','-c:v','libx264','-crf','10','-threads','2',str(v))
    ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','8',str(a))
    o=c.ComposeOptions(width=640,height=360,fps=30,crf=22)
    base=c.compose_long_video([v],a,tmp_path/'base.mp4',o)
    smart=c.compose_long_video([v],a,tmp_path/'smart.mp4',replace(o,adaptive_fps=True))
    print('NATIVE FPS BENCH',base['size_bytes'],smart['size_bytes'],smart['fps_decision'])
    assert smart['fps']==15 and smart['size_bytes']<base['size_bytes']
    assert smart['duration']==pytest.approx(8,abs=.02)
    ff('-i',smart['path'],'-f','null','-')

def test_cancel_before_trial(tmp_path):
    from threading import Event
    flag=Event(); flag.set()
    with pytest.raises(InterruptedError):
        c._choose_cycle_fps(['a'],[2],2,c.ComposeOptions(),tmp_path,flag)

def test_config_type():
    with pytest.raises(ValueError): c.ComposeOptions(adaptive_fps='false').validate()
    c.ComposeOptions().validate()
