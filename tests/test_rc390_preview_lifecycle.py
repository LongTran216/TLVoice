import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from threading import Event
from concurrent.futures import Future
import pytest

SOURCE = Path(__file__).parents[1]/'src/vnvoice/pro_timeline.py'
SLOTS = ('_future', '_narration_future', '_detail_future', '_voice_detail_future')

def controller():
    tree = ast.parse(SOURCE.read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'ProTimeline')
    names = ('release_preview', '_cancel_preview', '_submit_preview', 'set_media', 'set_narration', '_request_detail')
    node = ast.ClassDef(name='Controller', bases=[], keywords=[], body=[n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names], decorator_list=[])
    ns = {'Event': Event, '__package__':'vnvoice', '__name__':'vnvoice.pro_timeline'}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])), str(SOURCE), 'exec'), ns)
    c = ns['Controller']()
    c._preview_closed = False
    c.isVisible = Mock(return_value=True)
    c._tokens = {s: Event() for s in SLOTS}
    for s in SLOTS: setattr(c, s, Future())
    c._detail_timer = Mock(); c._poll = Mock(); c._executor = Mock()
    c.canvas = NS(update=Mock(), thumbs=[1], peaks=[1], detail_thumbs=[1], detail_peaks=[1], narration_peaks=[1], narration_detail=[1])
    c._media_key = c._narration_key = c._detail_key = c._detail_running_key = c._voice_detail_key = ('old',)
    return c

@pytest.mark.parametrize('final', [False, True])
def test_release_cancels_all_and_clears_source(final):
    c=controller(); tokens=list(c._tokens.values()); futures=[getattr(c,s) for s in SLOTS]; executor=c._executor
    c.release_preview(final=final)
    assert all(t.is_set() for t in tokens)
    assert all(f.cancelled() for f in futures)
    assert not c._tokens and all(getattr(c,s) is None for s in SLOTS)
    assert all(getattr(c,k) is None for k in ('_media_key','_narration_key','_detail_key','_detail_running_key','_voice_detail_key'))
    assert all(getattr(c.canvas,k)==[] for k in ('thumbs','peaks','detail_thumbs','detail_peaks','narration_peaks','narration_detail'))
    c._detail_timer.stop.assert_called_once(); c._poll.stop.assert_called_once()
    if final:
        executor.shutdown.assert_called_once_with(wait=False,cancel_futures=True)
        assert not hasattr(c,'_executor') and c._preview_closed
    else:
        executor.shutdown.assert_not_called(); assert not c._preview_closed
    c.release_preview(final=final) # safe repeated hide/close

@pytest.mark.parametrize('closed,visible',[(True,True),(False,False),(True,False)])
def test_hidden_or_closed_does_not_schedule(closed,visible):
    c=controller(); c._preview_closed=closed; c.isVisible.return_value=visible
    c._submit_preview('_future', Mock(), 'file')
    c.set_media('file',1000); c.set_narration('file',1000); c._request_detail()
    c._executor.submit.assert_not_called(); c._poll.start.assert_not_called()

def test_running_future_cooperative_cancel():
    c=controller(); f=c._future; f.set_running_or_notify_cancel(); token=c._tokens['_future']
    c.release_preview()
    assert token.is_set() and c._future is None
    f.set_result('stale')
    assert c.canvas.thumbs==[]

def test_close_reset_and_show_wiring():
    main=(SOURCE.parent/'main.py').read_text()
    assert 'self.pro_timeline.release_preview(final=True)' in main
    assert 'self.pro_timeline.preview_refresh_requested.connect(self._schedule_timeline_refresh)' in main
    assert 'self.pro_timeline.release_preview()' in main
    assert 'self.preview_refresh_requested.emit()' in SOURCE.read_text()
