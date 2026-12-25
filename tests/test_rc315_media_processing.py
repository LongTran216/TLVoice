import numpy as np
import pytest
from vnvoice import removal_pro as pro
from vnvoice.balanced_subtitle_removal import _fps_from_timing


def test_visual_cache_exact_and_invalidates(monkeypatch):
    calls=[]
    monkeypatch.setattr(pro,'visual_boxes',lambda f,r: calls.append(r) or [(1,2,3,4)])
    frame=np.zeros((80,100,3),np.uint8); roi=(0,40,100,40)
    cache=pro.VisualBoxCache()
    assert cache.get(frame,roi)==[(1,2,3,4)]
    frame[0,0]=1
    assert cache.get(frame,roi)==[(1,2,3,4)] and len(calls)==1
    frame[41,0]=1
    cache.get(frame,roi); assert len(calls)==2
    cache.get(frame,(0,41,100,39)); assert len(calls)==3
    cache=pro.VisualBoxCache(max_bytes=1)
    cache.get(frame,roi); cache.get(frame,roi); assert len(calls)==5


def test_repair_cache_parity():
    import cv2
    frame=np.full((120,320,3),80,np.uint8)
    cv2.putText(frame,'TEST WORD',(30,100),cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,0),5)
    cv2.putText(frame,'TEST WORD',(30,100),cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,255),1)
    roi=(0,60,320,60); cache=pro.VisualBoxCache()
    for i in range(10):
        f=frame.copy(); f[0,0]=i
        expected,changed=pro.repair_checked(f,[],roi)
        actual,modified=pro.repair_checked(f.copy(),[],roi,inplace=True,visual_cache=cache)
        assert modified==changed and np.array_equal(actual,expected)


def test_fps_guard():
    assert _fps_from_timing({'avg_frame_rate':'30000/1001','r_frame_rate':'30000/1001'})==pytest.approx(29.97003)
    with pytest.raises(ValueError,match='biến thiên'):
        _fps_from_timing({'avg_frame_rate':'20/1','r_frame_rate':'30/1'})


def test_truncated_soft_removal_keeps_output(tmp_path):
    import shutil,subprocess
    from vnvoice.subtitle_removal import remove_subtitles_safe
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    src=tmp_path/'source.mp4'; dst=tmp_path/'out.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=128x96:rate=15','-t','3','-c:v','mpeg4','-movflags','+faststart',str(src)],check=True)
    data=src.read_bytes(); src.write_bytes(data[:len(data)//2]); dst.write_bytes(b'old')
    with pytest.raises(RuntimeError): remove_subtitles_safe(src,dst)
    assert dst.read_bytes()==b'old'


def test_native_pro_export(tmp_path):
    import shutil,subprocess
    from vnvoice.balanced_subtitle_removal import remove_balanced
    from vnvoice.media_integrity import probe_video
    if not all(shutil.which(x) for x in ('ffmpeg','ffprobe','tesseract')): pytest.skip('native tools unavailable')
    pytest.importorskip('cv2'); tess=pytest.importorskip('pytesseract')
    if 'eng' not in tess.get_languages(config=''): pytest.skip('English OCR data missing')
    src=tmp_path/'source.mp4'; dst=tmp_path/'out.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=320x180:r=10:d=2','-f','lavfi','-i','sine=frequency=440:duration=2','-vf','drawtext=text=HELLO WORLD:fontsize=25:fontcolor=white:borderw=2:x=50:y=130','-c:v','libx264','-c:a','aac',str(src)],check=True)
    remove_balanced(src,dst,region=(0,100,320,80),languages='eng',pro=True)
    a,b=probe_video(src),probe_video(dst)
    for key in ('duration','width','height','audio_streams','subtitle_streams'): assert a[key]==b[key]
    assert a['video_timing']['nb_frames']==b['video_timing']['nb_frames']=='20'
