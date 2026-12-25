from pathlib import Path
from vnvoice.speaker_workspace import label_metrics, preset_options


def test_label_coverage():
    assert label_metrics(['Speaker 1',' Speaker 1 ', 'Speaker 2', '', 'Chưa rõ', 'Chưa xác định']) == (2,3,3)
    assert label_metrics([]) == (0,0,0)
    assert label_metrics(['Nam (ước lượng)', 'Nữ (ước lượng)']) == (2,2,0)


def test_presets_are_explicit_and_do_not_enable_experiments():
    assert preset_options('') is None
    assert preset_options('fast') == dict(classify=False,cast=False,review=False,open_review=False)
    assert preset_options('balanced')['classify']
    assert preset_options('deep')['open_review']


def test_ui_keeps_callbacks_and_manual_review():
    source = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    for callback in ('_video_diarize','_video_speaker_report','_video_speaker_context_review','_video_selected_acoustic_review','_video_auto_acoustic_review'):
        assert ('.clicked.connect(self.'+callback+')' in source or
                any('.addAction(' in line and 'self.'+callback+')' in line for line in source.splitlines()))
    assert "preset.activated.connect(apply_speaker_preset)" in source
    assert "self.video_split_clusters.setChecked(False)" in source
    assert 'model.rowsInserted, model.rowsRemoved, model.modelReset' in source
