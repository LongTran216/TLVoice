import copy
import pytest
from test_rc490_identity_acceptance import data
from vnvoice.speaker_identity_audit import evaluate

def snapshot(e):
    return dict(schema=1,source=e['source'],rows=copy.deepcopy(e['rows']))

def test_actual_vs_hypothetical():
    r,e=data(); a=snapshot(e)
    assert evaluate(r,e)['proposed_accuracy']==1
    assert evaluate(r,e,a)['applied_accuracy']==.8
    a['rows'][-1]['label']='A'
    out=evaluate(r,e,a)
    assert out['applied_accuracy']==1 and out['net_correct']==1
    assert out['duration_strata']['one_to_three_seconds']['final_correct']==5
    assert 'proposed_accuracy' not in out

@pytest.mark.parametrize('fault',['source','schema','missing','text','locked','unrelated','wrong_identity','duplicate'])
def test_invalid_actual(fault):
    r,e=data(); a=snapshot(e)
    if fault=='source': a['source']=['other']
    if fault=='schema': a['schema']=2
    if fault=='missing': a['rows'].pop()
    if fault=='text': a['rows'][0]['text']='changed'
    if fault=='locked': a['rows'][0]['locked']=True
    if fault=='unrelated': a['rows'][0]['label']='A'
    if fault=='wrong_identity': a['rows'][-1]['label']='C'
    if fault=='duplicate': a['rows'].append(a['rows'][0])
    with pytest.raises(ValueError): evaluate(r,e,a)
