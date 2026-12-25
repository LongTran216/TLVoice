import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from vnvoice.timeline_math import CueViewportIndex
from vnvoice.speech_workspace import SpeechIntervalIndex


def method(name):
    tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/pro_timeline.py').read_text())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='ProTimeline')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name)
    scope={'SpeechIntervalIndex':SpeechIntervalIndex,'__name__':'vnvoice.pro_timeline','__package__':'vnvoice'}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'timeline','exec'),scope)
    return scope[name]

@pytest.mark.parametrize('left,right',[(0,100),(500,900),(100000,200000),(0,1000000)])
def test_viewport_cache(left,right):
    cues=[(i,i*100,i*100+120,str(i),'') for i in range(10000)]
    idx=CueViewportIndex(cues)
    expected=tuple(idx.visible(left,right,[0,9999]))
    idx.visible=Mock(wraps=idx.visible)
    result=idx.cached_visible(left,right,[0,9999])
    assert result==expected
    assert idx.cached_visible(left,right,[9999,0]) is result
    assert idx.visible.call_count==1
    assert idx.cached_visible(left,right,[])==tuple(CueViewportIndex(cues).visible(left,right))
    assert idx.visible.call_count==2
    idx.cached_visible(left+1,right+1,[])
    assert idx.visible.call_count==3


def test_speech_gap_reuse_and_invalidation(monkeypatch):
    from vnvoice import speech_workspace
    spy=Mock(wraps=speech_workspace.uncovered_ms)
    monkeypatch.setattr(speech_workspace,'uncovered_ms',spy)
    c=NS(speech_spans=(),speech_gaps=(),update=Mock())
    obj=NS(canvas=c)
    call=method('set_speech_map')
    rows=[[0,0,500,'hello','']]
    call(obj,[(0,1000)],rows)
    assert c.speech_gaps==((500,1000),)
    call(obj,[(0,1000)],rows)
    assert spy.call_count==1 and c.update.call_count==1
    rows[0][2]=900
    call(obj,[(0,1000)],rows)
    assert c.speech_gaps==((900,1000),) and spy.call_count==2
    call(obj,[],rows)
    assert c.speech_gaps==() and c.speech_spans==() and spy.call_count==2


def test_data_no_redundant_range_update():
    rows=[(0,0,500,'hello','')]
    c=NS(cues=rows,duration=1000,group_drag=None,drag=None,selected=0,update=Mock())
    obj=NS(canvas=c,update_range=Mock(),set_selected=Mock(),_detail_timer=Mock())
    obj._invalidate_detail=method('_invalidate_detail').__get__(obj)
    call=method('set_data')
    call(obj,1000,list(rows))
    assert c.cues is rows
    obj.update_range.assert_not_called()
    obj._detail_timer.start.assert_not_called()
    c.update.assert_not_called()
    call(obj,1000,[(0,0,1500,'hello','')])
    assert c.duration==1500 and c.cues[0][2]==1500
    obj.update_range.assert_called_once()
    obj._detail_timer.start.assert_called_once()
    c.update.assert_called_once()
