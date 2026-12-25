import threading
import pytest
from vnvoice import long_video_composer as c
from test_rc799_seamless_audio import ff

@pytest.mark.parametrize('change',[False,True])
def test_recover_completed_mux(tmp_path,monkeypatch,change):
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'; out=tmp_path/'out.mp4'
    ff('-f','lavfi','-i','color=blue:size=320x180:rate=15','-t','1','-c:v','libx264',v)
    ff('-f','lavfi','-i','sine=frequency=400:sample_rate=48000:duration=2',a)
    opt=c.ComposeOptions(width=640,height=360,fps=15)
    event=threading.Event()
    def progress(p,total,stage):
        if p==98 and stage=='Kiểm chứng đầu ra': event.set()
    with pytest.raises(InterruptedError):
        c.compose_long_video([v],a,out,opt,cancel=event,progress=progress)
    assert not out.exists()
    root=tmp_path/'.vnvoice-mux-cache'
    assert len(list(root.glob('*.mp4')))==1
    calls=[]; original=c._run
    def run(args,*rest,**kw):
        calls.append(args); return original(args,*rest,**kw)
    monkeypatch.setattr(c,'_run',run)
    if change: opt=c.replace(opt,volume=.5)
    r=c.compose_long_video([v],a,out,opt)
    assert r['mux_recovered'] is not change
    assert len(calls)==int(change)
    assert r['output_quality']['status']=='metadata_pass'
    assert len(list(root.glob('*.mp4')))==int(change)
