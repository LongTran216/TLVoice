import math
import threading
import numpy as np
import pytest
import soundfile as sf
from vnvoice import subtitle_dubbing as dub
from vnvoice.foreground_visual import foreground_key, read_foreground_group
from vnvoice.video_ocr import ExactFrameCache
from vnvoice.video_tools import Cue


def frame(index, changed=False):
    img=np.full((64,160),85+index%20,dtype=np.uint8)
    img[24:44,35:125]=10
    for x in range(40,120,10):
        img[29:39,x:x+3]=245
    if changed: img[32:34,43:47]=245
    return img


def test_foreground_same_strokes_background_diff_and_change():
    assert foreground_key(frame(0)) is not None
    assert foreground_key(frame(0))==foreground_key(frame(1))
    assert foreground_key(frame(0))!=foreground_key(frame(1,True))
    assert foreground_key(np.full((64,160),30,dtype=np.uint8)) is None
    assert foreground_key(np.full((64,160),230,dtype=np.uint8)) is None


@pytest.mark.parametrize('batch',[False,True])
def test_endpoint_agreement_reduces_reads_and_preserves_changed_frame(batch):
    def reader(img):
        return ('new' if img[32,44]>210 else 'old',.99)
    if batch: reader.batch=lambda imgs,cancel=None:[reader(im) for im in imgs]
    cache=ExactFrameCache(reader)
    group=[(i,frame(i, i==6)) for i in range(12)]
    out=read_foreground_group(group,reader,cache)
    assert [r[0] for r in out]==list(range(12))
    assert [r[1] for r in out]==['old']*6+['new']+['old']*5
    assert cache.calls==5
    assert sum(r[3]=='foreground' for r in out)==7


@pytest.mark.parametrize('case',['disagree','weak','empty'])
def test_ambiguous_endpoints_fall_back(case):
    def reader(img):
        if case=='disagree': return ('old' if img[0,0]<90 else 'new',.99)
        if case=='weak': return ('old',.89)
        return ('',.99)
    cache=ExactFrameCache(reader)
    result=read_foreground_group([(i,frame(i)) for i in range(6)],reader,cache)
    assert cache.calls==6 and not any(r[3] for r in result)


def test_cancel_before_read():
    cancel=threading.Event();cancel.set()
    def reader(img): pytest.fail('OCR invoked after cancel')
    with pytest.raises(InterruptedError): read_foreground_group([(0,frame(0))],reader,ExactFrameCache(reader),cancel)


def test_foreground_extract_checkpoint(tmp_path,monkeypatch):
    from vnvoice import video_ocr as m
    source=tmp_path/'source'; source.write_bytes(b'video')
    monkeypatch.setattr(m,'probe',lambda _: (160,64,3))
    def frames(*args,**kwargs):
        for i in range(24): yield i, frame(i, i>=12)
    monkeypatch.setattr(m,'frames',frames)
    reader=lambda img: ('乙' if img[32,44]>210 else '甲',.99)
    a=m.extract_video_ocr(source,profile='smart_hybrid',reader=reader)
    kwargs=dict(profile='foreground',reader=reader,checkpoint_dir=tmp_path/'cp')
    b=m.extract_video_ocr(source,**kwargs)
    assert a['rows']==b['rows']
    assert b['samples']==24 and b['calls']<a['calls']
    assert b['dynamic_scan']['foreground_reused']==16
    assert m.extract_video_ocr(source,**kwargs)==b


def test_foreground_does_not_waive_asr(tmp_path,monkeypatch):
    from vnvoice import video_ocr as m, subtitle_ai
    source=tmp_path/'source'; source.write_bytes(b'video')
    row=dict(start_ms=0,end_ms=1000,text='你好世界',confidence=.99,count=6,review=False)
    monkeypatch.setattr(m,'extract_video_ocr',lambda *a,**kw:{'rows':[row],'dynamic_scan':{'foreground_reused':4,'grid_fps':8}})
    def transcribe(*a,**kw):
        assert 'visual_regions' not in kw and 'visual_evidence' not in kw
        return [Cue(0,1000,'你好世界')]
    monkeypatch.setattr(subtitle_ai,'transcribe_video',transcribe)
    assert m.recognize_visual(source,profile='foreground',hybrid=True,asr_options={'recognition_mode':'adaptive'})['cues']


def test_adaptive_plan_screenshot_examples():
    cues=[Cue(0,1440,'a'),Cue(1440,3020,'b'),Cue(3020,3580,'c')]
    lengths=[2590,2630,1430]
    with pytest.raises(ValueError,match='1.30'): dub.plan_cue_timing(cues,lengths,3580,alignment_mode='safe')
    plan,end=dub.plan_cue_timing(cues,lengths,3580,alignment_mode='adaptive')
    assert end==3580 and [p[0] for p in plan]==[0,1440,3020]
    assert all(1.3<p[2]<3 for p in plan)
    assert not dub.audit_timeline_conflicts(cues,plan,end)
    with pytest.raises(ValueError,match='3.00'): dub.plan_cue_timing([Cue(0,100,'a')],[400],100,alignment_mode='adaptive')


def test_adaptive_render_real_ffmpeg_and_report(tmp_path,monkeypatch):
    import vnvoice.service
    rate=24000
    lengths={'a':2590,'b':2630,'c':1430}
    calls=[]
    def fake(text,path,voice=''):
        calls.append(text)
        n=round(rate*lengths[text]/1000)
        t=np.arange(n)/rate
        sf.write(path,.15*np.sin(2*np.pi*180*t),rate,subtype='PCM_16')
    monkeypatch.setattr(vnvoice.service,'synthesize',fake)
    cues=[Cue(0,1440,'a'),Cue(1440,3020,'b'),Cue(3020,3580,'c')]
    out=tmp_path/'dub.wav';audit={}
    result=dub.render_subtitle_dubbing(cues,str(out),target_duration_ms=3580,alignment_mode='adaptive',timing_out=audit)
    assert result==str(out) and sf.info(out).frames==85920
    assert calls==['a','b','c']
    # RC158 proactively balances timing even below the 3x cap.
    assert audit['accelerated_count']==3 and 1.3<audit['max_actual_speed']<2.4
    assert all(r['fitted_ms']<=r['available_ms']+20 for r in audit['rows'])
    assert [r['original_start_ms'] for r in audit['rows']]==[0,1440,3020]
    assert all(abs(r['shift_ms'])<=350 for r in audit['rows'])
    assert any(r['shift_ms'] for r in audit['rows'])
    assert all(r['timing_authority']['verified'] for r in audit['rows'])


def test_adaptive_excess_aborts_without_replace(tmp_path,monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(48000,.1),24000))
    out=tmp_path/'out.wav';out.write_bytes(b'previous'); audit={'old':True}
    with pytest.raises(ValueError,match='3.00'):
        dub.render_subtitle_dubbing([Cue(0,400,'one')],str(out),target_duration_ms=400,alignment_mode='adaptive',timing_out=audit)
    assert out.read_bytes()==b'previous' and audit=={}


def test_partial_ram_telemetry_preserves_admission(monkeypatch):
    from types import SimpleNamespace
    import psutil
    from vnvoice.resource_runtime import memory_snapshot, protect_model_load
    monkeypatch.setattr(psutil,'virtual_memory',lambda:SimpleNamespace(available=128*1024**2))
    monkeypatch.setattr(psutil,'Process',lambda:(_ for _ in ()).throw(psutil.AccessDenied()))
    assert memory_snapshot()=={'available':128*1024**2,'total':None,'rss':None}
    with pytest.raises(RuntimeError,match='512 MiB'): protect_model_load()
