from pathlib import Path
from vnvoice.speech_workspace import inspector_summary


def test_sample_matches_coverage():
    s = inspector_summary([(0,106100)], [(0,21900)])
    assert s['speech_ms'] == 106100 and s['missing_ms'] == 21900
    assert round(s['coverage'],1) == 79.4


def test_empty_map_is_not_full_coverage():
    assert inspector_summary([],[])['coverage'] is None


def test_no_missing_is_full_evidence_coverage():
    assert inspector_summary([(0,500)],[])['coverage'] == 100


def test_selected_gap_number_and_duration_union():
    s = inspector_summary([(0,1000),(500,2000)], [(0,300),(1000,1300)], (1000,1300))
    assert s['speech_ms'] == 2000 and s['gap_count'] == 2 and s['gap_index'] == 2
    assert s['coverage'] == 70


def test_dashboard_retains_summary_and_respects_empty_state():
    code = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    track = code.split('    def _video_inspect_track(',1)[1].split('    def _video_navigate_gap(',1)[0]
    assert 'self._video_speech_summary.setVisible(track == 5)' in track
    assert 'self._video_speech_bar.setVisible(coverage is not None)' in track
    assert 'self._video_speech_selection.show()' in track
    assert 'self._video_gap_asr_btn.setVisible((start,end) in self.pro_timeline.canvas.speech_gaps and end-start >= 100)' in track
    assert 'self._video_track_fields.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)' in code
