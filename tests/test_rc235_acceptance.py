import copy
import math
import pytest
from test_rc153_acceptance_suite import fake_report
from test_rc177_production_acceptance import acceptance
from vnvoice.recognition_acceptance import compare_runs
from vnvoice.acceptance_metrics import score
from vnvoice.quality_acceptance import evaluate

@pytest.mark.parametrize('field,value',[('elapsed_seconds',0),('elapsed_seconds',-1),('rtf',float('nan')),('rtf',float('inf')),('rtf',True),('sampled_peak_tree_rss_mib',-100)])
def test_invalid_telemetry(field,value):
    a=fake_report(10); b=copy.deepcopy(a); b['telemetry'][field]=value
    with pytest.raises(ValueError,match='Benchmark không hợp lệ'): compare_runs(a,b)

@pytest.mark.parametrize('value',[-1,float('nan'),float('inf'),True])
def test_invalid_cer(value):
    a=fake_report(10); b=copy.deepcopy(a); b['metrics']['cer']=value
    with pytest.raises(ValueError): compare_runs(a,b)

def test_cer_can_exceed_one():
    assert compare_runs(fake_report(10,2),fake_report(9,1.5))['quality_gate']=='passed'

@pytest.mark.parametrize('value',[float('inf'),float('nan'),True])
def test_invalid_timecode(value):
    row={'reference':{'start_ms':0,'end_ms':value,'text':'a'},'prediction':{'start_ms':0,'end_ms':10,'text':'a'}}
    for scorer in (score,evaluate):
        with pytest.raises(ValueError): scorer([row])

def test_shard_partition(tmp_path):
    folder=tmp_path/'tests'; folder.mkdir()
    for i in range(5): (folder/f'test_{i}.py').touch()
    (folder/'conftest.py').touch()
    groups=acceptance.regression_groups(tmp_path,2)
    assert [len(g) for g in groups]==[2,2,1]
    assert [p.name for g in groups for p in g]==[f'test_{i}.py' for i in range(5)]

def test_exact_distance_randomized():
    import random
    from vnvoice.acceptance_metrics import distance
    rng=random.Random(235)
    def reference(a,b):
        row=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            new=[i]
            for j,y in enumerate(b,1): new.append(min(new[-1]+1,row[j]+1,row[j-1]+(x!=y)))
            row=new
        return row[-1]
    for _ in range(500):
        a=''.join(rng.choices('a中ệ🙂',k=rng.randrange(50)))
        b=''.join(rng.choices('a中ệ🙂',k=rng.randrange(50)))
        assert distance(a,b)==reference(a,b)
        assert distance('đầu'+a+'cuối','đầu'+b+'cuối')==reference(a,b)

def test_sharded_report_preserves_failure(tmp_path, monkeypatch):
    import json
    from pathlib import Path
    calls=[]
    def probe(name, command, env, timeout, folder):
        calls.append((name,env.get('VNVOICE_DATA_DIR')))
        if name.startswith('regression_') and name != 'regression_002':
            (folder/(name+'.xml')).write_text('<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="ok"/></testsuite>')
            files=json.loads((folder/(name+'.plan.json')).read_text())
            (folder/(name+'.execution.json')).write_text(json.dumps(dict(schema=1,files=files,collected={files[0]:1},passed={files[0]:1},collection_finished=True,deselected=0,collection_errors=0,anomalies=0,exit_code=0)))
        return {'name':name,'status':'timeout' if name=='regression_002' else 'passed','seconds':0.1}
    monkeypatch.setattr(acceptance,'run_probe',probe)
    monkeypatch.setattr(acceptance,'regression_groups',lambda root,size:[[root/'tests/test_a.py'],[root/'tests/test_b.py'],[root/'tests/test_c.py']])
    output=tmp_path/'out'
    assert acceptance.main(['--output',str(output),'--tests','--test-shard-size','1'])==2
    data=json.loads((output/'acceptance.json').read_text())
    regression=next(r for r in data['probes'] if r['name']=='regression')
    assert regression['status']=='incomplete'
    assert [s['status'] for s in regression['shards']]==['passed','timeout','passed']
    assert len({v for n,v in calls if n.startswith('regression_')})==3
