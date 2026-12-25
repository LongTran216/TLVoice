"""Test actual panel lifecycle methods without importing the Qt runtime."""
import ast
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from vnvoice.speaker_workspace import speaker_stage, stage_progress, stage_status

SOURCE = Path(__file__).parents[1] / 'src/vnvoice/main.py'


def fn(module, name):
    def call(): pass
    call.__module__ = module
    call.__name__ = name
    return call


class Control:
    def __init__(self):
        self.enabled = True
        self.text = ''
        self.tip = ''
        self.maximum_value = 1000
        self.value = 0
    def setEnabled(self, enabled): self.enabled = enabled
    def setText(self, text): self.text = text
    def setToolTip(self, tip): self.tip = tip
    def setRange(self, minimum, maximum): self.maximum_value = maximum
    def setValue(self, value): self.value = value
    def setFormat(self, fmt): self.fmt = fmt
    def maximum(self): return self.maximum_value


def harness():
    cls = next(n for n in ast.parse(SOURCE.read_text()).body if isinstance(n, ast.ClassDef) and n.name == 'MainWindow')
    names = {'_speaker_activity_changed', '_speaker_stage_progress', '_sync_speaker_controls', '_request_speaker_cancel'}
    methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
    env = {'__package__': 'vnvoice'}
    exec(compile(ast.fix_missing_locations(ast.Module(body=methods,type_ignores=[])), str(SOURCE), 'exec'), env)
    obj = SimpleNamespace(queue=[], _queue_active=True, _active_speaker_stage='Nhận diện người nói',
        _speaker_stage_state=None, cancel_event=Event(), _speaker_stage_bar=Control(),
        _speaker_stage_label=Control(), _speaker_stop_button=Control(), _speaker_busy_controls=[Control(), Control()])
    for name in names: setattr(obj, name, env[name].__get__(obj))
    obj.request_cancel = lambda: obj.cancel_event.set()
    return obj


def test_task_stage_distinguishes_speaker_and_subtitle_reviews():
    assert speaker_stage(fn('vnvoice.speaker_context_review', 'managed_review')) == 'AI kiểm chứng ngữ cảnh'
    assert speaker_stage(fn('vnvoice.subtitle_context_review', 'managed_review')) is None
    assert speaker_stage(fn('other.speaker_diarization', 'diarize_video')) is None
    assert speaker_stage(fn('vnvoice.voice_classifier', 'analyze_cues')) == 'Phân tích chất giọng'


def test_progress_is_stage_bounded():
    assert stage_progress(0, 0) is None
    assert stage_progress(10, 20) == 500
    assert stage_progress(20, 20) == 999
    assert stage_progress(-2, 20) == 0
    assert stage_progress(22, 20) == 999


def test_progress_and_cancel_state():
    obj = harness()
    obj._speaker_activity_changed('waiting')
    assert obj._speaker_stage_bar.maximum() == 0
    assert all(not c.enabled for c in obj._speaker_busy_controls)
    assert obj._speaker_stop_button.enabled
    obj._speaker_activity_changed('running')
    obj._speaker_stage_progress(5, 10, 'ONNX')
    assert obj._speaker_stage_bar.value == 500
    assert '50.0%' in obj._speaker_stage_label.text
    assert obj._speaker_stage_bar.tip == 'ONNX'
    obj._request_speaker_cancel()
    obj._speaker_activity_changed('cancelling')
    assert not obj._speaker_stop_button.enabled
    obj._speaker_stage_progress(9, 10, 'late')
    assert obj._speaker_stage_bar.value == 500
    obj._speaker_activity_changed('stopped')
    assert obj._speaker_stage_bar.value == 0
    assert 'Đã dừng' in obj._speaker_stage_label.text


def test_next_stage_does_not_show_completed():
    obj = harness()
    obj.queue = [(fn('vnvoice.voice_classifier', 'analyze_cues'), (), None, None, {})]
    obj._speaker_activity_changed('completed')
    assert 'Chờ bước tiếp theo' in obj._speaker_stage_label.text
    assert obj._speaker_stage_bar.maximum() == 0
    assert not obj._speaker_stop_button.enabled
    obj._speaker_stage_progress(10,10,'late')
    assert obj._speaker_stage_bar.maximum() == 0
    obj.queue.clear()
    obj._speaker_activity_changed('completed')
    assert 'xem kết quả' in obj._speaker_stage_label.text
    assert obj._speaker_stage_bar.value == 1000


def test_other_tasks_disable_controls_but_cannot_be_cancelled_from_speaker_panel():
    obj = harness(); obj._active_speaker_stage = None
    obj._sync_speaker_controls()
    assert all(not c.enabled for c in obj._speaker_busy_controls)
    assert not obj._speaker_stop_button.enabled
    obj._speaker_activity_changed('running')
    obj._speaker_stage_progress(5,10,'unrelated')
    assert obj._speaker_stage_bar.value == 0
    obj._request_speaker_cancel()
    assert not obj.cancel_event.is_set()
    obj._queue_active = False
    obj._sync_speaker_controls()
    assert all(c.enabled for c in obj._speaker_busy_controls)


def test_failure_and_memory_pause_not_completed():
    obj = harness()
    for state in ('failed','ram_pause'):
        obj._speaker_activity_changed('running')
        obj._speaker_stage_progress(5,10,'stage')
        obj._speaker_activity_changed(state)
        assert obj._speaker_stage_bar.value == 0
        assert not obj._speaker_stop_button.enabled
    assert stage_status('step','failed').startswith('Lỗi')


def test_ui_wires_existing_signals_and_limits_progress_to_stage():
    source = SOURCE.read_text()
    assert 'self._speaker_stage_progress(done, total, path)' in source
    assert 'self._speaker_activity_changed(state)' in source
    assert 'self._speaker_stop_button.clicked.connect(self._request_speaker_cancel)' in source
    assert 'if first.column() <= 4 <= last.column():' in source
