import pytest
from vnvoice.acceptance_metrics import score

def test_metrics():
    ref=dict(start_ms=100,end_ms=1000,text='abc',speaker='A')
    pred=dict(start_ms=200,end_ms=950,text='abd',speaker='B')
    out=score([dict(reference=ref,prediction=pred)])
    assert out['normalized_cer']==pytest.approx(1/3)
    assert out['median_start_error_ms']==100
    assert out['median_end_error_ms']==50
    assert out['speaker_label_accuracy']==0

def test_empty():
    with pytest.raises(ValueError): score([])
