from test_rc177_production_acceptance import acceptance


def test_failed_probe_keeps_valid_counts(tmp_path):
    p = tmp_path / 'failure.xml'
    p.write_text('<testsuite tests="3" failures="1" errors="0" skipped="1"><testcase name="pass"/><testcase name="fail"><failure/></testcase><testcase name="skip"><skipped/></testcase></testsuite>')
    result = acceptance.verify_junit({'status':'failed','exit_code':1}, p)
    assert result['status'] == 'failed'
    assert result['junit_counts']['failures'] == 1
    summary = acceptance.regression_summary([result, {'status':'timeout'}, {'status':'not_run'}])
    assert summary['reported_passed'] == 1
    assert summary['shards_with_evidence'] == 1
    assert summary['shards'] == 3
    assert not summary['all_shards_passed']


def test_timeout_without_evidence(tmp_path):
    result = acceptance.verify_junit({'status':'timeout'}, tmp_path/'absent.xml')
    assert result['status'] == 'timeout'
    assert 'evidence_error' in result and 'junit_counts' not in result


def test_complete_summary():
    shard = {'status':'passed','junit_counts':{'tests':2,'failures':0,'errors':0,'skipped':0}}
    assert acceptance.regression_summary([shard,shard])['reported_passed'] == 4
    assert not acceptance.regression_summary([shard])['all_shards_passed']
    shard['execution_evidence'] = {'planned_files':1,'collected_files':1,'passed_files':1}
    assert acceptance.regression_summary([shard])['all_shards_passed']
    assert not acceptance.regression_summary([{'status':'passed'}])['all_shards_passed']
    assert not acceptance.regression_summary([])['all_shards_passed']
