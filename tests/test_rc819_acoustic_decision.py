from vnvoice.video_tools import Cue
from vnvoice.cue_review_context import context_windows
from vnvoice.subtitle_deep_review import plan_review
from vnvoice.subtitle_acceptance import update_evidence,current_evidence
import itertools


def test_permutations_keep_context_and_evidence():
    cues=[Cue(1000,2000,'a'),Cue(2300,3000,'b'),Cue(4000,5000,'c')]
    baseline=context_windows(cues,[(i,c.start_ms,c.end_ms) for i,c in enumerate(cues)])
    ledger=update_evidence(None,'source',cues,{0:'match',1:'addition',2:'unknown'})
    for perm in itertools.permutations(range(3)):
        rows=[cues[i] for i in perm]
        assert context_windows(rows,[(i,c.start_ms,c.end_ms) for i,c in enumerate(rows)])=={i:baseline[j] for i,j in enumerate(perm)}
        assert current_evidence(ledger,'source',rows)=={i:['match','addition','unknown'][j] for i,j in enumerate(perm)}


def test_budget_includes_context():
    cues=[Cue(1000,2000,'a'),Cue(4000,5000,'b')]
    plan=plan_review(cues,[],6000,budget_ms=2000)
    assert len(plan['regions'])==1
    assert plan['seconds']==1 and plan['decode_seconds']==1.7
    assert plan['remaining']==1


def test_budget_conservative_at_source_end():
    cues=[Cue(0,1000,'a')]
    assert not plan_review(cues,[],1000,budget_ms=1000)['regions']
    plan=plan_review(cues,[],1000,budget_ms=1350)
    assert plan['regions']==[(0,0,1000)] and plan['decode_seconds']==1.35


def test_unordered_overlapping_barriers():
    cues=[Cue(3000,4000,'a'),Cue(0,5000,'b'),Cue(1000,2000,'c')]
    assert context_windows(cues,[(0,3000,4000)])=={0:(3000,4350)}
    assert not plan_review(cues,[],6000)['regions']
