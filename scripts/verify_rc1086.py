"""RC1086 source validation, distinct from target/quality/portable evidence."""
import argparse
import ast
import json
import os
from pathlib import Path
import platform
import re
import sys
import tempfile

from production_acceptance import source_fingerprint, run_probe
from verify_rc1085 import GROUPS

ROOT = Path(__file__).resolve().parents[1]
SOURCE_GROUPS = dict(loop_integrity=['test_rc1086_loop_integrity'], rc1086=['test_rc1086_multi_evidence','test_rc1086_review_boundaries'],
                     within_cue=['test_rc1086_within_cue'],
                     closure=['test_rc1086_closure'], task_lifecycle=['test_rc1086_task_lifecycle'], workflow_publication=['test_rc1086_workflow_publication'], recognition_intelligence=['test_rc1086_recognition_intelligence'], adaptive_convergence=['test_rc1086_adaptive_convergence'], **GROUPS)


def unittest_result(row, log):
    """A zero exit code, empty run, skips or expected failures cannot pass."""
    matched = re.findall(r'^Ran (\d+) tests? in ', log, re.M)
    count = int(matched[0]) if len(matched) == 1 else 0
    passed = (row.get('status') == 'passed' and row.get('exit_code') == 0 and count > 0
              and bool(re.search(r'^OK\s*$', log, re.M))
              and not re.search(r'^OK \(', log, re.M))
    return dict(row, tests=count, passed=passed,
                status='passed' if passed else 'incomplete' if row.get('status') == 'passed' else row.get('status', 'failed'))


def candidate_valid(data):
    """The scripted scenario checks decision integrity, not real ASR quality."""
    try:
        return (data['version'] == '18.0.268rc1086' and data['calls'] == 5
                and data['incorrect_proposals'] == 0
                and data['proposed'] == [[1,'We need to move now.']]
                and data['conflicting_or_empty'] == 1
                and type(data['decoded_samples']) is int and 0 < data['decoded_samples'] <= 72608
                and data['metrics']['cer'] == 0 and data['diagnostics']['wer'] == 0)
    except (KeyError, TypeError):
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--baseline', type=Path, help='Optional exact RC1085 source, for paired scripted benchmark')
    parser.add_argument('--timeout', type=int, default=180)
    args = parser.parse_args(argv)
    if args.timeout < 1 or sys.flags.optimize:
        parser.error('Positive timeout and Python assertions required')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(ROOT/'src'))
    from vnvoice import __version__
    from vnvoice.atomic_storage import write_json
    start = source_fingerprint(ROOT)
    report = dict(schema=2, source_version=__version__, source_sha256=start, platform=platform.platform(),
                  python=sys.version, release_certified=False, scope=__doc__, groups={
                      name: dict(status='not_run', tests=0, passed=False, modules=modules)
                      for name,modules in SOURCE_GROUPS.items()},
                  candidate_benchmark=dict(status='not_run'),
                  paired_benchmark=dict(status='not_run', requested=bool(args.baseline)),
                  full_regression='not_run', target_acceptance='not_run', real_model_quality='not_run',
                  portable_offline='not_run', source_checks_passed=False)
    def save():
        write_json(out/'acceptance.json', report, indent=2, durable=True)
    save()
    files = sorted(ROOT.glob('src/**/*.py')) + sorted(ROOT.glob('scripts/**/*.py')) + sorted(ROOT.glob('tests/**/*.py'))
    errors = []
    for p in files:
        try:
            ast.parse(p.read_text(encoding='utf-8-sig'), filename=str(p))
        except (SyntaxError, UnicodeError, OSError) as e:
            errors.append(str(e))
    report['syntax'] = dict(files=len(files), errors=errors, passed=bool(files) and not errors)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(ROOT/'src'),str(ROOT/'tests')]),
               PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', HF_HUB_OFFLINE='1',
               TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1', VNVOICE_INSTALL_OFFLINE='1',
               PYTHON_KEYRING_BACKEND='keyring.backends.null.Keyring')
    env.pop('PYTHONOPTIMIZE',None)
    env.pop('PYTEST_ADDOPTS',None)
    save()
    try:
        with tempfile.TemporaryDirectory(prefix='vnvoice-source-rc1086-') as tmp:
            for name, modules in SOURCE_GROUPS.items():
                env['VNVOICE_DATA_DIR'] = str(Path(tmp)/name)
                probe = run_probe(name, [sys.executable,'-m','unittest','-v',*modules], env, args.timeout, out)
                data = unittest_result(probe, (out/probe['log']).read_text(encoding='utf-8',errors='replace'))
                report['groups'][name] = dict(data, modules=modules)
                print(name,data['status'],data['tests'],flush=True)
                save()
                if probe['status']=='interrupted':
                    raise KeyboardInterrupt
            env['VNVOICE_DATA_DIR'] = str(Path(tmp)/'candidate_benchmark')
            probe = run_probe('candidate_benchmark',[sys.executable,str(ROOT/'scripts/benchmark_rc1086_evidence.py'),
                              '--worker',str(ROOT)],env,args.timeout,out)
            try:
                candidate = json.loads((out/probe['log']).read_text(encoding='utf-8'))
                valid = candidate_valid(candidate)
                write_json(out/'candidate_benchmark.json',candidate,indent=2)
            except (OSError, ValueError, TypeError):
                valid = False
            if probe['status']=='passed' and not valid:
                probe['status']='incomplete'
            report['candidate_benchmark'] = dict(probe,valid=valid,scope='scripted decoder; not model accuracy')
            save()
            if probe['status']=='interrupted':
                raise KeyboardInterrupt
            if args.baseline:
                env['VNVOICE_DATA_DIR'] = str(Path(tmp)/'paired_benchmark')
                p = run_probe('paired_benchmark',[sys.executable,str(ROOT/'scripts/benchmark_rc1086_evidence.py'),
                              '--baseline',str(args.baseline.resolve()),'--output',str(out/'controlled_benchmark.json')],
                              env,args.timeout,out)
                if p['status']=='passed':
                    try:
                        data=json.loads((out/'controlled_benchmark.json').read_text(encoding='utf-8'))
                        if data.get('passed') is not True or not candidate_valid(data['candidate']):
                            p['status']='incomplete'
                    except (OSError,ValueError,KeyError,TypeError):
                        p['status']='incomplete'
                report['paired_benchmark']=dict(p,requested=True,scope='scripted decoder; not model accuracy')
                save()
                if p['status']=='interrupted':
                    raise KeyboardInterrupt
    except KeyboardInterrupt:
        report['interrupted']=True
    report['source_unchanged'] = source_fingerprint(ROOT)==start
    report['controlled_benchmark_passed'] = (report['paired_benchmark']['status']=='passed') if args.baseline else None
    report['source_checks_passed'] = (report['syntax']['passed'] and all(x['passed'] for x in report['groups'].values())
        and report['candidate_benchmark']['status']=='passed' and report['source_unchanged']
        and not report.get('interrupted',False) and (not args.baseline or report['controlled_benchmark_passed'] is True))
    report['status'] = 'source_passed' if report['source_checks_passed'] else 'incomplete'
    report['test_executions_passed'] = sum(x['tests'] for x in report['groups'].values() if x['passed'])
    save()
    print(out/'acceptance.json',flush=True)
    return 0 if report['source_checks_passed'] else 2

if __name__=='__main__':
    raise SystemExit(main())
