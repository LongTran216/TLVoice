from test_rc177_production_acceptance import acceptance


def test_release_fingerprint_covers_gui_assets(tmp_path):
    for rel in ('src/vnvoice/assets/checkbox.svg', 'assets/icon.png', 'tests/fixture.wav', 'portable_build/launcher.vbs'):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b'original')
        before = acceptance.source_fingerprint(tmp_path)
        p.write_bytes(b'modified')
        assert acceptance.source_fingerprint(tmp_path) != before


def test_fingerprint_ignores_runtime_artifacts(tmp_path):
    before = acceptance.source_fingerprint(tmp_path)
    for rel in ('src/.vnvoice-source-release', 'reports/result.json', 'src/__pycache__/fake.py', 'tests/.pytest_cache/result.json'):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b'generated')
    assert acceptance.source_fingerprint(tmp_path) == before


def test_conflicting_junit_outcomes_rejected(tmp_path):
    p = tmp_path / 'report.xml'
    p.write_text('<testsuite tests="2" failures="1" errors="0" skipped="1"><testcase><failure/><skipped/></testcase><testcase/></testsuite>')
    result = acceptance.verify_junit({'status':'passed'}, p)
    assert result['status'] == 'incomplete'
    assert 'junit_counts' not in result
