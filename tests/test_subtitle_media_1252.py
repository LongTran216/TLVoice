from vnvoice.video_tools import Cue, parse_srt, write_srt
from vnvoice.subtitle_quality import audit_cues, audit_summary
from vnvoice.smart_media_inspector import inspect_media


def test_audit_detects_negative_invalid_order_overlap():
    cues = [Cue(1000, 2200, 'Một'), Cue(500, 800, 'Hai'), Cue(-5, 100, 'Ba'), Cue(3000, 3000, 'Lỗi')]
    issues = audit_cues(cues)
    messages = [x[2] for x in issues]
    assert any('Thứ tự' in m for m in messages)
    assert any('Chồng' in m for m in messages)
    assert any('âm' in m for m in messages)
    assert any('kết thúc' in m for m in messages)
    assert cues[0].start_ms == 1000  # read-only


def test_audit_long_multiline_duplicate():
    cues = [Cue(0, 1000, 'Xin chào'), Cue(1000, 2000, 'Xin chào'), Cue(2000, 2100, 'Dòng 1\nDòng 2\nDòng 3')]
    report = audit_summary(cues, max_cps=10)
    assert report['cue_count'] == 3
    assert any('trùng' in item[2] for item in report['issues'])
    assert any('3 dòng' in item[2] for item in report['issues'])
    assert any('Tốc độ' in item[2] for item in report['issues'])


def test_srt_roundtrip_and_no_mutation(tmp_path):
    cues = parse_srt('1\n00:00:01,000 --> 00:00:02,000\nXin chào\n')
    before = [(c.start_ms, c.end_ms, c.text) for c in cues]
    assert audit_summary(cues)['error_count'] == 0
    path = write_srt(cues, tmp_path / 'sample.srt')
    assert parse_srt(path.read_text(encoding='utf-8-sig'))[0].text == 'Xin chào'
    assert before == [(c.start_ms, c.end_ms, c.text) for c in cues]


def test_threshold_validation():
    import pytest
    with pytest.raises(ValueError):
        audit_cues([], max_cps=0)
