from itertools import permutations
import pytest
from vnvoice.speaker_quality import assess_cues, combined_label, SpeakerTurnIndex
from vnvoice.speaker_diarization import SpeakerTurn, assign_speakers
from vnvoice.video_tools import Cue


def assessment(turns):
    return assess_cues([Cue(0, 1000, 'test')], turns)[0]


def test_duplicate_high_score_does_not_overrule_weak_annotation():
    weak = SpeakerTurn(0, 1000, 'A', .2)
    strong = SpeakerTurn(0, 1000, 'A', .99)
    base = assessment([weak, strong])
    duplicate = assessment([weak] + [strong]*8)
    assert base == duplicate
    assert duplicate.score == .2 and duplicate.ambiguous
    assert combined_label(duplicate, 'Nam', .99)[1] == 0


def test_partially_overlapping_scores_use_lowest_only_on_overlap():
    a = assessment([SpeakerTurn(0, 1000, 'A', .9), SpeakerTurn(250, 750, 'A', .3)])
    assert a.score == .6 and not a.ambiguous and not a.overlap


def test_nested_scores_and_input_order():
    turns = [SpeakerTurn(0, 1000, 'A', .9), SpeakerTurn(200, 800, 'A', .5), SpeakerTurn(400, 600, 'A', .1)]
    for order in permutations(turns):
        assert assessment(order).score == .58


def test_disjoint_scored_intervals_preserve_weighted_result():
    assert assessment([SpeakerTurn(0, 250, 'A', .4), SpeakerTurn(250, 1000, 'A', .8)]).score == .7


def test_unscored_turns_preserve_coverage_semantics():
    assert assessment([SpeakerTurn(0, 1000, 'A')]).score == 1
    assert assessment([SpeakerTurn(0, 1000, 'A'), SpeakerTurn(0, 250, 'A', .8)]).score == .8


@pytest.mark.parametrize('value', [float('nan'), float('inf'), -0.1, 1.01, '0.95', True, object()])
def test_invalid_explicit_support_cannot_become_full_support(value):
    a = assessment([SpeakerTurn(0, 1000, 'A', value)])
    assert a.ambiguous and a.score == 0


@pytest.mark.parametrize('label', [None, '', ' UNKNOWN ', 'Chưa xác định', 'Chưa rõ · Chưa xác định'])
def test_unknown_identity_not_assigned(label):
    turns = [SpeakerTurn(0, 1000, label)]
    a = assessment(turns)
    assert a.speaker == 'Chưa rõ' and a.ambiguous
    assert assign_speakers([Cue(0, 1000, 'test')], turns) == ['Chưa rõ']


def test_distinct_speakers_overlap_still_protected():
    turns = SpeakerTurnIndex([SpeakerTurn(0, 1000, 'A', .95), SpeakerTurn(400, 600, 'B', .9)])
    a = assessment(turns)
    assert a.overlap and combined_label(a, 'Nam', .99)[1] == 0
