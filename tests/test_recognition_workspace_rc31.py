from pathlib import Path

SOURCE = ((Path(__file__).resolve().parents[1] / 'src/vnvoice/main.py').read_text() + (Path(__file__).resolve().parents[1] / 'src/vnvoice/main_widgets.py').read_text())
PART = SOURCE.split('    def _video_ai_tab(self):', 1)[1].split('    def _toggle_asr_advanced', 1)[0]


def test_primary_and_secondary_actions():
    assert 'recognitionRole' in PART
    for text in ('Bắt đầu nhận dạng', 'Phân vai', 'Dịch phụ đề'):
        assert f"role(QPushButton('{text}'), True)" in PART
    assert "role(QPushButton('Làm mới trạng thái'))" in PART
    assert 'Kiểm tra model kiểm chứng' not in PART
    assert "center_layout.addWidget(self.asr_model_panel)" in SOURCE
    assert "group_layout.addWidget(self.asr_model_panel)" not in PART
    assert 'group_layout.addWidget(self.asr_actions)' in PART


def test_action_strip_does_not_reparent():
    strip = SOURCE.split('class _RecognitionActions',1)[1].split('class _RemovalPreviewPanel',1)[0]
    assert 'self.actions.setDirection(direction)' in strip
    assert 'QSizePolicy.Maximum' in strip
    assert 'setParent(' not in strip and 'takeAt(' not in strip and 'deleteLater(' not in strip


def test_mode_specific_visibility_and_resume():
    refresh = SOURCE.split('    def _refresh_asr_verifiers',1)[1].split('    def _prepare_local_asr',1)[0]
    assert 'form.setRowVisible(control, not local)' in refresh
    assert 'video_asr_resume' not in refresh
    assert 'combo.setEnabled(active)' in refresh
    translation = SOURCE.split('    def _video_translation_mode_changed',1)[1].split('    def _video_check_translate',1)[0]
    assert 'self.translation_actions.reflow()' in translation
