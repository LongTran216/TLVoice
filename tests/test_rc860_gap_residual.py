from test_rc859_recovery_overlap import pcm, row, Model
from vnvoice.asr_recovery import recover_gaps
import pytest


def test_partial_gate_only_decodes_uncovered_tail(pcm):
    m=Model(lambda n:[row(0,n/16000)])
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},gate=lambda x:[(0,48000),(32000,80000)],fraction=1)
    assert m.lengths==[48000,48000,32000,32000]
    assert [(r.start,r.end) for r in out]==[(0,3),(3,5)]


def test_middle_coverage_splits_into_two_fragments(pcm):
    m=Model(lambda n:[row(0,n/16000)])
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},gate=lambda x:[(32000,80000),(0,112000)],fraction=1)
    # 3 + 2 seconds, twice each; final fragment is beyond budget.
    assert m.lengths==[48000,48000,32000,32000]
    assert [(r.start,r.end) for r in out]==[(0,2),(2,5)]


def test_both_fragments_with_budget(pcm):
    m=Model(lambda n:[row(0,n/16000)])
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},gate=lambda x:[(32000,80000),(0,112000)],fraction=2)
    assert m.lengths==[48000,48000,32000,32000,32000,32000]
    assert [(r.start,r.end) for r in out]==[(0,2),(2,5),(5,7)]


def test_candidate_limit_applies_to_fragments(pcm):
    m=Model(lambda n:[row(0,n/16000)])
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},gate=lambda x:[(32000,80000),(0,112000)],fraction=2,max_candidates=2)
    assert len(out)==2 and m.calls==4
