import pytest
from test_rc177_production_acceptance import acceptance

GOOD = '<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="ok"/></testsuite>'
BAD = '<testsuite tests="1" failures="1" errors="0" skipped="0"><testcase name="bad"><failure/></testcase></testsuite>'

@pytest.mark.parametrize('xml', [
    GOOD.replace('</testsuite>', BAD + '</testsuite>'),
    '<testsuites>' + GOOD + '<wrapper>' + BAD + '</wrapper></testsuites>',
    '<testsuites>' + GOOD + '<testcase><failure/></testcase></testsuites>',
    '<testsuites tests="2">' + GOOD + '</testsuites>',
    '<testsuites failures="1">' + GOOD + '</testsuites>',
])
def test_reject_hidden_or_inconsistent_evidence(tmp_path, xml):
    p = tmp_path / 'result.xml'
    p.write_text(xml)
    result = acceptance.verify_junit({'status':'passed'}, p)
    assert result['status'] == 'incomplete'
    assert 'junit_counts' not in result


def test_valid_flat_aggregate(tmp_path):
    p = tmp_path / 'result.xml'
    p.write_text('<testsuites tests="1" failures="0">' + GOOD + '</testsuites>')
    assert acceptance.verify_junit({'status':'passed'}, p)['status'] == 'passed'
