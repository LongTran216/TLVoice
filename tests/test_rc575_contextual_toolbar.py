"""Headless regression of the contextual toolbar and redundant work guards."""
import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest

ROOT=Path(__file__).parents[1]/'src/vnvoice'
SOURCE=(ROOT/'pro_timeline.py').read_text(encoding='utf-8')
MAIN=(ROOT/'main.py').read_text(encoding='utf-8')

def method(name):
    cls=next(n for n in ast.parse(SOURCE).body if isinstance(n,ast.ClassDef) and n.name=='ProTimeline')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name)
    scope={}; exec(compile(ast.Module(body=[fn],type_ignores=[]),'timeline','exec'),scope)
    return scope[name]

@pytest.mark.parametrize('zoom,factor,offset',[(1,0,0),(1,0.5,0),(64,1.5,1000)])
def test_zoom_boundary_no_repaint(zoom,factor,offset):
    c=NS(LEFT_WIDTH=184,width=lambda:1000,x=lambda _:200,time=lambda _:0,position=0,drag=None,group_drag=None,zoom=zoom,offset=offset,update=Mock())
    obj=NS(canvas=c,zoom_label=Mock(),update_range=Mock(),scroll=Mock(),_detail_timer=Mock())
    method('change_zoom')(obj,factor)
    c.update.assert_not_called(); obj.update_range.assert_not_called(); obj._detail_timer.start.assert_not_called()

@pytest.mark.parametrize('index,visible',[(0,True),(2,True),(4,False),(5,False)])
def test_visibility_idempotent(index,visible):
    c=NS(hidden_tracks={4,5},SUBTITLE_TRACK_INDEX=2,update=Mock(),setFixedHeight=Mock(),cancel_drag=Mock())
    obj=NS(canvas=c,track_actions={})
    method('set_track_visible')(obj,index,visible)
    c.update.assert_not_called(); c.setFixedHeight.assert_not_called(); c.cancel_drag.assert_not_called()

def test_hide_subtitle_still_cancels_drag():
    c=NS(hidden_tracks={4,5},SUBTITLE_TRACK_INDEX=2,update=Mock(),cancel_drag=Mock())
    obj=NS(canvas=c,track_actions={})
    method('set_track_visible')(obj,2,False)
    assert 2 in c.hidden_tracks
    c.update.assert_called_once(); c.cancel_drag.assert_called_once()

def test_preview_maintenance_group():
    block=MAIN.split('preview_options = QToolButton()',1)[1].split('self._video_proxy_session = None',1)[0]
    assert "preview_menu.addAction('Nạp lại video nguồn'" in block
    assert "preview_menu.addAction('Proxy', self._video_create_proxy)" in block
    assert 'self.video_proxy_button = proxy' in block
    assert block.count('bar.addWidget(')==1
    assert "context.addAction('Quét lời thoại bị bỏ sót…'" not in MAIN

def test_menu_groups_preserve_controls():
    for title in ('Lớp cơ bản','Phân tích lời thoại','Điều hướng','Biên tập'):
        assert f"menu.addSection('{title}')" in SOURCE
    for title in ('Theo dõi vị trí phát','Đến vị trí phát','Bám mốc 100 ms','Khóa phụ đề'):
        assert f"menu.addAction('{title}'" in SOURCE
