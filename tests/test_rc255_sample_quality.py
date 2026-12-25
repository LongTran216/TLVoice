import numpy as np
from vnvoice.voice_sample_quality import sample_quality, select_context_samples


def test_prefers_active_samples_over_quiet_prefix():
    x=np.concatenate([np.full(16000,.004),np.full(48000,.04)]).astype('f')
    parts=select_context_samples(x,[(0,len(x))])
    assert len(parts)==2
    assert all(np.quantile(p,.2)>.03 for p in parts)
    assert not np.shares_memory(*parts)


def test_no_joining_short_spans():
    x=np.full(64000,.04,dtype='f')
    assert not select_context_samples(x,[(0,10000),(20000,30000)])


def test_reject_invalid_and_clipped():
    for x in (np.ones(16000),np.zeros(16000),np.full(16000,np.nan)):
        assert sample_quality(x) is None


def test_two_disjoint_spans():
    x=np.full(64000,.04,dtype='f')
    parts=select_context_samples(x,[(0,16000),(32000,48000)])
    assert len(parts)==2 and not np.shares_memory(*parts)
