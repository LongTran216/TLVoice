from pathlib import Path
from vnvoice.music_runtime import dependency_role
from vnvoice.workspace_core import fit_client_to_screen

ROOT=Path(__file__).parents[1]

def test_windows_native_frame():
    x,y,w,h=fit_client_to_screen((200,60,1920,1080),(0,0,1920,1040),(8,31,8,8))
    assert x>=8 and y>=31 and x+w+8<=1920 and y+h+8<=1040

def test_timer_guard_and_disconnect():
    s=(ROOT/'src/vnvoice/main.py').read_text()
    assert 'signal.connect(self._schedule_timeline_refresh)' in s
    assert 'signal.disconnect(self._schedule_timeline_refresh)' in s
    assert 'isValid(timer)' in s
    assert 'lambda *args:self._timeline_timer.start()' not in s
    assert s.index('self._closing_window = True') < s.index('self._disconnect_timeline_updates()') < s.index('self.pro_timeline.release_preview(final=True)')

def test_smoke_checks_teardown():
    s=(ROOT/'scripts/verify_workspace.py').read_text()
    assert 'QEvent.DeferredDelete' in s and 'sys.excepthook' in s
    assert 'resize_test(w,h)' in s and 'window.resize(w,h)' not in s

def test_cpu_audit_groups():
    assert dependency_role('torch')=='cpu_binary_review'
    assert dependency_role('nano_vllm')=='llm_review'
    assert dependency_role('gradio')=='interface_review'
    assert dependency_role('tensorboard')=='training_review'
    assert dependency_role('diffusers')=='inference_or_unknown'
