import shutil, subprocess, threading
import pytest
from vnvoice.video_ocr import build_cues, hybrid_match, roi_pixels, extract_video_ocr, region_preview
from vnvoice.video_tools import Cue


def test_grid_and_review():
    rows=build_cues([(0,'',0),(1,'你好',.95),(2,'你好',.98),(3,'',0),(4,'再见',.7)],4,1.2)
    assert [(r['start_ms'],r['end_ms']) for r in rows]==[(250,750),(1000,1200)]
    assert not rows[0]['review'] and rows[1]['review']


def test_hybrid_preserves_times_and_ambiguity():
    rows=build_cues([(0,'hello world',.99),(1,'hello world',.99)],4,1)
    speech=[Cue(100,600,'hello worlt',speaker='A')]
    merged,links=hybrid_match(rows,speech)
    assert links=={0:0} and merged[0]==Cue(100,600,'hello world',speaker='A')
    assert hybrid_match(rows,speech+speech)[1]=={}


def test_roi():
    assert roi_pixels(1920,1080,(0,.5,1,.5))==(0,540,1920,540)
    with pytest.raises(ValueError): roi_pixels(1920,1080,(.9,.5,.3,.5))


@pytest.fixture
def clip(tmp_path):
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg missing')
    p=tmp_path/'sample.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=640x360:r=24:d=2','-vf',"drawtext=text=HELLO WORLD:fontsize=42:fontcolor=white:x=(w-tw)/2:y=270:enable='gte(t,0.5)*lt(t,1.5)'",'-c:v','mpeg4',str(p)],check=True)
    return p


def test_ffmpeg_resume_and_real_preview(clip,tmp_path):
    event=threading.Event(); calls=[]
    def reader(img):
        calls.append(1);return ('HELLO WORLD',.99) if img.max()>100 else ('',0)
    def progress(done,total,stage):
        if done>=3:event.set()
    args=dict(fractions=(0,.65,1,.35),checkpoint_dir=tmp_path/'cp',reader=reader)
    with pytest.raises(InterruptedError): extract_video_ocr(clip,**args,cancel=event,progress=progress)
    result=extract_video_ocr(clip,**args)
    assert len(result['rows'])==1
    assert result['rows'][0]['start_ms']==500 and result['rows'][0]['end_ms']==1500
    assert result['calls']<result['samples']
    count=len(calls); assert extract_video_ocr(clip,**args)==result and len(calls)==count
    assert region_preview(clip,1).startswith(b'\x89PNG')


def test_real_tesseract(clip,tmp_path):
    if not shutil.which('tesseract'): pytest.skip('Tesseract missing')
    r=extract_video_ocr(clip,fractions=(0,.65,1,.35),language='eng',checkpoint_dir=tmp_path/'real')
    assert any('HELLO WORLD' in x['text'] for x in r['rows']),r


def test_preview_ocr_real(clip):
    from vnvoice.video_ocr import preview_ocr
    if not shutil.which('tesseract'): pytest.skip('Tesseract missing')
    result=preview_ocr(clip,.75,fractions=(0,.65,1,.35),language='eng')
    assert 1<=len(result)<=3
    assert result[0]['time_ms']==750
    assert any('HELLO WORLD' in x['text'] for x in result)


def test_force_rescan_and_bad_checkpoint(clip,tmp_path):
    from pathlib import Path
    calls=[]
    def reader(img):
        calls.append(1)
        return ('HELLO',.98) if img.max()>100 else ('',0.)
    args=dict(fractions=(0,.65,1,.35),checkpoint_dir=tmp_path/'cp',reader=reader)
    r=extract_video_ocr(clip,**args)
    n=len(calls)
    assert extract_video_ocr(clip,**args)==r and len(calls)==n
    assert extract_video_ocr(clip,**args,force_rescan=True)==r and len(calls)>n
    n=len(calls)
    Path(r['checkpoint']).write_text('{bad',encoding='utf-8')
    assert extract_video_ocr(clip,**args)==r and len(calls)>n


def test_checkpoint_rejects_invalid_sample(tmp_path):
    import json
    from vnvoice.video_ocr import load_checkpoint
    p=tmp_path/'bad.json'
    for samples in ([[2,'hello',.9]],[[0,'hello',float('nan')]],[[0,'hello',1.1]]):
        p.write_text(json.dumps(dict(samples=samples,calls=1,complete=True)),encoding='utf-8')
        with pytest.raises(ValueError): load_checkpoint(p,8)


def test_empty_complete_checkpoint_retries(clip,tmp_path):
    calls=[]
    def reader(img):
        calls.append(1)
        return ('HELLO',.98) if len(calls)>0 and enabled[0] and img.max()>100 else ('',0.)
    enabled=[False]
    args=dict(fractions=(0,.65,1,.35),checkpoint_dir=tmp_path/'cp',reader=reader)
    assert not extract_video_ocr(clip,**args)['rows']
    enabled[0]=True
    assert extract_video_ocr(clip,**args)['rows']
