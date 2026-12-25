from dataclasses import replace
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.parametrize('reject',[None,0,2])
def test_guard_consensus(monkeypatch,tmp_path,reject):
    calls=[]
    def trial(*a):
        ok=len(calls)!=reject; calls.append(a); return ok,{'candidate_ssim':.99 if ok else .96}
    monkeypatch.setattr(c,'_sample_fps_window',trial)
    base=c.ComposeOptions(); alt=replace(base,codec='hevc',fps=15)
    ok,r=c._combined_guard(['v'],[6],6,base,alt,tmp_path,None)
    assert ok==(reject is None)
    assert len(calls)==(3 if reject is None else reject+1)
    assert all(a[3]==base and a[4]==alt for a in calls)

def test_guard_short(tmp_path):
    o=c.ComposeOptions()
    assert not c._combined_guard(['v'],[.2],.2,o,o,tmp_path,None)[0]

def test_guard_failure(monkeypatch,tmp_path):
    def fail(*a): raise RuntimeError('encoder failure')
    monkeypatch.setattr(c,'_sample_fps_window',fail)
    o=c.ComposeOptions()
    assert c._combined_guard(['v'],[2],2,o,o,tmp_path,None)[1]['reason']=='comparison_unavailable'

@pytest.mark.parametrize('motion',[False,True])
def test_real_combined_guard(tmp_path,motion):
    import shutil,subprocess
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',('testsrc2' if motion else 'testsrc')+'=size=640x360:rate='+('30' if motion else '15'),'-t','2','-c:v','libx264','-threads','2',str(v)],check=True,timeout=20)
    base=c.ComposeOptions(width=640,height=360,fps=30,crf=22)
    candidate=replace(base,fps=15,crf=26)
    ok,report=c._combined_guard([v],[2],2,base,candidate,tmp_path,None)
    d=report['windows'][0]
    print('COMBINED',motion,ok,d)
    assert d['baseline_ssim'] is not None and d['candidate_ssim'] is not None
    assert ok==c._quality_gate((100,d['baseline_ssim']),(100*(1-d['sample_savings']),d['candidate_ssim']))
    if motion: assert not ok
