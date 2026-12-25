from vnvoice.adaptive_asr import policy, suspicious
from types import SimpleNamespace
import pytest
@pytest.mark.parametrize('model',['tiny','base','small','medium','large-v3-turbo','large-v3'])
def test_policy(model):
    assert policy('adaptive', model)['beam_size'] in (3,4)
    assert policy('manual',model,9)['beam_size']==9
    assert policy('precise',model)['patience']>1

def test_suspicion():
    assert suspicious(SimpleNamespace(avg_logprob=-1.5))
    assert not suspicious(SimpleNamespace(avg_logprob=-.2,compression_ratio=1.2))
