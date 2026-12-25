import ast
import random
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from vnvoice.timeline_math import CueViewportIndex, cue_at_pixel
from vnvoice.composer_timeline import (visible_waveform_buckets, cursor_repaint_regions,
                                       TimelineViewport, cursor)


def test_short_cue_visible_width_and_clipped_left():
    cue = (1, 100, 110, 'short', 'A')
    idx = CueViewportIndex([cue])
    assert cue_at_pixel(idx, 187.5, 100, .01, 184, require_text=True) == cue
    assert cue_at_pixel(idx, 185, 200, .01, 184) == cue
    assert cue_at_pixel(idx, 183, 200, .01, 184) is None
    assert cue_at_pixel(idx, 189, 100, .01, 184) is None


def test_overlap_and_invisible_text():
    a = (0, 100, 110, 'A', 'speaker')
    b = (1, 110, 111, '', 'speaker')
    idx = CueViewportIndex([a,b])
    assert cue_at_pixel(idx, 187, 100, .01, 184, require_text=True) == a
    assert cue_at_pixel(idx, 187, 100, .01, 184) == b


def test_random_hit_parity():
    rng = random.Random(1018)
    for _ in range(50):
        cues = [(i,a,a+rng.randrange(1,500), 'text' if i%3 else '', '')
                for i,a in enumerate(rng.randrange(20000) for _ in range(500))]
        idx = CueViewportIndex(cues)
        scale = rng.uniform(.002,2); offset = rng.randrange(20000)
        for _ in range(30):
            x = rng.uniform(184, 1200)
            for require in (False,True):
                expected = next((c for c in reversed(cues) if (not require or c[3]) and
                                 184+(c[1]-offset)*scale <= x <= 184+(c[1]-offset)*scale+max(4,(c[2]-c[1])*scale)),None)
                assert cue_at_pixel(idx,x,offset,scale,184,require_text=require)==expected


@pytest.mark.parametrize('overview',[False,True])
def test_waveform_exact_bucket_parity(overview):
    rng=random.Random(1018)
    for _ in range(500):
        values=tuple(rng.random() for _ in range(rng.choice([1,256,512])))
        w=rng.uniform(9,50000); x=rng.uniform(-40000,1000)
        left=rng.uniform(75,1000); right=left+rng.uniform(1,800)
        draw_width=w-1 if overview else w
        step=max(1,int(len(values)/max(1,w)))
        expected=[(x+draw_width*k/len(values),max(values[k:k+step])) for k in range(0,len(values),step)
                  if left<=x+draw_width*k/len(values)<=right]
        assert list(visible_waveform_buckets(values,x,draw_width,left,right,bucket_width=w))==expected


def test_waveform_empty_and_boundary():
    assert list(visible_waveform_buckets([],0,100,0,100))==[]
    assert list(visible_waveform_buckets([.1],0,0,0,100))==[]
    assert list(visible_waveform_buckets([.1,.9],0,100,50,50))==[(50,.9)]


def test_cursor_regions_track_change_and_offscreen():
    assert cursor_repaint_regions((0,10),(1,20),0,100,75,1000)==((173,5,6,24),(273,35,6,24))
    assert cursor_repaint_regions((0,-10),(0,200),0,100,75,1000)==()
    assert cursor_repaint_regions(None,(1,0),0,100,75,1000)==((75,35,4,24),)
    assert cursor_repaint_regions((0,1),None,0,0,75,1000)==()


def test_position_wiring_partial_and_follow_full():
    path=Path(__file__).parents[1]/'src/vnvoice/composer_timeline_widget.py'
    cls=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.ClassDef))
    node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='set_position')
    ns=dict(cursor=cursor,cursor_repaint_regions=cursor_repaint_regions)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns)
    c=NS(tracks=[((0,100),('a',)),((0,100),('b',))],active=None,follow=False,
         viewport=TimelineViewport(),total_duration=lambda:100,width=lambda:1080,update=Mock())
    ns['set_position'](c,0,'a',10000)
    c.update.assert_called_once_with(173,5,6,24)
    c.update.reset_mock(); ns['set_position'](c,0,'a',10000); c.update.assert_not_called()
    c.viewport.scale(100,4,0); c.follow=True
    ns['set_position'](c,1,'b',90000); c.update.assert_called_once_with()
    c.update.reset_mock(); ns['set_position'](c,1,'b',91000)
    assert c.update.call_count==2 and all(len(call.args)==4 for call in c.update.call_args_list)

@pytest.mark.parametrize('group',[False,True])
def test_drag_same_snapped_result_skips_repaint(group):
    from vnvoice.timeline_math import edit_interval,group_drag_delta
    path=Path(__file__).parents[1]/'src/vnvoice/pro_timeline.py'
    cls=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.ClassDef))
    node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_update_drag_at')
    ns=dict(edit_interval=edit_interval,group_drag_delta=group_drag_delta)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns)
    c=NS(group_drag=({1,2},((100,500),),100,0,100) if group else None,
         drag=None if group else (1,100,200,100,'move',(100,200)),
         time=lambda x:x,duration=1000,snap=True,preview_timer=Mock(),update=Mock())
    c.preview_timer.isActive.return_value=False
    for x in range(100,150): ns['_update_drag_at'](c,x)
    c.update.assert_not_called(); c.preview_timer.start.assert_not_called()
    ns['_update_drag_at'](c,160); c.update.assert_called_once(); c.preview_timer.start.assert_called_once()
    for x in range(161,240): ns['_update_drag_at'](c,x)
    c.update.assert_called_once()
    ns['_update_drag_at'](c,100); assert c.update.call_count==2
