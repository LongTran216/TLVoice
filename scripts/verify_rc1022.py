"""Run the RC1022 selected regression matrix, with per-group JUnit evidence."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
import tempfile
from production_acceptance import ROOT, run_probe, verify_junit, regression_summary, source_fingerprint


def groups():
    matrix = json.loads(Path(__file__).with_name('rc1022_regression_groups.json').read_text(encoding='utf-8'))
    seen = set()
    for group in matrix:
        if not group:
            raise ValueError('Empty regression group')
        for name in group:
            path = ROOT / name
            if name in seen or not path.is_file() or not path.resolve().is_relative_to(ROOT/'tests'):
                raise ValueError('Invalid or duplicate regression file: '+name)
            seen.add(name)
    return matrix


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'reports'/('rc1022_trial_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')))
    parser.add_argument('--timeout', type=int, default=900)
    args = parser.parse_args(argv)
    if args.timeout < 1:
        parser.error('positive timeout required')
    matrix = groups()
    folder = args.output.resolve(); folder.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(ROOT),str(ROOT/'src'))), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', VNVOICE_INSTALL_OFFLINE='1', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', PYTHONUTF8='1', QT_QPA_PLATFORM='offscreen', PYTHON_KEYRING_BACKEND='keyring.backends.null.Keyring')
    for key in ('PYTEST_ADDOPTS','PYTEST_PLUGINS'):
        env.pop(key,None)
    sys.path.insert(0,str(ROOT/'src'))
    from vnvoice import __version__
    from vnvoice.atomic_storage import write_json
    before = source_fingerprint(ROOT)
    rows = [{'name':f'group_{i:02d}','status':'not_run','files':group} for i,group in enumerate(matrix,1)]
    report = {'version':__version__,'source_sha256':before,'platform':sys.platform,'python':sys.version,'release_certified':False,'scope':'Selected regression only; offline flags are not network isolation.','groups':rows}
    def save():
        report['summary'] = regression_summary(rows)
        write_json(folder/'summary.json',report,indent=2,durable=True)
    save()
    with tempfile.TemporaryDirectory(prefix='vnvoice-rc1022-') as tmp:
        for row in rows:
            name = row['name']; env['VNVOICE_DATA_DIR']=str(Path(tmp)/name)
            xml = folder/(name+'.xml')
            print(name,flush=True)
            result = run_probe(name,[sys.executable,'-m','pytest','-q','--junitxml='+str(xml),*row['files']],env,args.timeout,folder)
            row.update(verify_junit(result,xml)); save()
            if row['status']=='interrupted':
                break
    report['source_unchanged']=source_fingerprint(ROOT)==before
    save()
    print(folder/'summary.json',flush=True)
    return 0 if report['source_unchanged'] and report['summary']['all_shards_passed'] else 2


if __name__=='__main__':
    raise SystemExit(main())
