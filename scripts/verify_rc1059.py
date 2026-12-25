"""Repeat selected RC1059 regression in isolated user-data directories."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output:
        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
    else:
        (ROOT/'reports').mkdir(exist_ok=True)
        output = Path(tempfile.mkdtemp(prefix='rc1059-local-', dir=ROOT/'reports'))
    plan = json.loads((ROOT/'reports/rc1059_plan.json').read_text(encoding='utf-8'))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(ROOT), str(ROOT/'src'))), PYTHONUTF8='1',
               HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', VNVOICE_INSTALL_OFFLINE='1',
               PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', QT_QPA_PLATFORM='offscreen',
               PYTHON_KEYRING_BACKEND='keyring.backends.null.Keyring')
    for key in ('PYTEST_ADDOPTS','PYTEST_PLUGINS','PYTHONOPTIMIZE'):
        env.pop(key,None)
    result = 0
    with tempfile.TemporaryDirectory(prefix='vnvoice-rc1059-') as tmp:
        for name, files in plan.items():
            env['VNVOICE_DATA_DIR'] = str(Path(tmp)/name)
            print(name, flush=True)
            status = subprocess.run([sys.executable,'-m','pytest','-q',*files,
                                     '--junitxml='+str(output/(name+'.xml'))],cwd=ROOT,env=env).returncode
            if status: result = status
    print('Selected regression only; not a production certification:', output, flush=True)
    return result

if __name__ == '__main__':
    raise SystemExit(main())
