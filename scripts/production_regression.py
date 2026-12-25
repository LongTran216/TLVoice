"""Run one explicit pytest shard and record its collection/execution evidence."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


class RegressionEvidence:
    def __init__(self, root, files):
        self.root = root
        self.files = list(files)
        self.nodes = {}
        self.phases = defaultdict(dict)
        self.deselected = 0
        self.collection_errors = 0
        self.collection_finished = False
        self.anomalies = 0

    def pytest_deselected(self, items):
        self.deselected += len(items)

    def pytest_collectreport(self, report):
        if report.failed or report.skipped:
            self.collection_errors += 1

    def pytest_collection_finish(self, session):
        for item in session.items:
            try:
                file = Path(item.path).resolve().relative_to(self.root).as_posix()
            except (ValueError, OSError):
                self.anomalies += 1
                continue
            if item.nodeid in self.nodes:
                self.anomalies += 1
            self.nodes[item.nodeid] = file
        self.collection_finished = True

    def pytest_runtest_logreport(self, report):
        phases = self.phases[report.nodeid]
        if report.nodeid not in self.nodes or report.when in phases or report.when not in ('setup', 'call', 'teardown'):
            self.anomalies += 1
        phases[report.when] = 'xfail' if getattr(report, 'wasxfail', None) is not None else report.outcome

    def report(self, exit_code):
        collected = Counter(self.nodes.values())
        passed = Counter(self.nodes[node] for node, phases in self.phases.items()
                         if node in self.nodes and phases == {'setup':'passed','call':'passed','teardown':'passed'})
        return {'schema': 1, 'files': self.files, 'collected': dict(collected), 'passed': dict(passed),
                'collection_finished': self.collection_finished, 'deselected': self.deselected,
                'collection_errors': self.collection_errors, 'anomalies': self.anomalies,
                'exit_code': int(exit_code)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--junit', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--plan', type=Path, required=True)
    args = parser.parse_args(argv)
    if sys.flags.optimize:
        parser.error('Regression must run with Python assertions enabled')
    if args.junit.exists() or args.evidence.exists():
        parser.error('Regression outputs must not already exist')
    files = []
    requested = json.loads(args.plan.read_text(encoding='utf-8'))
    if not isinstance(requested, list) or not requested or not all(isinstance(name, str) for name in requested):
        parser.error('Invalid regression plan')
    for name in requested:
        try:
            file = (ROOT / name).resolve()
            relative = file.relative_to(ROOT / 'tests')
        except (ValueError, OSError):
            parser.error('Invalid test path: ' + name)
        if not file.is_file() or not relative.name.startswith('test_') or file.suffix != '.py':
            parser.error('Invalid test file: ' + name)
        files.append(file.relative_to(ROOT).as_posix())
    if len(files) != len(set(files)):
        parser.error('Duplicate test files')
    sys.path.insert(0, str(ROOT / 'src'))
    import pytest
    from vnvoice.atomic_storage import write_json
    probe = RegressionEvidence(ROOT, files)
    code = pytest.main(['-q', '-c', str(ROOT/'pyproject.toml'), '--rootdir='+str(ROOT), '-o', 'addopts=',
                        '--junitxml='+str(args.junit), *files], plugins=[probe])
    write_json(args.evidence, probe.report(code))
    return int(code)


if __name__ == '__main__':
    raise SystemExit(main())
