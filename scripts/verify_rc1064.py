"""Repeat the selected RC1064 regression with the production evidence gate."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from production_acceptance import ROOT, run_probe, verify_junit, verify_regression_evidence, regression_summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--timeout', type=int, default=900)
    parser.add_argument('--group', choices=('core','story1','story2','story3','story4','recent'), action='append')
    args = parser.parse_args(argv)
    if args.timeout < 1:
        parser.error('Positive timeout required')
    if args.output:
        folder = args.output.resolve()
        folder.mkdir(parents=True, exist_ok=False)
    else:
        (ROOT/'reports').mkdir(exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix='rc1064-local-', dir=ROOT/'reports'))
    sys.path.insert(0, str(ROOT/'src'))
    from vnvoice.atomic_storage import write_json
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(ROOT),str(ROOT/'src'))), PYTHONUTF8='1',
               HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', VNVOICE_INSTALL_OFFLINE='1',
               QT_QPA_PLATFORM='offscreen', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',
               PYTHON_KEYRING_BACKEND='keyring.backends.null.Keyring')
    for key in ('PYTEST_ADDOPTS','PYTEST_PLUGINS','PYTHONOPTIMIZE'):
        env.pop(key,None)
    rows=[]
    for name in dict.fromkeys(args.group or ('core','story1','story2','story3','story4','recent')):
        files=json.loads((ROOT/'reports'/f'rc1064_{name}.plan.json').read_text(encoding='utf-8'))
        rows.append({'name':name,'files':files,'status':'not_run'})
    def save():
        write_json(folder/'summary.json', {'scope':'selected regression only','release_certified':False,
                                          'shards':rows,'summary':regression_summary(rows)},indent=2)
    save()
    with tempfile.TemporaryDirectory(prefix='vnvoice-rc1064-') as tmp:
        for row in rows:
            name=row['name']; print(name, flush=True)
            env['VNVOICE_DATA_DIR']=str(Path(tmp)/name)
            plan=folder/(name+'.plan.json'); junit=folder/(name+'.xml'); evidence=folder/(name+'.execution.json')
            write_json(plan,row['files'])
            result=run_probe(name,[sys.executable,str(ROOT/'scripts/production_regression.py'), '--plan',str(plan),'--junit',str(junit),'--evidence',str(evidence)],env,args.timeout,folder)
            row.update(verify_regression_evidence(verify_junit(result,junit),evidence,row['files']))
            save()
            if row['status']=='interrupted':break
    print(folder/'summary.json',flush=True)
    return 0 if regression_summary(rows)['all_shards_passed'] else 2


if __name__=='__main__':
    raise SystemExit(main())
