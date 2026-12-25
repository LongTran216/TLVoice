from test_rc177_production_acceptance import acceptance


def test_offsetting_suite_errors_are_rejected(tmp_path):
    p = tmp_path / 'report.xml'
    p.write_text('<testsuites><testsuite tests="2" failures="0" errors="0" skipped="0"><testcase/></testsuite><testsuite tests="0" failures="0" errors="0" skipped="0"><testcase/></testsuite></testsuites>')
    result = acceptance.verify_junit({'status':'passed'}, p)
    assert result['status'] == 'incomplete'
    assert 'junit_counts' not in result


def test_wrong_root_rejected(tmp_path):
    p = tmp_path / 'report.xml'
    p.write_text('<unrelated><testsuite tests="1" failures="0" errors="0" skipped="0"><testcase/></testsuite></unrelated>')
    assert acceptance.verify_junit({'status':'passed'}, p)['status'] == 'incomplete'


def test_stale_evidence_removed(tmp_path):
    result = acceptance.verify_junit({'status':'passed', 'junit_counts': {'tests':1}, 'junit':'old.xml'}, tmp_path/'missing.xml')
    assert result['status'] == 'incomplete'
    assert 'junit_counts' not in result and 'junit' not in result


def test_valid_multiple_suites(tmp_path):
    p = tmp_path / 'report.xml'
    p.write_text('<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0"><testcase/></testsuite><testsuite tests="1" failures="0" errors="0" skipped="1"><testcase><skipped/></testcase></testsuite></testsuites>')
    result = acceptance.verify_junit({'status':'passed'}, p)
    assert result['status'] == 'incomplete'
    assert result['junit_counts'] == {'tests':2,'failures':0,'errors':0,'skipped':1}
