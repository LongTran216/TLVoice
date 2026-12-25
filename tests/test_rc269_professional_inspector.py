from pathlib import Path
from vnvoice.workspace_core import narration_inspector


def test_narration_missing_and_empty(tmp_path):
    assert not narration_inspector('')[1]
    path = tmp_path/'missing.wav'
    assert 'Không tìm thấy' in narration_inspector(str(path))[0]
    path.touch()
    assert narration_inspector(str(path)) == ('missing.wav\nTệp rỗng.', False)


def test_narration_available(tmp_path):
    path = tmp_path/'voice.wav'
    path.write_bytes(b'a'*1048576)
    detail, ready = narration_inspector(str(path))
    assert ready and '1.00 MiB' in detail


def test_background_refresh_preserves_tab():
    code = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    refresh = code.split('    def _timeline_refresh(',1)[1].split('    def _dialogue_ids(',1)[0]
    assert 'self._video_inspect_speech(*interval, focus=False)' in refresh
    assert 'self._video_inspect_track(5, focus=False)' in refresh
    assert 'self._video_inspect_track(self._video_context_kind, focus=False)' in refresh
    track = code.split('    def _video_inspect_track(',1)[1].split('    def _video_inspect_speech(',1)[0]
    assert 'if focus:\n            self.video_inspector_toggle.setChecked(True)\n        if focus or self._video_context_kind != track:\n            self._video_inspector_tabs.setCurrentIndex(0)' in track


def test_context_scroll_and_volume_controls():
    code = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert 'cue_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)' in code
    assert 'self._video_cue_scroll.setVisible(row >= 0)' in code
    assert 'self._video_cue_scroll.hide(); self._video_track_fields.show()' in code
    assert 'self.video_audio_output.mutedChanged.connect(update_preview_volume)' in code
    assert 'self._video_track_action_btn.setVisible(playable)' in code
