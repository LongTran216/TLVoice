import json
from pathlib import Path
import pytest
from vnvoice.acceptance_metrics import score_casting


def test_overlap_and_voice_group_metrics():
    path = Path(__file__).parent / 'media/rc54/scoring_example.json'
    result = score_casting(json.loads(path.read_text()))
    assert result['diarization']['missed_ms'] == 991
    assert result['diarization']['der'] == pytest.approx(991 / 3490)
    assert result['voice_groups'] == dict(labeled=4, correct=2, incorrect=1, unknown=1, accuracy=.5)


def test_review_filters_original_rows_and_restores_binding(monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
    from vnvoice.speaker_review import SpeakerReview
    from vnvoice.video_tools import Cue
    app = QApplication.instance() or QApplication([])
    cues = [Cue(500, 960, 'Một', speaker='A'), Cue(1800, 2791, 'Hai', speaker='Chưa rõ')]
    media = Path(__file__).parent / 'media/rc54/overlap.mp4'
    dlg = SpeakerReview(None, media, cues, {0}, {'A':'Giọng A'}, [{'name':'Giọng A'}], ['', 'Hai vai chồng lấn'])
    assert dlg.rows.topLevelItemCount() == 1 and dlg.rows.currentItem().data(0, Qt.UserRole) == 1
    assert dlg.info.text() == 'Hai vai chồng lấn'
    dlg.role.setCurrentText('A')
    assert dlg.voice.currentData() == 'Giọng A'
    dlg.filter.setChecked(False)
    assert dlg.rows.topLevelItemCount() == 2 and dlg.rows.topLevelItem(0).text(3) == 'Đã khóa'
    dlg.close()
