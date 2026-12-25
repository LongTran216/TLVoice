"""RC177: explicit, serial acceptance probes; no model installation.
Offline flags are advisory, not a network sandbox. Model smoke is opt-in.
"""
import argparse
import hashlib
import xml.etree.ElementTree as ET
import json
import os
from pathlib import Path
import subprocess
import shutil
import signal
import platform
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def stop_tree(proc):
    if os.name == 'nt':
        try:
            subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,
                           creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        except (OSError, subprocess.SubprocessError):
            pass
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if proc.poll() is None:
        proc.kill()
    proc.wait(timeout=10)


def run_probe(name, command, env, timeout, folder):
    started = time.monotonic()
    log = folder / (name + '.log')
    result = {'name': name, 'status': 'failed', 'log': log.name}
    with log.open('w', encoding='utf-8') as stream:
        proc = None
        try:
            proc = subprocess.Popen(command, cwd=ROOT, env=env, stdout=stream,
                                    stderr=subprocess.STDOUT, start_new_session=os.name!='nt',
                                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            code = proc.wait(timeout=timeout)
            result.update(exit_code=code, status='passed' if code == 0 else 'failed')
        except subprocess.TimeoutExpired:
            result.update(status='timeout')
            stop_tree(proc)
        except KeyboardInterrupt:
            if proc is not None:
                stop_tree(proc)
            result.update(status='interrupted')
        except OSError as exc:
            stream.write(str(exc))
    result['seconds'] = round(time.monotonic() - started, 3)
    return result


def status(rows):
    return 'passed' if rows and all(r['status'] == 'passed' for r in rows) else 'incomplete'


def regression_groups(root, size):
    if type(size) is not int or size < 1:
        raise ValueError('Positive shard size required')
    files = sorted((root / 'tests').rglob('test_*.py'))
    if not files:
        raise ValueError('No regression tests found')
    return [files[i:i+size] for i in range(0, len(files), size)]


def source_fingerprint(root):
    # The launcher updates .vnvoice-source-release at runtime; it is not source.
    digest = hashlib.sha256()
    files = [p for base in ('src', 'scripts', 'tests', 'portable_build', 'assets', 'examples')
             for p in (root/base).rglob('*') if p.is_file()
             and not any(part in ('__pycache__', '.pytest_cache') for part in p.relative_to(root).parts)
             and p.name != '.vnvoice-source-release' and p.suffix.lower() not in ('.pyc', '.pyo')]
    files += [p for p in root.iterdir() if p.is_file() and (p.suffix.lower() in
              ('.py','.bat','.ps1','.vbs','.toml','.lock','.ini','.cfg','.yaml','.yml','.cmd')
              or p.name.startswith('requirements') and p.suffix.lower() == '.txt')]
    for p in sorted(files):
        digest.update(p.relative_to(root).as_posix().encode('utf-8') + b'\0')
        with p.open('rb') as stream:
            content = hashlib.sha256()
            for block in iter(lambda: stream.read(1024*1024), b''):
                content.update(block)
        digest.update(content.digest())
    return digest.hexdigest()


def verify_junit(result, path):
    # Preserve process failures/timeouts while retaining valid partial evidence.
    process_status = result.get('status')
    for key in ('junit_counts', 'junit', 'evidence_error'):
        result.pop(key, None)
    try:
        root = ET.parse(path).getroot()
        if root.tag not in ('testsuite', 'testsuites'):
            raise ValueError('Invalid JUnit root')
        suites = [root] if root.tag == 'testsuite' else list(root.findall('testsuite'))
        if not suites:
            raise ValueError('Missing test suites')
        # Only flat pytest JUnit is supported; never silently ignore nested failures.
        if len(list(root.iter('testsuite'))) != len(suites):
            raise ValueError('Nested test suites are unsupported')
        if len(list(root.iter('testcase'))) != sum(len(s.findall('testcase')) for s in suites):
            raise ValueError('Test cases outside direct suites')
        keys = ('tests', 'failures', 'errors', 'skipped')
        totals = dict.fromkeys(keys, 0)
        for suite in suites:
            counts = {k: int(suite.attrib[k]) for k in keys}
            cases = suite.findall('testcase')
            if counts['tests'] != len(cases) or any(v < 0 for v in counts.values()):
                raise ValueError('Invalid per-suite test counts')
            if any(sum(len(case.findall(tag)) for tag in ('failure','error','skipped')) > 1 for case in cases):
                raise ValueError('Conflicting testcase outcomes')
            for key, tag in [('failures','failure'), ('errors','error'), ('skipped','skipped')]:
                if counts[key] != sum(len(case.findall(tag)) for case in cases):
                    raise ValueError('Inconsistent per-suite outcomes')
            for key in keys:
                totals[key] += counts[key]
        if root.tag == 'testsuites' and any(k in root.attrib and int(root.attrib[k]) != totals[k] for k in keys):
            raise ValueError('Inconsistent aggregate test counts')
        for key, tag in [('failures','failure'), ('errors','error'), ('skipped','skipped')]:
            if len(list(root.iter(tag))) != totals[key]:
                raise ValueError('Outcome outside direct testcase')
        if totals['tests'] <= 0:
            raise ValueError('No test evidence')
        result['junit_counts'] = totals
        result['junit'] = path.name
        if process_status == 'passed' and (totals['failures'] or totals['errors'] or totals['skipped']):
            result['status'] = 'incomplete'
    except (OSError, ValueError, KeyError, ET.ParseError):
        result['evidence_error'] = 'Missing or invalid JUnit evidence'
        if process_status == 'passed':
            result['status'] = 'incomplete'
    return result


def verify_regression_evidence(result, path, expected_files):
    """JUnit totals alone cannot prove that all planned files ran."""
    result.pop('execution_evidence', None)
    result.pop('execution_error', None)
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        expected = list(expected_files)
        if not expected or len(set(expected)) != len(expected) or type(data['schema']) is not int or data['schema'] != 1 or data['files'] != expected:
            raise ValueError('Invalid regression plan evidence')
        collected, passed = data['collected'], data['passed']
        if not all(isinstance(x, dict) for x in (collected, passed)):
            raise ValueError('Invalid file counts')
        if any(not set(x) <= set(expected) or any(type(v) is not int or v <= 0 for v in x.values()) for x in (collected, passed)):
            raise ValueError('Unexpected files or invalid counts')
        if any(v > collected.get(k, 0) for k, v in passed.items()):
            raise ValueError('Passed count exceeds collected count')
        for key in ('deselected', 'collection_errors', 'anomalies', 'exit_code'):
            if type(data[key]) is not int or data[key] < 0:
                raise ValueError('Invalid execution counters')
        if type(data['collection_finished']) is not bool:
            raise ValueError('Invalid collection status')
        result['execution_evidence'] = {'report': path.name, 'planned_files': len(expected),
            'collected_files': len(collected), 'passed_files': sum(passed.get(k,0) == v for k,v in collected.items()),
            'missing_files': sorted(set(expected)-set(collected)), 'collected_tests': sum(collected.values()),
            'passed_tests': sum(passed.values()), 'deselected': data['deselected'],
            'collection_errors': data['collection_errors'], 'anomalies': data['anomalies'],
            'collection_finished': data['collection_finished'], 'exit_code': data['exit_code']}
        counts = result.get('junit_counts', {})
        complete = (data['collection_finished'] and set(collected) == set(expected) and collected == passed
                    and all(data[k] == 0 for k in ('deselected','collection_errors','anomalies','exit_code'))
                    and counts.get('tests') == sum(collected.values())
                    and all(counts.get(k) == 0 for k in ('failures','errors','skipped')))
        if not complete:
            result['execution_error'] = 'Incomplete collection or execution evidence'
            if result.get('status') == 'passed':
                result['status'] = 'incomplete'
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        result['execution_error'] = 'Missing or invalid regression execution evidence'
        if result.get('status') == 'passed':
            result['status'] = 'incomplete'
    return result


def regression_summary(shards):
    """Aggregate only validated reports; absent evidence is not zero tests."""
    counts = {k: 0 for k in ('tests', 'failures', 'errors', 'skipped')}
    evidence = 0
    states = {}
    for shard in shards:
        state = shard['status']
        states[state] = states.get(state, 0) + 1
        if 'junit_counts' in shard:
            evidence += 1
            for key in counts:
                counts[key] += shard['junit_counts'][key]
    return {'shards': len(shards), 'states': states, 'shards_with_evidence': evidence,
            'planned_files': sum(len(s.get('files', [])) for s in shards),
            'collected_files': sum(s.get('execution_evidence', {}).get('collected_files', 0) for s in shards),
            'passed_files': sum(s.get('execution_evidence', {}).get('passed_files', 0) for s in shards),
            'reported_counts': counts, 'reported_passed': counts['tests'] - counts['failures'] - counts['errors'] - counts['skipped'],
            'all_shards_passed': bool(shards) and all(s['status'] == 'passed' and 'junit_counts' in s
                and 'execution_evidence' in s and 'execution_error' not in s for s in shards)}


def verify_dpi(result, path):
    if result.get('status') != 'passed':
        return result
    result.pop('dpi_evidence', None)
    result.pop('evidence_error', None)
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        rows = data['results']
        if not isinstance(rows, list) or [r['scale'] for r in rows] != ['1','1.25','1.5','1.75','2']:
            raise ValueError('Incomplete DPI matrix')
        for row in rows:
            scale = row['scale']
            name = 'scale_'+scale+'.json'
            if type(row['exit']) is not int or row['exit'] != 0 or row['valid'] is not True or row['report'] != name:
                raise ValueError('Invalid DPI summary row')
            raw = json.loads((path.parent/name).read_text(encoding='utf-8'))
            checks = raw['checks']
            if raw['status'] != 'SMOKE_PASS' or raw['qt_scale_factor'] != scale or not isinstance(checks, list) or not checks or not all(isinstance(c, dict) and c.get('ok') is True for c in checks):
                raise ValueError('Invalid underlying DPI report')
        result['dpi_evidence'] = path.name
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        result.update(status='incomplete', evidence_error='Missing or invalid DPI evidence')
    return result



def verify_model_evidence(result, path, engine, model, version, digest):
    """Process success alone is not evidence of a successful inference."""
    from vnvoice.model_smoke_evidence import valid_source_result
    for key in ('model_evidence', 'model_metrics', 'evidence_error'):
        result.pop(key, None)
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if not valid_source_result(data, engine, model, version, digest):
            raise ValueError('Invalid model evidence')
        if result.get('status') == 'passed':
            result['model_evidence'] = path.name
            result['model_metrics'] = data['metrics']
    except (OSError, ValueError, TypeError, OverflowError):
        result['evidence_error'] = 'Missing or invalid model smoke evidence'
        if result.get('status') == 'passed':
            result['status'] = 'incomplete'
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--speech', type=Path, help='Local WAV with real speech; required for model smoke')
    parser.add_argument('--model', choices=['tiny','base','small','medium','large-v3-turbo','large-v3'], default='small')
    parser.add_argument('--models', action='store_true', help='Explicit opt-in to local model inference')
    parser.add_argument('--tests', action='store_true', help='Run complete pytest suite')
    parser.add_argument('--require-lock', action='store_true', help='Require the exact existing uv.lock and validate without resolution')
    parser.add_argument('--test-shard-size', type=int, default=0, help='Optional number of test files per isolated regression probe (0: full suite in one process)')
    parser.add_argument('--timeout', type=int, default=900, help='Per-probe timeout in seconds')
    args = parser.parse_args(argv)
    if args.test_shard_size < 0 or (args.test_shard_size and not args.tests):
        parser.error('--test-shard-size requires --tests and a nonnegative size')
    if args.timeout < 1 or (args.models and (not args.speech or not args.speech.is_file())):
        parser.error('positive timeout and existing speech WAV required for --models')
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(ROOT), str(ROOT/'src'))), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               VNVOICE_INSTALL_OFFLINE='1', PYTHONUTF8='1', QT_QPA_PLATFORM='offscreen',
               PYTHON_KEYRING_BACKEND='keyring.backends.null.Keyring', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    for key in ('PYTEST_ADDOPTS', 'PYTEST_PLUGINS', 'PYTHONOPTIMIZE'):
        env.pop(key, None)
    py = sys.executable
    from importlib.metadata import version, PackageNotFoundError
    sys.path.insert(0, str(ROOT/'src'))
    from vnvoice import __version__
    try:
        installed_version = version('vnvoice')
    except PackageNotFoundError:
        installed_version = None
    report = {'schema': 10, 'source_sha256': source_fingerprint(ROOT), 'source_version': __version__, 'installed_version': installed_version, 'platform': sys.platform, 'python': sys.version, 'machine': platform.machine(), 'probes': [],
              'note': 'Smoke checks, not quality/DER/CER or Portable Offline certification. Offline flags are not network isolation.'}
    names = ('target_python','target_os','package_version','dependencies','startup','regression','tts','asr','sherpa','dpi','source_integrity','speech_integrity')
    if args.require_lock:
        names = (*names, 'dependency_lock')
    report['probes'] = [{'name':name,'status':'not_run'} for name in names]
    def save():
        from vnvoice.autonomous import atomic_json
        report['status'] = status(report['probes'])
        report['release_certified'] = False
        atomic_json(folder/'acceptance.json', report)
    def run(name, command, executable=py):
        print(name, flush=True)
        result = run_probe(name, [executable, *command], env, args.timeout, folder)
        if name == 'dpi':
            verify_dpi(result, folder/'dpi'/'summary.json')
        if name in ('tts', 'asr', 'sherpa'):
            verify_model_evidence(result, folder/(name+'.json'), name, args.model, __version__, report.get('speech_sha256'))
        report['probes'][names.index(name)] = result
        save()
        if result['status'] == 'interrupted':
            raise KeyboardInterrupt
    sys.path.insert(0, str(ROOT/'src'))
    with tempfile.TemporaryDirectory(prefix='vnvoice-acceptance-') as tmp:
        env['VNVOICE_DATA_DIR'] = tmp
        save()
        run('target_python', ['-c', 'import sys; assert sys.version_info[:2] == (3,11), sys.version'])
        run('target_os', ['-c', 'import sys,platform; assert sys.platform == "win32" and platform.machine().lower() in ("amd64","x86_64") and sys.getwindowsversion().build >= 22000, (sys.platform,platform.machine())'])
        run('package_version', ['-c', 'from importlib.metadata import version; from vnvoice import __version__; actual=version("vnvoice"); assert actual == __version__, (actual,__version__)'])
        uv = shutil.which('uv')
        bundled_uv = ROOT/'tools/uv/uv.exe'
        if not uv and bundled_uv.is_file():
            uv = str(bundled_uv)
        if args.require_lock:
            lock = ROOT/'uv.lock'
            if not lock.is_file() or not uv:
                report['probes'][names.index('dependency_lock')] = {
                    'name':'dependency_lock', 'status':'failed', 'error':'Existing uv.lock and uv executable required; no lock generated'}
                save()
            else:
                old = env.get('UV_OFFLINE')
                env['UV_OFFLINE'] = 'true'
                try:
                    run('dependency_lock', ['lock','--check','--python','3.11'], executable=uv)
                finally:
                    if old is None:
                        env.pop('UV_OFFLINE',None)
                    else:
                        env['UV_OFFLINE'] = old
        if uv:
            run('dependencies', ['pip','check','--python',py], executable=uv)
        else:
            run('dependencies', ['-m','pip','check'])
        run('startup', [str(ROOT/'scripts/verify_install.py')])
        if args.tests:
            # Startup may populate the database; regression gets a clean profile.
            env['VNVOICE_DATA_DIR'] = str(Path(tmp)/'regression')
            groups = regression_groups(ROOT, args.test_shard_size or 10**9)
            def execute_shard(name, files):
                from vnvoice.atomic_storage import write_json
                plan = folder/(name+'.plan.json')
                evidence = folder/(name+'.execution.json')
                junit = folder/(name+'.xml')
                write_json(plan, files)
                command = [py, str(ROOT/'scripts/production_regression.py'), '--junit', str(junit),
                           '--evidence', str(evidence), '--plan', str(plan)]
                print(name, flush=True)
                row = verify_junit(run_probe(name, command, env, args.timeout, folder), junit)
                return verify_regression_evidence(row, evidence, files)
            file_groups = [[p.relative_to(ROOT).as_posix() for p in group] for group in groups]
            if not args.test_shard_size:
                report['probes'][names.index('regression')] = {'name':'regression','status':'running','files':file_groups[0]}
                save()
                row = execute_shard('regression', file_groups[0])
                row['files'] = file_groups[0]
                report['probes'][names.index('regression')] = row
                save()
                if row['status'] == 'interrupted':
                    raise KeyboardInterrupt
            else:
                regression = {'name': 'regression', 'status': 'running', 'shards': [
                    {'name': f'regression_{i:03d}', 'status': 'not_run', 'files': files}
                    for i, files in enumerate(file_groups, 1)]}
                report['probes'][names.index('regression')] = regression
                regression['summary'] = regression_summary(regression['shards'])
                save()
                for shard in regression['shards']:
                    env['VNVOICE_DATA_DIR'] = str(Path(tmp)/shard['name'])
                    shard.update(execute_shard(shard['name'], shard['files']))
                    regression['status'] = status(regression['shards'])
                    regression['summary'] = regression_summary(regression['shards'])
                    save()
                    if shard['status'] == 'interrupted':
                        raise KeyboardInterrupt
        if args.models:
            env['VNVOICE_DATA_DIR'] = str(Path(tmp)/'models-smoke')
            from vnvoice.model_smoke_evidence import speech_sha256
            try:
                report['speech_sha256'] = speech_sha256(args.speech)
            except (OSError, RuntimeError) as exc:
                report['probes'][names.index('speech_integrity')] = {'name':'speech_integrity','status':'failed','error':str(exc)}
                save()
            else:
                save()
                for engine in ('tts','asr','sherpa'):
                    run(engine, [str(ROOT/'scripts/production_model_smoke.py'), engine, str(args.speech.resolve()), args.model, tmp,
                                 '--evidence', str(folder/(engine+'.json')), '--speech-sha256', report['speech_sha256']])

        env['VNVOICE_DATA_DIR'] = str(Path(tmp)/'dpi')
        env['VNVOICE_DPI_OUTPUT'] = str(folder/'dpi')
        run('dpi', [str(ROOT/'scripts/verify_dpi_matrix.py')])
        if args.models and 'speech_sha256' in report:
            try:
                after_speech = speech_sha256(args.speech)
                row = {'name':'speech_integrity','status':'passed' if after_speech == report['speech_sha256'] else 'failed','after_sha256':after_speech}
            except (OSError, RuntimeError) as exc:
                row = {'name':'speech_integrity','status':'failed','error':str(exc)}
            report['probes'][names.index('speech_integrity')] = row
        after = source_fingerprint(ROOT)
        report['probes'][names.index('source_integrity')] = {'name':'source_integrity','status':'passed' if after == report['source_sha256'] else 'failed','after_sha256':after}
        save()
    print(folder/'acceptance.json', flush=True)
    return 0 if report['status']=='passed' else 2


if __name__ == '__main__':
    raise SystemExit(main())
