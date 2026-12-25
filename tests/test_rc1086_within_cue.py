from vnvoice.video_tools import Cue
from vnvoice.multi_evidence_recognition import acoustic_cue_priorities
from vnvoice.subtitle_deep_review import plan_evidence_review

def fixture():
    cues=[Cue(i*4000,i*4000+3000,'这是一个正常的完整句子') for i in range(8)]
    cues[-1].text='你好'
    return cues,[(c.start_ms,c.end_ms) for c in cues]

def test_relative_sparse_cue():
    cues,spans=fixture()
    assert set(acoustic_cue_priorities(cues,spans,32000,'zh'))=={7}
    p=plan_evidence_review(cues,spans,32000,(),(),{'mode':'adaptive'},'zh')
    assert 'within_cue_sparse_relative' in p['reasons'][7]
    assert p['decode_seconds']<=120

def test_partial_map_not_used():
    cues,spans=fixture()
    p=plan_evidence_review(cues,spans,32000,(),(),{'mode':'gap_scan'},'zh')
    assert 'within_cue_sparse_relative' not in p['reasons'][7]

def test_invalid_and_small_maps():
    cues,spans=fixture()
    for bad in (None,[],list(reversed(spans)),[(0,33000)]):
        assert acoustic_cue_priorities(cues,bad,32000)=={}
    assert acoustic_cue_priorities(cues[:4],spans,32000)=={}

def test_protected_and_checked():
    cues,spans=fixture()
    for locked,checked in (({7},()),((),{7})):
        p=plan_evidence_review(cues,spans,32000,locked,checked,{'mode':'adaptive'},'zh')
        assert 7 not in {i for i,_,_ in p['regions']}

def test_mixed_scripts_not_compared():
    cues=[Cue(i*4000,i*4000+3000,'This is a long normal sentence') for i in range(7)]
    cues.append(Cue(28000,31000,'你好世界'))
    spans=[(c.start_ms,c.end_ms) for c in cues]
    assert acoustic_cue_priorities(cues,spans,32000)=={}

def test_invalid_full_map_not_used_for_sparse_score():
    cues=[Cue(0,3000,'a')]
    p=plan_evidence_review(cues,[(0,4000)],3000,(),(),{'mode':'adaptive'},'en')
    assert 'speech_text_sparse' not in p['reasons'][0]


def test_malformed_acoustic_evidence_is_not_used():
    cues, spans = fixture()
    for bad in ([None], [(0,)], [(0, '3000')], [(False, 3000)], [(0, float('nan'))]):
        assert acoustic_cue_priorities(cues,bad,32000)=={}
        plan=plan_evidence_review(cues,bad,32000,(),(),{'mode':'adaptive'},'zh')
        assert 'within_cue_sparse_relative' not in plan['reasons'][7]


# The source-only unittest gate also executes these existing plain tests.
# pytest continues collecting the original functions, not duplicate cases.
def load_tests(loader, tests, pattern):
    import unittest
    for name, function in sorted(globals().items()):
        if name.startswith('test_') and callable(function):
            tests.addTest(unittest.FunctionTestCase(function))
    return tests
