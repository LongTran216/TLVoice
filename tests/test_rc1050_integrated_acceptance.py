"""Collection evidence must match the planned files and all test phases."""
import json
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import os

import pytest
from test_rc177_production_acceptance import acceptance
from scripts import production_regression as worker

FILES = ['tests/test_a.py', 'tests/test_b.py']


def evidence():
    return dict(schema=1, files=FILES, collected={FILES[0]:2,FILES[1]:1},
                passed={FILES[0]:2,FILES[1]:1}, collection_finished=True,
                deselected=0, collection_errors=0, anomalies=0, exit_code=0)


def junit_row():
    return dict(status='passed', junit_counts=dict(tests=3, failures=0, errors=0, skipped=0))


@pytest.mark.parametrize('patch', [
    None, {'files':FILES[:1]}, {'schema':True}, {'collected':{FILES[0]:3},'passed':{FILES[0]:3}},
    {'passed':{FILES[0]:2}}, {'deselected':1}, {'collection_errors':1}, {'anomalies':1},
    {'collection_finished':False}, {'exit_code':1}, {'collected':{FILES[0]:True,FILES[1]:2}},
    {'passed':{FILES[0]:3,FILES[1]:1}}, {'collected':{FILES[0]:2,FILES[1]:1,'tests/test_c.py':1}},
    {'collected':[]}, {'deselected':False},
])
def test_reject_incomplete_execution(tmp_path,patch):
    p=tmp_path/'execution.json'
    if patch is not None:
        p.write_text(json.dumps(evidence()|patch))
    row=acceptance.verify_regression_evidence(junit_row(),p,FILES)
    assert row['status']=='incomplete' and 'execution_error' in row


def test_complete_execution_and_wrong_junit(tmp_path):
    p=tmp_path/'execution.json';p.write_text(json.dumps(evidence()))
    row=acceptance.verify_regression_evidence(junit_row(),p,FILES)
    assert row['status']=='passed' and row['execution_evidence']['passed_files']==2
    row=acceptance.verify_regression_evidence(junit_row()|{'junit_counts':dict(tests=2,failures=0,errors=0,skipped=0)},p,FILES)
    assert row['status']=='incomplete'
    row=acceptance.verify_regression_evidence({'status':'timeout'},p,FILES)
    assert row['status']=='timeout'


def test_stale_evidence_cleared(tmp_path):
    row=acceptance.verify_regression_evidence(junit_row()|{'execution_evidence':{},'execution_error':'old'},tmp_path/'missing',FILES)
    assert 'execution_evidence' not in row and row['status']=='incomplete'


@pytest.mark.parametrize('scenario', ['complete','missing_teardown','duplicate_phase','deselection','duplicate_node','xfail','collect_error'])
def test_plugin_tracks_individual_phases(tmp_path,scenario):
    probe=worker.RegressionEvidence(tmp_path,FILES)
    items=[SimpleNamespace(nodeid=f'{f}::test_one',path=tmp_path/f) for f in FILES]
    if scenario=='duplicate_node':items.append(items[0])
    probe.pytest_collection_finish(SimpleNamespace(items=items))
    for item in items[:2]:
        for phase in ('setup','call','teardown'):
            if scenario=='missing_teardown' and phase=='teardown':continue
            report=SimpleNamespace(nodeid=item.nodeid,when=phase,outcome='passed')
            if scenario=='xfail' and phase=='call':report.wasxfail='expected'
            probe.pytest_runtest_logreport(report)
            if scenario=='duplicate_phase' and phase=='call':probe.pytest_runtest_logreport(report)
    if scenario=='deselection':probe.pytest_deselected([items[0]])
    if scenario=='collect_error':probe.pytest_collectreport(SimpleNamespace(failed=True,skipped=False))
    p=tmp_path/'execution.json';p.write_text(json.dumps(probe.report(0)))
    row=junit_row();row['junit_counts']['tests']=2
    assert acceptance.verify_regression_evidence(row,p,FILES)['status']==('passed' if scenario=='complete' else 'incomplete')


@pytest.mark.parametrize('relative',['src/example.yaml','assets/data.bin','examples/sample.json','pytest.ini','requirements-dev.txt'])
def test_fingerprint_covers_non_whitelisted_inputs(tmp_path,relative):
    f=tmp_path/relative;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b'old')
    old=acceptance.source_fingerprint(tmp_path);f.write_bytes(b'new')
    assert acceptance.source_fingerprint(tmp_path)!=old


def test_nested_outcome_rejected(tmp_path):
    p=tmp_path/'junit.xml';p.write_text('<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase><wrapper><failure/></wrapper></testcase></testsuite>')
    assert acceptance.verify_junit({'status':'passed'},p)['status']=='incomplete'


@pytest.mark.parametrize('scenario',['complete','skip_file','deselect','teardown_failure'])
def test_real_pytest_worker(tmp_path,scenario):
    # Real pytest subprocess in an isolated tiny project, without model/UI dependencies.
    tests=tmp_path/'tests';tests.mkdir();(tmp_path/'pyproject.toml').write_text('[tool.pytest.ini_options]\n')
    (tests/'test_a.py').write_text('def test_a(): assert True\n')
    source='def test_b(): assert True\n'
    if scenario=='skip_file':source='import pytest\npytest.skip("missing dependency", allow_module_level=True)\n'+source
    if scenario=='teardown_failure':source='import pytest\n@pytest.fixture\ndef f():\n yield\n assert False\ndef test_b(f): pass\n'
    (tests/'test_b.py').write_text(source)
    if scenario=='deselect':(tests/'conftest.py').write_text('def pytest_collection_modifyitems(config, items):\n removed = items.pop()\n config.hook.pytest_deselected(items=[removed])\n')
    plan=tmp_path/'plan.json';plan.write_text(json.dumps(FILES));junit=tmp_path/'junit.xml';output=tmp_path/'execution.json'
    script=f'import sys; from pathlib import Path; from scripts import production_regression as w; w.ROOT=Path({str(tmp_path)!r}); raise SystemExit(w.main(sys.argv[1:]))'
    root=Path(__file__).resolve().parents[1]
    env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(root),str(root/'src')]),PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    env.pop('PYTEST_ADDOPTS',None);env.pop('PYTHONOPTIMIZE',None)
    proc=subprocess.run([sys.executable,'-c',script,'--plan',str(plan),'--junit',str(junit),'--evidence',str(output)],cwd=tmp_path,env=env,capture_output=True,text=True,timeout=20)
    assert output.exists(),proc.stdout+proc.stderr
    row=acceptance.verify_junit({'status':'passed' if proc.returncode==0 else 'failed'},junit)
    row=acceptance.verify_regression_evidence(row,output,FILES)
    assert (row['status']=='passed')==(scenario=='complete')
    assert row['execution_evidence']['planned_files']==2
    if scenario=='skip_file':assert row['execution_evidence']['missing_files']==[FILES[1]]
