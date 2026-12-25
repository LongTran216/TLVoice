import pytest
from vnvoice.subtitle_quality_gate import evaluate
from vnvoice.subtitle_quality import audit_summary
from vnvoice.video_tools import Cue


def gate(**changes):
    args = dict(status={'gaps': [], 'total_ms': 2000, 'missing_ms': 0},
                plan={}, evidence={0: 'match', 1: 'match'},
                audit={'cue_count': 2, 'error_count': 0, 'warning_count': 0},
                timing={'unchanged': 2}, hints=[], word_report={'total': 3},
                matched_cues=2, total=2)
    args.update(changes)
    return evaluate(**args)


def test_complete_snapshot_is_technical_only():
    result = gate()
    assert result['ready'] and 'nghe đối chiếu' in result['message']


@pytest.mark.parametrize('changes', [
    {'evidence': {0:'match', 2:'match'}},
    {'evidence': {-1:'match', 1:'match'}},
    {'evidence': {0:'match', 1:'match', 2:'unknown'}},
    {'evidence': {False:'match', True:'match'}},
    {'timing': {'unchanged': 1}},
    {'timing': {'unchanged': 3}},
    {'timing': {'exact': 2}},
    {'word_report': {'total': 1}},
    {'matched_cues': 2.0},
    {'word_report': {'total': 3.0}},
    {'audit': {'cue_count': 1}},
    {'status': {'gaps': [], 'total_ms': 2000, 'missing_ms': 100}},
    {'status': {'gaps': [], 'total_ms': -1}},
    {'plan': {'regions': [(0, 0, 1000)]}},
])
def test_incomplete_or_inconsistent_evidence_cannot_pass(changes):
    result = gate(**changes)
    assert not result['ready'] and result['issues']


def test_end_at_source_boundary_is_valid():
    assert audit_summary([Cue(0, 1000, 'xin chào')], duration_ms=1000)['error_count'] == 0


@pytest.mark.parametrize('duration', [999, 0, -1])
def test_cue_beyond_source_or_unknown_duration_is_error(duration):
    audit = audit_summary([Cue(0, 1000, 'xin chào')], duration_ms=duration)
    assert audit['error_count'] == 1
    assert not gate(audit=audit)['ready']
