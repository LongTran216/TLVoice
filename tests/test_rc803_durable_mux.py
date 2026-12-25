import os
import subprocess
import sys
from vnvoice import long_video_composer as c
from vnvoice import composer_cycle_cache as cache
from test_rc799_seamless_audio import ff


def test_checkpoint_survives_process_exit(tmp_path):
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'; out=tmp_path/'out.mp4'
    ff('-f','lavfi','-i','color=blue:size=320x180:rate=15','-t','1','-c:v','libx264',v)
    ff('-f','lavfi','-i','sine=frequency=400:sample_rate=48000:duration=2',a)
    code='''import os,sys
from vnvoice.long_video_composer import compose_long_video,ComposeOptions
def progress(p,total,stage):
    if p==98: os._exit(77)
compose_long_video([sys.argv[1]],sys.argv[2],sys.argv[3],ComposeOptions(width=640,height=360,fps=15),progress=progress)
'''
    result=subprocess.run([sys.executable,'-c',code,str(v),str(a),str(out)],timeout=30)
    assert result.returncode==77
    assert not out.exists()
    checkpoint=next((tmp_path/'.vnvoice-mux-cache').glob('*.mp4'))
    staged=next(tmp_path.glob('.vnvoice-compose-*/result.mp4'))
    assert os.path.samefile(checkpoint,staged)
    r=c.compose_long_video([v],a,out,c.ComposeOptions(width=640,height=360,fps=15))
    assert r['mux_recovered'] and out.exists()
    assert not checkpoint.exists()


def test_checkpoint_link_failure(tmp_path,monkeypatch):
    src=tmp_path/'source'; src.write_bytes(b'abc')
    def fail(*a): raise OSError('unsupported')
    monkeypatch.setattr(os,'link',fail)
    root=tmp_path/'.vnvoice-mux-cache'
    assert not cache.checkpoint_mux(root,'a'*64,src,lambda:None)
    assert src.read_bytes()==b'abc'
    assert not list(root.glob('*.tmp'))
