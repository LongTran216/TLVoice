import wave
import numpy as np
import pytest
from vnvoice.dynamic_visual import uniform_light_shift, read_group, visual_hints, confirm_visual_hints
from vnvoice.video_ocr import ExactFrameCache
from vnvoice.speech_first import RATE


def frame(v):
    return np.array([[20,100],[150,220]],dtype=np.uint8)+v


def test_light_shift_preserves_edges():
    a=frame(0); b=frame(2)
    assert uniform_light_shift(a,b)
    b[0,0]+=1
    assert not uniform_light_shift(a,b)
    assert not uniform_light_shift(a,frame(4))


def test_group_batch_high_confidence_and_changed_stroke():
    class Reader:
        def batch(self,imgs,cancel=None):
            return [self(i) for i in imgs]
        def __call__(self,img):
            return ('new' if img[0,0]>img[0,1] else 'old',.99)
    reader=Reader(); cache=ExactFrameCache(reader)
    changed=frame(2);changed[0,0]=200
    group=list(enumerate([frame(0),frame(1),frame(2),frame(3),changed]))
    result=read_group(group,reader,cache)
    assert [v[1] for v in result]==['old']*4+['new']
    assert cache.calls==3
    assert sum(v[3] for v in result)==2


def test_weak_and_empty_anchor_get_own_read():
    for anchor in ('', 'old'):
        reader=lambda img:(anchor,.99 if not anchor else .75) if img[0,0]==20 else ('new',.99)
        cache=ExactFrameCache(reader)
        result=read_group([(0,frame(0)),(1,frame(1))],reader,cache)
        assert result[1][1]=='new' and not result[1][3] and cache.calls==2


def test_visual_hint_requires_strong_evidence():
    row=dict(start_ms=0,end_ms=800,text='你好',confidence=.99,count=3,review=False)
    assert visual_hints([row,dict(row,review=True),dict(row,count=1),dict(row,end_ms=100)])==[(0,800)]


def test_visual_guidance_never_adds_unconfirmed_or_silent_samples(tmp_path):
    path=tmp_path/'x.wav'; pcm=np.zeros(RATE*8,dtype='<i2'); pcm[RATE*2:RATE*7]=1000
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE','')); f.writeframes(pcm.tobytes())
    calls=[]
    def gate(x):
        calls.append(len(x)); return [(100,200)] if len(calls)==1 else []
    spans,report=confirm_visual_hints(path,[(0,RATE)],[(1000,1750),(2000,3000),(4000,5000),(6000,7000)],{},gate=gate)
    assert spans==[(0,RATE),(2*RATE+100,2*RATE+200)]
    assert report['silent']==1 and report['scanned']==2 and report['deferred']==1


def test_dynamic_scan_checkpoint_and_short_change(tmp_path,monkeypatch):
    from vnvoice import video_ocr as m
    source=tmp_path/'source';source.write_bytes(b'x')
    monkeypatch.setattr(m,'probe',lambda _: (4,4,1))
    def frames(*a,**k):
        for i in range(12):
            img=frame(i%3)
            if i==6: img[0,0]=200
            yield i,img
    monkeypatch.setattr(m,'frames',frames)
    reader=lambda img: ('乙' if img[0,0]>img[0,1] else '甲',.99)
    kwargs=dict(profile='dynamic',reader=reader,checkpoint_dir=tmp_path/'cp')
    out=m.extract_video_ocr(source,**kwargs)
    assert out['samples']==12 and out['dynamic_scan']['light_reused']>0
    assert [r['text'] for r in out['rows']]==['甲','乙','甲']
    assert m.extract_video_ocr(source,**kwargs)==out


def test_hybrid_passes_regions_not_text(tmp_path,monkeypatch):
    from vnvoice import video_ocr,subtitle_ai
    from vnvoice.video_tools import Cue
    source=tmp_path/'a.mp4';source.write_bytes(b'x')
    row=dict(start_ms=0,end_ms=1000,text='你好世界',confidence=.99,count=3,review=False)
    monkeypatch.setattr(video_ocr,'extract_video_ocr',lambda *a,**k:{'rows':[row],'dynamic_scan':{'grid_fps':12,'light_reused':3}})
    def transcribe(*a,**k):
        assert k['visual_regions']==[(0,1000)]
        assert 'glossary' not in k
        k['coverage_out']['visual_guidance']={'confirmed':1}
        return [Cue(0,1000,'你好世界')]
    monkeypatch.setattr(subtitle_ai,'transcribe_video',transcribe)
    result=video_ocr.recognize_visual(source,profile='dynamic',hybrid=True,asr_options={'recognition_mode':'adaptive'},fusion_preference='reconstruct',fusion_report=tmp_path/'report.json')
    assert result['fusion_review']['visual_guidance']=={'confirmed':1}


def test_dynamic_real_ffmpeg_timing(tmp_path):
    import shutil, subprocess
    from vnvoice.video_ocr import recognize_visual
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        pytest.skip('FFmpeg unavailable')
    path=tmp_path/'clip.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=320x180:r=24:d=2','-vf',"drawbox=x=40:y=120:w=240:h=30:color=white:t=fill:enable='gte(t,0.42)*lt(t,1.42)'",'-c:v','mpeg4',str(path)],check=True)
    result=recognize_visual(path,fractions=(0,.6,1,.4),profile='dynamic',refine_timing=True,reader=lambda img:('你好世界',.99) if img.max()>100 else ('',0.),checkpoint_dir=tmp_path/'cp')
    assert result['fps']==12 and len(result['cues'])==1
    assert result['timing_refinement']['refined']==2
    assert abs(result['cues'][0].start_ms-458)<=84
    assert abs(result['cues'][0].end_ms-1458)<=84
