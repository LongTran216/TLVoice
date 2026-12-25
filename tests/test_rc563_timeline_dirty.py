import ast
import random
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from vnvoice.timeline_math import waveform_pixel_slice, dirty_time_window, CueViewportIndex


def test_pixel_slice_random_parity():
    rng = random.Random(563)
    points = tuple((x, rng.random()) for x in range(184, 2400) if rng.random() > .2)
    for _ in range(300):
        a = rng.randrange(2500); b = a + rng.randrange(200)
        assert waveform_pixel_slice(points, a, b) == tuple(p for p in points if a <= p[0] <= b)
    assert waveform_pixel_slice(points, 10, 2) == ()


def test_dirty_window_conservative_cue_geometry():
    rng = random.Random(563)
    for _ in range(80):
        scale = rng.uniform(.001, 2); offset = rng.randrange(10000)
        left = rng.randrange(184, 1200); right = left + 9
        lo, hi = dirty_time_window(offset, scale, 184, 1280, left, right)
        cues = [(i, a, a+rng.randrange(1, 1000), 'x', '') for i,a in enumerate(rng.randrange(100000) for _ in range(300))]
        candidates = {c[0] for c in CueViewportIndex(cues).visible(lo, hi)}
        for i,a,b,_,_ in cues:
            x = 184 + (a-offset)*scale
            if x <= right and x+max(4,(b-a)*scale) >= left:
                assert i in candidates
    assert dirty_time_window(0, 1, 184, 1280, 0, 100) == (1, 0)


def controller():
    path = Path(__file__).parents[1]/'src/vnvoice/pro_timeline.py'
    tree = ast.parse(path.read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'ProTimeline')
    names = {'set_data','set_selected','_invalidate_detail'}
    scope = {}
    exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names],type_ignores=[]),str(path),'exec'),scope)
    c = NS(canvas=NS(cues=[(0,0,100,'a','')],duration=1000,selected=0,group_rows=set(),drag=None,group_drag=None,update=Mock()),update_range=Mock(),_detail_timer=Mock(),inspect_button=Mock(),selection_info=Mock())
    c.canvas.cue_index = lambda: CueViewportIndex(c.canvas.cues)
    c.inspect_button.isEnabled.return_value = True
    state = {'text':'','tip':''}
    c.selection_info.text.side_effect = lambda: state['text']
    c.selection_info.toolTip.side_effect = lambda: state['tip']
    c.selection_info.setText.side_effect = lambda v: state.update(text=v)
    c.selection_info.setToolTip.side_effect = lambda v: state.update(tip=v)
    for n in names: setattr(c,n,scope[n].__get__(c))
    return c,state


def test_selection_noop_and_group_change():
    c,state = controller(); c.set_selected(0)
    for _ in range(100): c.set_selected(0)
    assert c.canvas.update.call_count == 1
    assert c.selection_info.setText.call_count == 1
    assert c.selection_info.setToolTip.call_count == 1
    c.canvas.group_rows.add(1); c.set_selected(0)
    assert c.canvas.update.call_count == 2
    state['text'] = 'drag preview'; c.set_selected(0)
    assert 'Câu 1' in state['text']


def test_data_changes_refresh_even_with_same_selection():
    c,_ = controller(); c.set_selected(0); c.canvas.update.reset_mock()
    c.set_data(1000,c.canvas.cues); c.canvas.update.assert_not_called()
    c.set_data(1000,[*c.canvas.cues,(1,200,300,'new','')]); c.canvas.update.assert_called_once()
    c._detail_timer.start.assert_not_called()
    c.set_data(2000,c.canvas.cues); c.update_range.assert_called_once(); c._detail_timer.start.assert_called_once()


def test_source_signature_includes_ctime(tmp_path):
    from vnvoice.timeline_media import source_signature
    p=tmp_path/'a'; p.write_bytes(b'a')
    assert source_signature(p)[-1] == p.stat().st_ctime_ns
    tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/pro_timeline.py').read_text())
    assert any(isinstance(n,ast.ImportFrom) and n.module=='timeline_media' and any(a.name=='source_signature' for a in n.names) for n in tree.body)
