from pathlib import Path
import ast
from types import SimpleNamespace as NS
import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT/'src/vnvoice/main.py').read_text(encoding='utf-8')


def test_design_panel_never_shown_before_parenting():
    video = SOURCE.split('    def _video_tab(self):',1)[1].split('    def _video_ai_tab(self):',1)[0]
    assert 'opts = QGroupBox(w)' in video
    assert video.index('layout.addWidget(opts)') < video.index('toggle_design(opened, persist=False)')
    assert 'toggle_timeline(self.timeline_toggle.isChecked(), persist=False)' in video
    assert "if os.getenv('VNVOICE_SAFE_START') == '1':\n                return False" in video
    assert 'from .compact_flow' not in SOURCE
    assert not (ROOT/'src/vnvoice/compact_flow.py').exists()


def test_startup_timers_after_initialization():
    init = SOURCE.split('class MainWindow(QMainWindow, StoryWorkspaceMixin, VideoRecoveryMixin):',1)[1].split('    def toggle_navigation',1)[0]
    for timer in ('_session_autosave_timer', '_voice_sync_timer', '_task_refresh_timer'):
        assert init.count(f'self.{timer}.start()') == 1
        assert init.index(f'self.{timer}.start()') > init.index('self.refresh_voices()')
    assert 'Startup: MainWindow initialized' in init
    assert 'Startup: building page' in init


@pytest.mark.parametrize('retry_unknown,retry_selected', [(False, False), (True, False), (False, True)])
def test_all_diarize_paths_preflight_before_queue(tmp_path, monkeypatch, retry_unknown, retry_selected):
    from vnvoice import speaker_diarization, sherpa_models, voice_classifier
    src = tmp_path/'test.mp4'; src.write_bytes(b'x')
    monkeypatch.setattr(speaker_diarization, 'engine_ready', lambda *_: True)
    monkeypatch.setattr(voice_classifier, 'valid_model', lambda *_: True)
    monkeypatch.setattr(voice_classifier, 'model_path', lambda variant=None: tmp_path/'model.onnx')
    monkeypatch.setattr(sherpa_models, 'missing', lambda: ['embedding.onnx'])
    monkeypatch.setattr(sherpa_models, 'model_root', lambda: tmp_path)
    messages = []
    def forbidden(*args, **kwargs):
        pytest.fail('Missing Sherpa model must not enqueue or collect cues')
    fake = NS(video_source=NS(text=lambda: str(src)), video_cues=NS(rowCount=lambda: 1),
              video_speaker_mode=NS(currentData=lambda: 'gender'),
              video_classifier_variant=NS(currentData=lambda: 'v1'),
              video_speaker_engine=NS(currentData=lambda: 'sherpa_onnx'),
              video_ai_status=NS(setText=messages.append), enqueue=forbidden,
              _video_collect_cues=forbidden, _queue_active=False, queue=[])
    node = next(n for n in ast.walk(ast.parse(SOURCE)) if isinstance(n, ast.FunctionDef) and n.name == '_video_diarize_impl')
    module = ast.Module(body=[node], type_ignores=[])
    ns = {'__name__':'vnvoice.main', '__package__':'vnvoice', 'Path':Path,
          'QMessageBox':NS(question=lambda *a: 0, Yes=1, warning=lambda *a: messages.append(a[-1]))}
    exec(compile(module, '<diarize_preflight>', 'exec'), ns)
    ns['_video_diarize_impl'](fake, retry_unknown, retry_selected)
    assert any('embedding.onnx' in message for message in messages)
