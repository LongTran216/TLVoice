from pathlib import Path
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.parametrize('mode',['accepted','quality_rejected','actual_savings_rejected','within_budget','retry_not_eligible'])
def test_retry(tmp_path,monkeypatch,mode):
    cycle=tmp_path/'cycle.mp4'; cycle.write_bytes(b'x'*10000)
    monkeypatch.setattr(c,'_probe',lambda *a: {})
    monkeypatch.setattr(c,'_duration',lambda *a: 2.)
    monkeypatch.setattr(c,'_sample_fps_window',lambda *a:(mode!='quality_rejected',{}))
    monkeypatch.setattr(c,'_sample_compression_window',lambda *a,alternate:(alternate,{}))
    calls=[]
    def run(args,*a):
        calls.append(args); Path(args[-1]).write_bytes(b'x'*(9900 if mode=='actual_savings_rejected' else 6000))
    monkeypatch.setattr(c,'_run',run)
    o=c.ComposeOptions(crf=22)
    result,args,report=c._retry_cycle_budget('source',2,cycle,['-crf','22'],o,o,{'feasible':mode!='retry_not_eligible','video_kbps':50 if mode=='within_budget' else 25},10,tmp_path,None)
    assert report['reason']==mode
    assert report['accepted']==(mode=='accepted')
    assert (result!=cycle)==(mode=='accepted')
    assert cycle.stat().st_size==10000
    assert len(calls)==int(mode in ('accepted','actual_savings_rejected'))

def test_real_retry(tmp_path,monkeypatch):
    import shutil,subprocess
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','testsrc=size=640x360:rate=15','-t','2','-c:v','libx264','-crf','10','-threads','2',str(v))
    ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','45',str(a))
    o=c.ComposeOptions(width=640,height=360,fps=15,crf=22,target_mb=1)
    # Simulate a conservative initial decision; exercise real retry, encode and mux.
    monkeypatch.setattr(c,'_choose_target_rate',lambda *a:(None,{'reason':'baseline_within_budget','windows':[]}))
    r=c.compose_long_video([v],a,tmp_path/'out.mp4',o)
    print('RETRY BENCH',r['size_bytes'],r['target_size'])
    assert r['target_size']['retry']['accepted']
    assert r['target_size']['met']
    ff('-i',r['path'],'-f','null','-')
