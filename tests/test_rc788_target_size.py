from dataclasses import replace
import subprocess, shutil
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.parametrize('mb,seconds,kbps,expected,feasible',[(100,3600,96,117,True),(10,3600,96,0,False),(100,3600,192,21,False)])
def test_budget(mb,seconds,kbps,expected,feasible):
    b=c.target_budget(mb,seconds,kbps)
    assert b['video_kbps']==expected and b['feasible']==feasible

@pytest.mark.parametrize('bad',[-1,True,1.2,'100',1000001])
def test_invalid(bad):
    with pytest.raises(ValueError): c.ComposeOptions(target_mb=bad).validate()

@pytest.mark.parametrize('reject',[None,0,2])
def test_consensus(monkeypatch,tmp_path,reject):
    calls=[]
    def sample(*args):
        ok=len(calls)!=reject; calls.append(1); return ok,{'reason':'accepted' if ok else 'quality_or_savings'}
    monkeypatch.setattr(c,'_target_window',sample)
    rate,r=c._choose_target_rate('x',6,c.ComposeOptions(),{'feasible':True,'video_kbps':100},tmp_path,None)
    assert rate==(100 if reject is None else None)
    assert len(calls)==(3 if reject is None else reject+1)

def test_args():
    a=c._video_args(c.ComposeOptions(),117)
    assert '-crf' not in a and a[a.index('-b:v')+1]=='117k'
    assert '-crf' in c._video_args(c.ComposeOptions())

@pytest.mark.parametrize('target',[1,10])
def test_real(tmp_path,target):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','testsrc2=size=640x360:rate=15','-t','2','-c:v','libx264','-threads','2',str(v))
    ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','30',str(a))
    o=c.ComposeOptions(width=640,height=360,fps=15,crf=22,target_mb=target)
    r=c.compose_long_video([v],a,tmp_path/'out.mp4',o)
    print('TARGET BENCH',target,r['size_bytes'],r['target_size'])
    assert r['target_size']['met']==(r['size_bytes']<=target*1000000)
    assert r['duration']==pytest.approx(30,abs=.12)
    ff('-i',r['path'],'-f','null','-')
    p=c.compose_long_video([v],a,tmp_path/'preview.mp4',o,preview_seconds=2)
    assert p['target_size']['video_kbps']==r['target_size']['video_kbps']
    assert p['target_size']['met'] is None

def test_mixed_modes_rejected(monkeypatch,tmp_path):
    modes=iter([None,26,26])
    monkeypatch.setattr(c,'_target_window',lambda *a:(True,{'reason':'accepted','crf':next(modes)}))
    rate,r=c._choose_target_rate('x',6,c.ComposeOptions(),{'feasible':True,'video_kbps':74},tmp_path,None)
    assert rate is None and r['reason']=='mixed_candidate_modes' and r.get('crf') is None

def test_real_target_crf_fallback(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','testsrc=size=640x360:rate=15','-t','2','-c:v','libx264','-crf','10','-threads','2',str(v))
    ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','45',str(a))
    o=c.ComposeOptions(width=640,height=360,fps=15,crf=22)
    base=c.compose_long_video([v],a,tmp_path/'base.mp4',o)
    r=c.compose_long_video([v],a,tmp_path/'out.mp4',replace(o,target_mb=1))
    print('FALLBACK BENCH',base['size_bytes'],r['size_bytes'],r['target_size'])
    assert r['target_size']['met'] and r['size_bytes']<base['size_bytes']
    assert r['target_size']['clips'][0]['crf']==26
    ff('-i',r['path'],'-f','null','-')
