import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from collections import deque
import random
import pytest
from vnvoice.studio_palette import preview_transport_style
from vnvoice.recall_verifier import AdaptiveRecallOrder

MAIN=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')

def method(name, **scope):
    cls=next(n for n in ast.parse(MAIN).body if isinstance(n,ast.ClassDef) and n.name=='VideoOverlayView')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'preview','exec'),scope)
    return scope[name]

@pytest.mark.parametrize('hover,drag,popup,hidden',[(False,False,False,True),(True,False,False,False),(False,True,False,False),(False,False,True,False)])
def test_hide_respects_interaction(hover,drag,popup,hidden):
    slider=NS(isSliderDown=lambda:drag)
    controls=Mock(); controls.rect.return_value.contains.return_value=hover
    controls.findChildren.return_value=[slider]
    obj=NS(_controls=controls,_fullscreen_mode=True,_hide_timer=Mock())
    method('_hide_controls',QCursor=NS(pos=lambda:None),QSlider=object,QApplication=NS(activePopupWidget=lambda:object() if popup else None))(obj)
    assert controls.hide.called == hidden
    assert obj._hide_timer.start.called != hidden

def test_overlay_detach_stops_timer_and_removes_filters():
    controls=Mock(); child=Mock(); controls.findChildren.return_value=[child]
    obj=NS(_controls=controls,_hide_timer=Mock())
    method('detach_controls',QWidget=object)(obj)
    assert obj._controls is None
    obj._hide_timer.stop.assert_called_once()
    controls.removeEventFilter.assert_called_once_with(obj)
    child.removeEventFilter.assert_called_once_with(obj)
    controls.setParent.assert_called_once_with(None)

def test_style_and_fullscreen_overlay_lifecycle():
    assert 'rgba(0, 0, 0, 105)' in preview_transport_style('dark',fullscreen=True)
    assert '#20252c' in preview_transport_style('dark')
    block=MAIN.split('    def _video_fullscreen(self):',1)[1].split('    def _video_begin_overlay_drag',1)[0]
    assert 'layout.addWidget(self.video_external_controls' not in block
    assert 'self.video_widget.set_controls(self.video_external_controls)' in block
    assert 'finally:' in block and 'self.video_widget.detach_controls()' in block
    assert 'old_layout.insertWidget(old_index + 1, self.video_external_controls, 0)' in block
    assert 'setMaximumWidth(16777215)' in block

def reference_next(queue, order):
    group=order.group(queue[0]); available={order.group(p) for p in queue}
    if len(available)==2 and all(v['checked'] for v in order.stats.values()):
        rates={k:(v['useful']+1)/(v['checked']+2) for k,v in order.stats.items()}
        if all(v['calls']>=2 for v in order.cost.values()):
            rates={k:(v['useful']+1)/(v['calls']+2)/max(.05,v['seconds']/v['calls']) for k,v in order.cost.items()}
        if rates['confirmation']!=rates['discovery']: group=max(rates,key=rates.get)
        if group==order.last and order.streak>=3: group='discovery' if group=='confirmation' else 'confirmation'
    i=next(i for i,p in enumerate(queue) if order.group(p)==group)
    queue.rotate(-i); item=queue.popleft(); queue.rotate(i)
    return item, bool(i)

@pytest.mark.parametrize('seed',range(10))
def test_scheduler_equivalent_with_replacements(seed):
    rng=random.Random(seed)
    items=[(i,i+1,[1] if rng.random()<.6 else []) for i in range(200)]
    q=deque(items); r={}; order=AdaptiveRecallOrder(items,r); iterator=iter(order); count=0
    while q:
        expected,reordered=reference_next(q,order)
        actual=next(iterator)
        assert actual==expected
        count+=reordered
        order.observe(order.group(actual),rng.random()<.5,rng.choice([None,.1,1.,4.]))
        if rng.random()<.08 and len(items)<250:
            i=len(items); new=(i,i+1,[1] if rng.random()<.5 else [])
            items.append(new); q.append(new); order.append(new)
    assert list(iterator)==[]
    assert r['independent_adaptive_reorders']==count
