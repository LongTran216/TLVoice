from pathlib import Path
from unittest.mock import patch
from vnvoice.resource_runtime import cpu_budget, model_scope, coordinated_model

def test_navigation_removed():
    s=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding="utf-8")
    assert 'def _autonomous_tab' not in s
    assert 'self._autonomous_tab()' not in s
    assert "('Biên tập video', self._scroll_workspace(build_page('Video editor', self._video_tab)))" in s
    assert "('Xóa phụ đề gốc', build_page('Subtitle removal', self._subtitle_removal_tab))" in s

def test_cpu_budget():
    with patch('os.cpu_count',return_value=64):
        assert 1 <= cpu_budget(4) <= 4

def test_release_before_model():
    events=[]
    @coordinated_model
    def work(): events.append('work'); return 7
    with patch('vnvoice.production_runtime.release_tts',side_effect=lambda:events.append('release')):
        assert work()==7
    assert events==['release','work']

def test_scope_reentrant():
    with model_scope():
        with model_scope(): pass
