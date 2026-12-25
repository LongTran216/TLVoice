import copy
import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_benchmark import compare
from vnvoice.recognition_acceptance import compare_runs
from test_rc153_acceptance_suite import fake_report
from test_rc735_benchmark_gate import fixture
from vnvoice.benchmark_gate import production_gate


def reports():
    ref=[Cue(0,1000,'hello'),Cue(2000,3000,'world')]
    a=fake_report(10); b=fake_report(5)
    a['metrics']=compare(ref,[Cue(200,1000,'hello')])
    b['metrics']=compare(ref,[Cue(2000,3000,'world')])
    return a,b


def test_different_subset_not_comparable():
    a,b=reports()
    assert a['metrics']['boundaries']['matched']==b['metrics']['boundaries']['matched']==1
    r=compare_runs(a,b)
    assert r['checks']['onset_p95_not_worse'] is None
    assert r['checks']['boundary_subset_comparable'] is None
    assert r['quality_gate']!='passed'


def test_same_subset():
    a,_=reports(); b=copy.deepcopy(a)
    assert compare_runs(a,b)['checks']['boundary_subset_comparable'] is True


def test_legacy_mixed():
    a,_=reports();b=copy.deepcopy(a)
    del b['metrics']['boundaries']['matched_reference_ids']
    assert compare_runs(a,b)['quality_gate']=='inconclusive'


def test_invalid_ids():
    a,_=reports();b=copy.deepcopy(a)
    b['metrics']['boundaries']['matched_reference_ids']=['bad']
    with pytest.raises(ValueError,match='matched_reference_ids'): compare_runs(a,b)


def test_production_legacy():
    a,b,c,d=fixture(); del b['0',1]['metrics']['boundaries']['matched_reference_ids']
    assert production_gate(a,b,c,d)['status']=='inconclusive'


def test_order_stable():
    r=[Cue(0,1000,'hello'),Cue(2000,3000,'world')]
    assert compare(r,r)['boundaries']['matched_reference_ids']==compare(r[::-1],r[::-1])['boundaries']['matched_reference_ids']
