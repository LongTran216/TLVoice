import shutil, subprocess
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.parametrize('cached',[False,True])
def test_size_only_not_quality(tmp_path,monkeypatch,cached):
    work=tmp_path
    folder=work/'reference-cache' if cached else work
    folder.mkdir(exist_ok=True)
    ref=folder/'ref.mkv'; ref.write_bytes(b'reference')
    calls=[]
    def run(args,*a,**kw):
        calls.append('encode'); from pathlib import Path; Path(args[-1]).write_bytes(b'x'*100)
    def ssim(*a): calls.append('ssim'); return .998
    monkeypatch.setattr(c,'_run',run); monkeypatch.setattr(c,'_ssim',ssim)
    o=c.ComposeOptions(); out=work/'out.mp4'
    assert c._measure_sample(ref,out,o,work,None,size_limit=100)==(100,None)
    assert calls==['encode']
    if cached:
        assert c._measure_sample(ref,out,o,work,None,size_limit=101)==(100,None)
        assert calls==['encode']
    assert c._measure_sample(ref,out,o,work,None)==(100,.998)
    assert calls==['encode','encode','ssim']
    if cached:
        assert c._measure_sample(ref,out,o,work,None,size_limit=100)==(100,.998)
        assert calls==['encode','encode','ssim']

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_real_budget_shortcut(tmp_path,monkeypatch):
    src=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc=size=640x360:rate=15','-t','2','-c:v','libx264','-threads','2',str(src)],check=True,timeout=20)
    o=c.ComposeOptions(width=640,height=360,fps=15,crf=22)
    orig=c._run; calls=[]
    def counted(args,*a,**kw): calls.append(args); return orig(args,*a,**kw)
    monkeypatch.setattr(c,'_run',counted)
    assert c._target_window(src,0,2,o,10000,tmp_path,None)==(False,{'reason':'baseline_within_budget'})
    n=len(calls); assert n==2
    calls.clear()
    orig_measure=c._measure_sample
    def old_measure(*a,**kw): kw.pop('size_limit',None); return orig_measure(*a,**kw)
    monkeypatch.setattr(c,'_measure_sample',old_measure)
    assert c._target_window(src,0,2,o,10000,tmp_path,None)==(False,{'reason':'baseline_within_budget'})
    assert len(calls)==3
    print('FFmpeg calls old/new',len(calls),n)

def test_tighter_budget_requires_quality(tmp_path,monkeypatch):
    cache=tmp_path/'reference-cache'; cache.mkdir()
    ref=cache/'ref.mkv'; ref.write_bytes(b'ref')
    out=tmp_path/'out.mp4'; calls=[]
    def run(args,*a,**kw):
        out.write_bytes(b'x'*100); calls.append('encode')
    def score(*a): calls.append('ssim'); return .995
    monkeypatch.setattr(c,'_run',run); monkeypatch.setattr(c,'_ssim',score)
    o=c.ComposeOptions()
    assert c._measure_sample(ref,out,o,tmp_path,None,size_limit=100)==(100,None)
    assert c._measure_sample(ref,out,o,tmp_path,None,size_limit=99)==(100,.995)
    assert calls==['encode','encode','ssim']
    with pytest.raises(ValueError):
        c._measure_sample(ref,out,o,tmp_path,None,cadence=30,frames=60,size_limit=100)
