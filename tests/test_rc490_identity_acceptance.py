import copy
import pytest
from test_rc482_acoustic_fusion import fixture
from vnvoice.speaker_acoustic_fusion import propose
from vnvoice.speaker_identity_audit import evaluate


def data():
    report,review,anchors,read,extract=fixture()
    for r in report['rows']: r['label']='B'
    output=propose(report,review,anchors,read,extract)
    export=dict(schema=2,source=['fixture'],rows=report['rows'],review=output)
    reference=dict(source=['fixture'],rows=[dict(r,expected='A' if r['row']==5 else 'B') for r in report['rows']])
    return reference,export


def test_full_scope():
    r,e=data(); a=evaluate(r,e)
    assert a['baseline_accuracy']==.8 and a['proposed_accuracy']==1 and a['net_correct']==1 and a['untargeted']==4


def test_regression():
    r,e=data();r['rows'][-1]['expected']='B';a=evaluate(r,e)
    assert a['regressions']==1 and a['net_correct']==-1


@pytest.mark.parametrize('fault',['source','text','missing','label','lock'])
def test_reject(fault):
    r,e=data()
    if fault=='source':r['source']=['other']
    if fault=='text':r['rows'][-1]['text']='changed'
    if fault=='missing':r['rows'].pop()
    if fault=='label':e['review']['target_source'][0]['label']='other'
    if fault=='lock':e['rows'][-1]['locked']=True
    with pytest.raises(ValueError):evaluate(r,e)


def test_conflict_gate():
    f=fixture();out=propose(*f[:4],lambda x:[1,0]);assert out['results'][0]['reason']=='cross_profile_conflict' and out['calls']==4
