import wave
import numpy as np
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from test_rc356_deep_recall import Model,row
from test_rc814_acoustic_recovery import signal


def run(path, model, budget, checkpoint=None):
    with wave.open(str(path),'rb') as f:
        return recover_residual(model,f,[(1000,2000),(2400,2900)],[], 'zh', {'beam_size':3,'patience':1},mode='deep',budget=budget,checkpoint=checkpoint)


def test_mixed_residual_rejects_silent_tail(tmp_path):
    p=signal(tmp_path/'a.wav')
    m=Model([[row(.6,1.,'keep')],[row(1.1,1.6,'false'),row(2.,2.5,'real')]])
    out=run(p,m,DecodeBudget(2,10))
    assert [c.text for c in out]==['keep','real']
    assert out.deep_report['raw_retry_silent_ms']==600
    assert out.deep_report['remaining_ms']==600
    assert len(m.calls)==2


def test_mixed_residual_cache_rechecks_silence(tmp_path):
    p=signal(tmp_path/'a.wav'); cp=tmp_path/'cache'
    out=run(p,Model([[row(.6,1.,'keep')],[row(1.1,1.6,'false'),row(2.,2.5,'real')]]),DecodeBudget(2,10),cp)
    m=Model([]); replay=run(p,m,DecodeBudget(0,0),cp)
    assert replay==out and not m.calls
    assert replay.deep_report['raw_retry_hits']==1
    assert replay.deep_report['raw_retry_silent_ms']==600


def test_one_nonzero_sample_keeps_residual(tmp_path):
    p=signal(tmp_path/'a.wav',True)
    out=run(p,Model([[row(.6,1.,'keep')],[row(1.1,1.6,'tail'),row(2.,2.5,'real')]]),DecodeBudget(2,10))
    assert [c.text for c in out]==['keep','tail','real']
    assert out.deep_report['raw_retry_silent']==0
