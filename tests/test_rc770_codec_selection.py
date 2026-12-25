from dataclasses import replace
import shutil, subprocess
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.parametrize('reject,expected,count',[(None,'hevc',6),(4,'h264',5),(0,'h264',1)])
def test_cycle_consensus(monkeypatch,tmp_path,reject,expected,count):
    seen=[]
    def trial(src,start,span,o,work,cancel,*,alternate):
        chosen=o if len(seen)==reject else alternate
        seen.append(src)
        return chosen,{'codec':chosen.codec}
    monkeypatch.setattr(c,'_sample_compression_window',trial)
    opts,report=c._choose_cycle_codec(['a','b'],[6,6],12,c.ComposeOptions(codec='auto'),tmp_path,None)
    assert opts.codec==report['codec']==expected and len(seen)==count

@pytest.mark.parametrize('error',[RuntimeError('encoder unavailable'),InterruptedError('cancel')])
def test_codec_error(monkeypatch,tmp_path,error):
    def trial(*a,**kw): raise error
    monkeypatch.setattr(c,'_sample_compression_window',trial)
    if isinstance(error,InterruptedError):
        with pytest.raises(InterruptedError): c._choose_cycle_codec(['a'],[2],2,c.ComposeOptions(codec='auto'),tmp_path,None)
    else:
        o,r=c._choose_cycle_codec(['a'],[2],2,c.ComposeOptions(codec='auto'),tmp_path,None)
        assert o.codec=='h264' and r['reason']=='comparison_unavailable'

def test_short_sample(tmp_path):
    o,r=c._choose_cycle_codec(['a'],[.2],.2,c.ComposeOptions(codec='auto'),tmp_path,None)
    assert o.codec=='h264' and r['reason']=='insufficient_sample'

def test_real_codec(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','testsrc=size=640x360:rate=15','-t','2','-c:v','libx264','-crf','10','-threads','2',str(v))
    ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','12',str(a))
    o=c.ComposeOptions(width=640,height=360,fps=15,crf=22)
    base=c.compose_long_video([v],a,tmp_path/'base.mp4',o)
    auto=c.compose_long_video([v],a,tmp_path/'auto.mp4',replace(o,codec='auto'))
    assert auto['codec'] in ('h264','hevc') and auto['duration']==pytest.approx(12,abs=.02)
    assert c._stream(c._probe(auto['path']),'video')['codec_name']==auto['codec']
    ff('-i',auto['path'],'-f','null','-')
    print('CODEC BENCH',base['size_bytes'],auto['size_bytes'],auto['codec_decision'])
