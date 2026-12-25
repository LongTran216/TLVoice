import threading
from pathlib import Path
from types import SimpleNamespace
import pytest
from vnvoice import resource_runtime as r
from vnvoice.studio_palette import studio_palette, is_dark_palette, palette_values, make_palette
from vnvoice.preferences import save_preferences, load_preferences

@pytest.mark.parametrize('profile,available,expected', [('eco',8,True),('balanced',3,True),('performance',3,True),('balanced',4,False),('performance',8,False),('eco',None,True),('balanced',None,False)])
def test_boundary_policy(profile,available,expected):
    assert r.should_release_idle_tts(None if available is None else {'available':available*2**30},profile)==expected

def test_reclaim_busy_lock(monkeypatch):
    ready=threading.Event(); stop=threading.Event()
    def hold():
        with r.MODEL_LOCK:
            ready.set(); stop.wait(3)
    t=threading.Thread(target=hold); t.start()
    try:
        assert ready.wait(2)
        assert r.reclaim_idle_tts() is False
    finally:
        stop.set(); t.join()

def test_reclaim_loaded_model(monkeypatch):
    from vnvoice import service, production_runtime
    fake=SimpleNamespace(ready=True)
    monkeypatch.setattr(service,'engine',fake)
    monkeypatch.setattr(r,'_profile','balanced')
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':2**30})
    calls=[]
    monkeypatch.setattr(production_runtime,'release_tts',lambda:calls.append(True))
    assert r.reclaim_idle_tts() is True
    assert calls==[True]
    fake.ready=False
    assert r.reclaim_idle_tts() is False
    assert calls==[True]

def test_cleanup_after_failure_does_not_mask_error(monkeypatch,tmp_path):
    from vnvoice.gui_task_runtime import gui_task_scope
    calls=[]
    def fail():
        calls.append(True); raise RuntimeError('cleanup')
    monkeypatch.setattr(r,'reclaim_idle_tts',fail)
    with pytest.raises(ValueError,match='original'):
        with gui_task_scope('test',tmp_path):
            assert not calls
            raise ValueError('original')
    with gui_task_scope('next',tmp_path): pass
    assert calls==[True,True]

@pytest.mark.parametrize('name,dark',[('noir_champagne',True),('ink_jade',True),('velvet_bordeaux',True),('ivory_mocha',False)])
def test_theme_mode_and_persistence(name,dark,tmp_path):
    p=studio_palette(name)
    assert is_dark_palette(p)==dark
    assert is_dark_palette(make_palette(palette_values(p)))==dark
    f=tmp_path/'prefs.json'; save_preferences({'theme':name},f)
    assert load_preferences(f)['theme']==name

def test_motion_removed():
    src=Path(__file__).resolve().parents[1]/'src'/'vnvoice'
    assert not (src/'ui_motion.py').exists()
    s=(src/'main.py').read_text()
    assert all(x not in s for x in ('MotionController','motion_enabled','QPropertyAnimation','class ButtonMotion'))
