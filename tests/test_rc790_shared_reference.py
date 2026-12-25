from dataclasses import replace
import shutil, subprocess
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_shared_reference_real(tmp_path,monkeypatch):
    src=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc=size=640x360:rate=15','-t','2','-c:v','libx264','-threads','2',str(src)],check=True,timeout=20)
    o=c.ComposeOptions(width=640,height=360,fps=30,crf=22)
    original=c._run; decodes=[]
    def counted(args,*a,**kw):
        if 'ffv1' in args: decodes.append(1)
        return original(args,*a,**kw)
    monkeypatch.setattr(c,'_run',counted)
    a=c._sample_compression_window(src,0,2,o,tmp_path,None)
    b=c._sample_fps_window(src,0,2,o,replace(o,fps=15),tmp_path,None)
    assert len(decodes)==2
    (tmp_path/'reference-cache').mkdir()
    decodes.clear()
    aa=c._sample_compression_window(src,0,2,o,tmp_path,None)
    bb=c._sample_fps_window(src,0,2,o,replace(o,fps=15),tmp_path,None)
    assert len(decodes)==1
    assert a==aa and b==bb
    c._shared_reference(src,0,2,replace(o,fps=15),tmp_path,None,tmp_path/'local.mkv')
    assert len(decodes)==2
    print('Reference decodes: 2 -> 1; decisions identical')

@pytest.mark.parametrize('change',[{'codec':'hevc'},{'crf':26},{'fps':15},{'fit':'cover'},{'width':640,'height':360}])
def test_cache_keys(tmp_path,monkeypatch,change):
    src=tmp_path/'v';src.write_bytes(b'video');(tmp_path/'reference-cache').mkdir()
    calls=[]
    def fake(args,work,cancel):
        calls.append(args); c.Path(args[-1]).write_bytes(b'frame');(work/'progress.txt').write_text('frame='+str(15 if 'fps=15' in args[args.index('-vf')+1] else 24)+'\n')
    monkeypatch.setattr(c,'_run',fake)
    o=c.ComposeOptions()
    c._shared_reference(src,0,1,o,tmp_path,None,tmp_path/'one.mkv')
    c._shared_reference(src,0,1,replace(o,**change),tmp_path,None,tmp_path/'two.mkv')
    assert len(calls)==(1 if 'codec' in change or 'crf' in change else 2)
    src.write_bytes(b'changed source')
    c._shared_reference(src,0,1,o,tmp_path,None,tmp_path/'three.mkv')
    assert len(calls)==(2 if 'codec' in change or 'crf' in change else 3)
