import wave
from unittest.mock import Mock
import numpy as np
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from test_rc356_deep_recall import Model,row
from test_rc659_strategy_dashboard import source

OPTS={'beam_size':3,'patience':1}

def run(path,model,regions,budget,cp=None):
    with wave.open(str(path),'rb') as f:
        return recover_residual(model,f,regions,[],'zh',OPTS,mode='deep',budget=budget,checkpoint=cp)

def test_progress_and_cache_only_gain(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[],[row(.6,1.1,'raw')]]),[(1000,1500)],DecodeBudget(2,10),cp)
    assert first.deep_report['primary_remaining_ms']==500
    assert first.deep_report['raw_improvement_ms']==500
    assert first.deep_report['raw_cache_first_ms']==0
    m=Model([]); replay=run(p,m,[(1000,1500)],DecodeBudget(0,0),cp)
    assert replay==first and not m.calls
    assert replay.deep_report['raw_cache_first_ms']==500
    assert replay.deep_report['raw_improvement_ms']==500
    assert not replay.deep_report['raw_ranked']

def test_rank_only_competing_retries(tmp_path,monkeypatch):
    p=source(tmp_path/'a.wav')
    import vnvoice.recovery_policy as policy
    rank=Mock(side_effect=lambda groups,*args: list(reversed(groups)))
    monkeypatch.setattr(policy,'rank_evidence_groups',rank)
    regions=[(1000,1500),(5000,5500)]
    m=Model([[],[],[row(.6,1.1,'last')]])
    out=run(p,m,regions,DecodeBudget(3,20))
    assert len(m.calls)==3 and out.deep_report['raw_retry_calls']==1
    assert out.deep_report['raw_ranked_groups']==2
    assert out[0].start_ms==5000
    assert out.deep_report['raw_improvement_ms']==500
    rank.assert_called_once()
    rank.reset_mock()
    out=run(p,Model([[],[],[],[]]),regions,DecodeBudget(4,20))
    assert not out.deep_report['raw_ranked']
    rank.assert_not_called()


def test_coverage_not_equal_to_disappearing_short_gap(tmp_path):
    p=source(tmp_path/'a.wav')
    out=run(p,Model([[row(.6,1.05,'primary')]]),[(1000,1500)],DecodeBudget(1,10))
    assert out.deep_report['initial_uncovered_ms']==500
    assert out.deep_report['primary_remaining_ms']==0
    assert out.deep_report['primary_uncovered_ms']==50
    assert out.deep_report['coverage_gain_ms']==450
    assert out.deep_report['raw_coverage_gain_ms']==0
