import shutil, subprocess, time
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_target_reuses_compression(tmp_path,monkeypatch):
    src=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc=size=640x360:rate=15','-t','2','-c:v','libx264','-threads','2',str(src)],check=True,timeout=20)
    (tmp_path/'reference-cache').mkdir()
    o=c.ComposeOptions(width=640,height=360,fps=15,crf=22)
    original=c._run; calls=[]
    def counted(args,*a,**kw):
        calls.append(args); return original(args,*a,**kw)
    monkeypatch.setattr(c,'_run',counted)
    a=c._target_window(src,0,2,o,64,tmp_path,None); n=len(calls); calls.clear()
    b=c._target_window(src,0,2,o,64,tmp_path,None)
    assert a==b and n>=5 and not calls
    print('target repeat calls',n,'->',len(calls),a)
    c._sample_compression_window(src,0,2,o,tmp_path,None)
    assert not calls # baseline and CRF fallback already measured

@pytest.mark.parametrize('rate',[32,10000])
def test_budget_paths(tmp_path,monkeypatch,rate):
    ref=tmp_path/'ref.mkv';ref.write_bytes(b'x')
    monkeypatch.setattr(c,'_shared_reference',lambda *a:(ref,30))
    calls=[]
    def measure(ref,path,opt,work,cancel,**kw):
        calls.append((opt.crf,kw));return (100000,.999) if len(calls)==1 else (1000,.998)
    monkeypatch.setattr(c,'_measure_sample',measure)
    ok,report=c._target_window('x',0,2,c.ComposeOptions(),rate,tmp_path,None)
    assert ok==(rate==32)
    assert len(calls)==(2 if rate==32 else 1)
