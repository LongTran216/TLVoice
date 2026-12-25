from vnvoice.ocr_timing import refine_rows


def row(a,b,text='hello'):
    return dict(start_ms=a,end_ms=b,text=text,confidence=.98,count=2,review=False)


def test_refines_two_boundaries():
    def window(start,length,rate):
        for i in range(round(length*rate)):
            t=start+i/rate
            yield i, 'hello' if .42<=t<1.42 else '', .99
    rows,stats=refine_rows([row(500,1500)],2,4,window)
    assert 420<=rows[0]['start_ms']<=462
    assert 1420<=rows[0]['end_ms']<=1462
    assert stats['refined']==2


def test_ambiguous_keeps_original():
    def window(start,length,rate):
        yield 0,'wrong',.99
        yield 1,'hello',.3
    original=[row(500,1500)]
    rows,stats=refine_rows(original,2,4,window)
    assert rows==original and stats['unresolved']==2


def test_shared_boundary():
    def window(start,length,rate):
        for i in range(round(length*rate)):
            yield i,'a' if start+i/rate<.92 else 'b',.99
    rows,stats=refine_rows([row(0,1000,'a'),row(1000,2000,'b')],2,4,window)
    assert rows[0]['end_ms']==rows[1]['start_ms']
    assert 920<=rows[1]['start_ms']<=962


def test_real_ffmpeg_second_pass(tmp_path):
    import shutil, subprocess, pytest
    from vnvoice.video_ocr import recognize_visual
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg missing')
    source=tmp_path/'clip.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=320x180:r=24:d=2','-vf',"drawbox=x=40:y=120:w=240:h=30:color=white:t=fill:enable='gte(t,0.42)*lt(t,1.42)'",'-c:v','mpeg4',str(source)],check=True)
    def reader(img): return ('hello',.99) if img.max()>100 else ('',0.)
    result=recognize_visual(source,fractions=(0,.6,1,.4),reader=reader,refine_timing=True,checkpoint_dir=tmp_path/'cp')
    assert len(result['cues'])==1
    assert result['timing_refinement']['refined']==2
    assert abs(result['cues'][0].start_ms-458)<=84
    assert abs(result['cues'][0].end_ms-1458)<=84
    assert result['timing_refinement']['calls']<=result['timing_refinement']['samples']


def test_native_pts_variable_frame_rate(tmp_path):
    import shutil, subprocess, pytest
    from vnvoice.video_ocr import frames
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg missing')
    source=tmp_path/'vfr.mkv'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=160x90:r=25:d=2',
                    '-vf',"select='not(mod(n,3))+not(mod(n,7))'",'-fps_mode','vfr','-c:v','ffv1',str(source)],check=True)
    import json
    raw=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(source)])
    expected=[round(float(f['best_effort_timestamp_time'])*1000) for f in json.loads(raw)['frames'] if .31<=float(f['best_effort_timestamp_time'])<.91]
    actual=[t for t,_ in frames(source,(0,0,160,90),24,None,start=.31,length=.60,native=True)]
    assert actual==expected
    assert len(set(b-a for a,b in zip(actual,actual[1:])))>1


def test_resume_native_boundary(tmp_path):
    import threading, pytest
    stop=threading.Event(); cp=tmp_path/'timing.json'; calls=[]
    def window(start,length,rate):
        calls.append(start)
        for t in range(round(start*1000),round((start+length)*1000),20):
            yield t,'hello' if 420<=t<1420 else '',.99
    def progress(d,t,s):
        if d==1: stop.set()
    original=[row(500,1500)]
    with pytest.raises(InterruptedError):
        refine_rows(original,2,4,window,native_pts=True,checkpoint=cp,cancel=stop,progress=progress)
    stop.clear(); calls.clear()
    rows,stats=refine_rows(original,2,4,window,native_pts=True,checkpoint=cp,cancel=stop)
    assert stats['resumed']==1 and len(calls)==1 and stats['refined']==2
    calls.clear()
    again,stats=refine_rows(original,2,4,window,native_pts=True,checkpoint=cp)
    assert again==rows and stats['resumed']==2 and not calls
    refine_rows(original,2,4,window,native_pts=True,checkpoint=cp,force_rescan=True)
    assert len(calls)==2
