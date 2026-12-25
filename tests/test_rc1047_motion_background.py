import cv2
import numpy as np
import pytest
from vnvoice import removal_pro as pro

ROI=(20,45,320,140)
BOX=(125,95,85,30)


def background(seed=40):
    rng=np.random.default_rng(seed)
    f=cv2.GaussianBlur(rng.integers(0,200,(200,360,3),dtype=np.uint8),(3,3),0)
    yy,xx=np.indices(f.shape[:2])
    return np.clip(f.astype('int16')+((xx//9+yy//11)%2*60)[:,:,None]-30,0,255).astype('uint8')


def fixture(base, shift=0, box=BOX):
    clean=np.roll(base,shift,axis=1)
    f=clean.copy(); x,y,w,h=box
    cv2.putText(f,'TEST',(x+2,y+25),cv2.FONT_HERSHEY_SIMPLEX,.8,(255,255,255),2)
    return clean,f


def state(**kw):
    from vnvoice.motion_background import MotionBackground
    return MotionBackground(**kw)


@pytest.fixture(autouse=True)
def known_boxes(monkeypatch):
    # isolate motion reconstruction from detector accuracy
    monkeypatch.setattr(pro,'visual_boxes',lambda *a: [])


def test_motion_restores_real_background_and_preserves_unmodified_pixels():
    base=background(); m=state(); _,a=fixture(base)
    pro.repair_checked(a,[BOX],ROI,motion=m)
    box=(165,95,85,30); clean,b=fixture(base,20,box)
    spatial,_=pro.repair_checked(b,[box],ROI)
    actual,_=pro.repair_checked(b,[box],ROI,motion=m)
    changed=np.any(actual!=spatial,axis=2)
    assert m.accepted==1 and m.pixels==int(changed.sum())>0
    assert np.array_equal(actual[changed],clean[changed])
    assert np.all(np.any(spatial!=b,axis=2)[changed])
    assert np.abs(actual.astype(float)-clean).sum()<np.abs(spatial.astype(float)-clean).sum()


@pytest.mark.parametrize('shift',[-20,20])
def test_both_directions_and_raw_only(shift):
    base=background(); m=state(); _,a=fixture(base)
    original=a.copy(); pro.repair_checked(a,[BOX],ROI,inplace=True,motion=m)
    assert np.array_equal(m.previous[1],original[m.previous[0][2]:m.previous[0][4],m.previous[0][1]:m.previous[0][3]])
    # raw retained even when caller owns and modifies source
    box=(BOX[0]+2*shift,*BOX[1:]); clean,b=fixture(base,shift,box)
    spatial,_=pro.repair_checked(b,[box],ROI)
    out,_=pro.repair_checked(b,[box],ROI,motion=m)
    diff=np.any(out!=spatial,axis=2)
    assert diff.any() and np.array_equal(out[diff],clean[diff])


@pytest.mark.parametrize('mode',['cut','flat','stationary','too_far'])
def test_reject_unproven_motion(mode):
    base=background() if mode!='flat' else np.full((200,360,3),70,np.uint8)
    m=state(); _,a=fixture(base); pro.repair_checked(a,[BOX],ROI,motion=m)
    box=(165,95,85,30)
    _,b=fixture(background(90) if mode=='cut' else base, {'cut':20,'flat':20,'stationary':0,'too_far':40}[mode],box)
    spatial,_=pro.repair_checked(b,[box],ROI)
    actual,_=pro.repair_checked(b,[box],ROI,motion=m)
    assert np.array_equal(actual,spatial) and m.accepted==0


def test_reset_on_no_ocr_and_no_cross_gap():
    base=background(); m=state(); _,a=fixture(base)
    pro.repair_checked(a,[BOX],ROI,motion=m)
    assert m.previous is not None
    pro.repair_checked(a,[],ROI,motion=m)
    assert m.previous is None
    box=(165,95,85,30); _,b=fixture(base,20,box)
    actual,_=pro.repair_checked(b,[box],ROI,motion=m)
    spatial,_=pro.repair_checked(b,[box],ROI)
    assert np.array_equal(actual,spatial) and m.attempts==0


def test_budget_and_exact_cache_isolation():
    base=background(); _,a=fixture(base); box=(165,95,85,30); _,b=fixture(base,20,box)
    m=state(max_bytes=1)
    pro.repair_checked(a,[BOX],ROI,motion=m)
    assert m.previous is None
    c=pro.ProPatchCache(); m=state()
    pro.repair_checked(a,[BOX],ROI,motion=m,patch_cache=c)
    actual,_=pro.repair_checked(b,[box],ROI,motion=m,patch_cache=c)
    spatial,_=pro.repair_checked(b,[box],ROI,patch_cache=c)
    expected,_=pro.repair_checked(b,[box],ROI)
    assert m.pixels>0 and not np.array_equal(actual,spatial)
    assert np.array_equal(spatial,expected)
    assert sum(x.nbytes for x in m.previous[1:])<=m.max_bytes


def test_static_cache_keeps_native_parity():
    _,a=fixture(background()); m=state(); c=pro.ProPatchCache()
    expected,_=pro.repair_checked(a,[BOX],ROI)
    for _ in range(4):
        actual,_=pro.repair_checked(a,[BOX],ROI,motion=m,patch_cache=c)
        assert np.array_equal(actual,expected)
    assert m.attempts==0 and c.hits==3


def test_local_conflict_blocks_donor_pixels(monkeypatch):
    # Use controlled spatial candidate and motion, isolate local verification.
    base=background(); m=state(); _,a=fixture(base)
    pro.repair_checked(a,[BOX],ROI,motion=m)
    box=(165,95,85,30); clean,b=fixture(base,20,box)
    # A small visible disagreement beside the target must not contaminate it.
    b[84:86,248:251]=255
    monkeypatch.setattr(m,'_translation',lambda *a: (-20,0))
    spatial,_=pro.repair_checked(b,[box],ROI)
    actual,_=pro.repair_checked(b,[box],ROI,motion=m)
    diff=np.any(actual!=spatial,axis=2)
    assert not diff[90:98,239:254].any()
    assert np.array_equal(actual[diff],clean[diff])


def test_native_export_motion_path_and_opt_out(tmp_path, monkeypatch):
    import subprocess
    from vnvoice import balanced_subtitle_removal as removal
    base=background(); box=(165,95,85,30)
    frames=[fixture(base,20*(i%2),box if i%2 else BOX)[1] for i in range(4)]
    src=tmp_path/'source.mkv'
    subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','360x200','-r','2','-i','pipe:0','-c:v','ffv1','-pix_fmt','bgr0',str(src)],input=b''.join(f.tobytes() for f in frames),check=True)
    monkeypatch.setattr('vnvoice.tesseract_runtime.configure_pytesseract',lambda **kw:'tesseract')
    monkeypatch.setattr('pytesseract.get_tesseract_version',lambda:'5')
    monkeypatch.setattr('pytesseract.get_languages',lambda **kw:['eng'])
    monkeypatch.setattr(removal,'_ocr_boxes',lambda f,*a,**kw:[BOX if np.array_equal(f,frames[0]) else box])
    messages=[]
    for enabled in (False,True):
        dst=tmp_path/f'out{enabled}.mkv'
        removal.remove_balanced(src,dst,region=ROI,languages='eng',sample_interval=.5,pro=True,motion_aware=enabled,on_progress=lambda *a:messages.append(a[-1]))
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(dst),'-map','0:v:0','-f','rawvideo','-pix_fmt','bgr24','-'])
        assert len(raw)==4*360*200*3
    assert any('bù chuyển động 3/3' in message for message in messages)
