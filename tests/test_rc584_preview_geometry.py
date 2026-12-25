import ast, math
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest

MAIN = (Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
TREE = ast.parse(MAIN)

def method(name, **scope):
    cls = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == 'VideoOverlayView')
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'preview','exec'),scope)
    return scope[name]

def view():
    return NS(_aspect=16/9, video_item=Mock(), canvas=Mock(), updateGeometry=Mock(), _fit_height=Mock(), fitInView=Mock(), _position_controls=Mock())

@pytest.mark.parametrize('w,h',[(1920,1080),(1280,720),(0,1080),(-1,720),(float('nan'),720),(720,float('inf'))])
def test_repeated_or_invalid_size_is_noop(w,h):
    v=view(); method('set_video_aspect',math=math,QSizeF=lambda *x:x,Qt=NS(KeepAspectRatio=1))(v,w,h)
    v.video_item.setSize.assert_not_called(); v.canvas.setSceneRect.assert_not_called(); v.fitInView.assert_not_called()

@pytest.mark.parametrize('w,h',[(1080,1920),(1000,1000),(2560,1080)])
def test_aspect_updates_once(w,h):
    v=view(); fn=method('set_video_aspect',math=math,QSizeF=lambda *x:x,Qt=NS(KeepAspectRatio=1))
    fn(v,w,h); fn(v,w*2,h*2)
    v.canvas.setSceneRect.assert_called_once_with(0,0,1920,1920/(w/h)); v.fitInView.assert_called_once()
    v._position_controls.assert_called_once()

def test_embedded_preview_in_fullscreen_main_window_still_bounded():
    from vnvoice.workspace_core import preview_height
    v=NS(_fullscreen_mode=False, _aspect=9/16,viewport=lambda:NS(width=lambda:900),window=lambda:NS(height=lambda:900,isFullScreen=lambda:True),maximumHeight=lambda:1000,minimumHeight=lambda:180,setMaximumHeight=Mock(),setMinimumHeight=Mock())
    method('_fit_height',preview_height=preview_height)(v)
    v.setMaximumHeight.assert_called_once_with(520); v.setMinimumHeight.assert_called_once_with(520)

def test_dialog_disposed_after_reparenting():
    block=MAIN.split('    def _video_fullscreen(self):',1)[1].split('    def _video_begin_overlay_drag',1)[0]
    assert block.index('old_layout.insertWidget(old_index + 1, self.video_external_controls, 0)') < block.index('dialog.deleteLater()')

def test_cancel_after_lease_does_not_read_or_load_model(tmp_path):
    import wave, threading
    from contextlib import contextmanager
    from vnvoice.recall_verifier import confirm_pending
    from vnvoice.recognition_performance import LazyEngine
    path=tmp_path/'audio.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','not compressed')); f.writeframes(b'\0\0'*16000)
    cancel=threading.Event()
    class Inference:
        @contextmanager
        def attempt(self,*args):
            cancel.set()
            yield
    # Verify the model is not even accessed after cancellation during lease entry.
    engine=Mock()
    factory=Mock(return_value=engine)
    report=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=0,end=1)])
    with pytest.raises(InterruptedError):
        confirm_pending([],[(0,1,[])],path,LazyEngine(factory),report,cancel=cancel,inference=Inference())
    factory.assert_not_called()
    engine.create_stream.assert_not_called()
    assert report['independent_checked']==0
