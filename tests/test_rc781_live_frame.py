import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from vnvoice.live_frame import surface_rect, position_scale
from vnvoice.frame_preview_geometry import preview_geometry

@pytest.mark.parametrize('source,target',[((1920,1080),(720,1280)),((720,1280),(1920,1080)),((720,1280),(1080,1920))])
@pytest.mark.parametrize('fit',['contain','blur','cover','cover_start','cover_end','cover_30'])
def test_surface_matches_export_geometry(source,target,fit):
    x,y,w,h=surface_rect(source,target,fit)
    assert (w*target[0])/(h*target[1])==pytest.approx(source[0]/source[1])
    crop,dest=preview_geometry(source,target,fit)
    if fit in ('contain','blur'):
        assert (x,y,w,h)==dest
    else:
        assert x<=0 and y<=0 and x+w>=1-1e-9 and y+h>=1-1e-9
        assert (-x/w,-y/h,1/w,1/h)==pytest.approx(crop)

def test_scale():
    assert position_scale((720,1280))==pytest.approx(1920*1280/720/1080)
    assert position_scale((1920,1080))==1

def test_composer_preview_scope():
    path=Path(__file__).parents[1]/'src/vnvoice/long_video_workspace.py'
    cls=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='LongVideoWorkspace')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='sync_preview_frame')
    ns={}; exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),'exec'),ns)
    obj=NS(_preview_screen=Mock(),size=NS(currentData=lambda:(720,1280)),fit=NS(currentData=lambda:'contain'),live_frame=NS(isChecked=lambda:True),preview_mode=Mock(),status=Mock())
    for mode,target in [(0,(720,1280)),(1,None),(2,None)]:
        obj.preview_mode.currentIndex.return_value=mode; ns['sync_preview_frame'](obj)
        obj._preview_screen.set_output_frame.assert_called_with(target,'contain')
