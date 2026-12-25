def test_selective_timing_dialog(monkeypatch):
    import pytest
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from vnvoice.alignment_review import AlignmentReview
    from vnvoice.cue_alignment import TimingProposal
    from vnvoice.video_tools import Cue
    app = QApplication.instance() or QApplication([])
    proposals = [TimingProposal(0, 600, 800), TimingProposal(1, 1000, 1200)]
    cues = [Cue(400, 900, 'Một'), Cue(1250, 1500, 'Hai')]
    dialog = AlignmentReview(None, 'unused.mp4', cues, proposals)
    assert not dialog.selected() and not dialog.apply.isEnabled()
    dialog.select_all(True)
    assert dialog.selected() == proposals
    from PySide6.QtCore import Qt
    dialog.table.item(0, 0).setCheckState(Qt.Unchecked)
    assert dialog.selected() == proposals[1:]
    assert dialog.table.item(1, 5).text() == '-250 / -300 ms'
    dialog.select_all(False)
    assert not dialog.apply.isEnabled()
    dialog.close()


def test_alignment_fixture_selected_rows_only():
    from pathlib import Path
    from vnvoice.cue_alignment import propose
    from vnvoice.video_tools import parse_srt
    folder = Path(__file__).parent / 'media' / 'rc52'
    late = parse_srt((folder / 'late_250ms.srt').read_text(encoding='utf-8-sig'))
    reference = parse_srt((folder / 'reference.srt').read_text(encoding='utf-8-sig'))
    proposals = propose(late, reference, locked={1})
    assert [p.row for p in proposals] == [0, 2]
    for p in proposals:
        assert (p.start_ms, p.end_ms) == (reference[p.row].start_ms, reference[p.row].end_ms)
        assert p.start_ms - late[p.row].start_ms == -250


def test_reference_dub_keeps_all_three_utterances(tmp_path):
    import shutil
    import subprocess
    from pathlib import Path
    import numpy as np
    import pytest
    from vnvoice.media_integrity import probe_video
    from vnvoice.video_tools import parse_srt, render_video
    if not all(shutil.which(tool) for tool in ('ffmpeg', 'ffprobe')):
        pytest.skip('FFmpeg and FFprobe required')
    folder = Path(__file__).parent / 'media' / 'rc52'
    out = tmp_path / 'mix.mp4'
    render_video(folder / 'silent.mp4', out, narration=folder / 'narration.wav',
                 audio_mode='mix', limit_to_video=True)
    info = probe_video(out)
    assert info['audio_streams'] == 1 and abs(info['duration'] - 12) < .05

    def pcm(path):
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                       '-ar', '16000', '-ac', '1', '-f', 's16le', '-'])
        return np.frombuffer(raw, dtype='<i2').astype(float)

    original = pcm(folder / 'narration.wav')
    rendered = pcm(out)
    quiet = np.ones(len(rendered), dtype=bool)
    for cue in parse_srt((folder / 'reference.srt').read_text(encoding='utf-8-sig')):
        start, end = cue.start_ms * 16, cue.end_ms * 16
        assert np.corrcoef(original[start:end], rendered[start:end])[0, 1] > .95
        quiet[max(0, start - 1024):end + 1024] = False
    assert np.abs(rendered[quiet]).max() < 50
