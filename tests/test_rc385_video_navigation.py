import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from vnvoice.timeline_math import follow_offset, ruler_ticks, ruler_label

@pytest.mark.parametrize('pos,offset,expected',[(1000,0,0),(2500,0,0),(2600,0,2100),(10000,0,7500),(50,5000,0),(7500,7500,7500)])
def test_follow(pos,offset,expected):
    assert follow_offset(pos,offset,10000,4)==expected

@pytest.mark.parametrize('duration,zoom,width',[(1000,64,800),(36000000,1,1920),(100000,8,1),(1,64,10000)])
def test_ticks(duration,zoom,width):
    ticks,step=ruler_ticks(duration,zoom,width,0)
    assert step>=1 and len(ticks)<=max(2,width//90+2)
    assert all(0<=x<=duration for x in ticks)

def test_labels():
    assert ruler_label(1234,10)=='00:01.23'
    assert ruler_label(3600000,1000)=='01:00:00'

@pytest.mark.parametrize('enabled,drag,expected',[(True,None,2100),(False,None,None),(True,object(),None)])
def test_playback_binding(enabled,drag,expected):
    tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/pro_timeline.py').read_text())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='ProTimeline')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='set_playback_position')
    scope={'follow_offset':follow_offset}; exec(compile(ast.Module(body=[fn],type_ignores=[]),'timeline','exec'),scope)
    c=NS(drag=drag,group_drag=None,offset=0,duration=10000,zoom=4,set_position=Mock())
    obj=NS(canvas=c,follow_action=NS(isChecked=lambda:enabled),scroll=Mock())
    scope[fn.name](obj,2600)
    c.set_position.assert_called_once_with(2600)
    if expected is None: obj.scroll.setValue.assert_not_called()
    else: obj.scroll.setValue.assert_called_once_with(expected)
