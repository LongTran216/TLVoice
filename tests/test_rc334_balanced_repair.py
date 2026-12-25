import numpy as np
import pytest
from vnvoice.balanced_subtitle_removal import BalancedRepairCache, repair_balanced_frame, remove_balanced


def test_exact_cache_parity_and_invalidation(monkeypatch):
    cv2=pytest.importorskip('cv2')
    rng=np.random.default_rng(9)
    frame=rng.integers(0,256,(180,320,3),dtype=np.uint8)
    boxes=[(80,100,120,25)]
    expected=repair_balanced_frame(frame.copy(),boxes)
    original=cv2.inpaint; calls=[]
    def counted(*args):
        calls.append(1); return original(*args)
    monkeypatch.setattr(cv2,'inpaint',counted)
    cache=BalancedRepairCache()
    for i in range(5):
        f=frame.copy(); f[0,0]=i
        result=repair_balanced_frame(f,boxes,cache=cache)
        e=expected.copy(); e[0,0]=i
        assert np.array_equal(result,e)
    assert len(calls)==1
    f=frame.copy(); f[90,90]=0
    repair_balanced_frame(f,boxes,cache=cache)
    assert len(calls)==2
    repair_balanced_frame(frame.copy(),boxes,padding=6,cache=cache)
    assert len(calls)==3
    repair_balanced_frame(frame.copy(),[(81,100,120,25)],padding=6,cache=cache)
    # translated crop is different for this source
    assert len(calls)==4


def test_cache_budget_and_copy():
    crop=np.zeros((10,10,3),np.uint8); calls=[]
    def repair(): calls.append(1); return crop+1
    cache=BalancedRepairCache(max_bytes=599)
    for _ in range(2): cache.apply(crop,(),repair)
    assert len(calls)==2 and cache.entry is None
    cache=BalancedRepairCache(max_bytes=600)
    out=cache.apply(crop,(),repair); out[:]=5
    assert np.all(cache.apply(crop,(),repair)==1)
    assert len(calls)==3


def test_pending_refresh_native_export(tmp_path,monkeypatch):
    import shutil, subprocess
    if not all(shutil.which(x) for x in ('ffmpeg','ffprobe')): pytest.skip('missing ffmpeg')
    cv2=pytest.importorskip('cv2'); tess=pytest.importorskip('pytesseract')
    from vnvoice import balanced_subtitle_removal as mod
    src=tmp_path/'src.mp4'; dst=tmp_path/'out.mp4'
    frames=[np.full((96,128,3),40 if i==0 else 180,np.uint8) for i in range(10)]
    subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','128x96','-r','10','-i','pipe:0','-c:v','libx264','-pix_fmt','yuv420p',str(src)],input=b''.join(f.tobytes() for f in frames),check=True)
    monkeypatch.setattr('vnvoice.tesseract_runtime.configure_pytesseract',lambda **k:'tesseract')
    monkeypatch.setattr(tess,'get_tesseract_version',lambda:'5')
    monkeypatch.setattr(tess,'get_languages',lambda **k:['eng'])
    calls=[]
    monkeypatch.setattr(mod,'_ocr_boxes',lambda frame,*a,**k: calls.append(float(frame.mean())) or [])
    remove_balanced(src,dst,languages='eng',sample_interval=2)
    assert len(calls)==2 and calls[0]<60 and calls[1]>150
    assert dst.is_file()


def test_cancel_before_native_setup(tmp_path):
    import threading
    pytest.importorskip('cv2'); pytest.importorskip('pytesseract')
    e=threading.Event(); e.set()
    with pytest.raises(RuntimeError,match='hủy'):
        remove_balanced(tmp_path/'missing.mp4',tmp_path/'out.mp4',cancel=e)
