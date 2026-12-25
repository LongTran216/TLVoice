import os
from pathlib import Path
import shutil
import subprocess
import sys
from test_rc177_production_acceptance import acceptance
from test_rc347_release_guard import upgrade, ROOT


def test_startup_marker_does_not_change_source_fingerprint(upgrade):
    before = acceptance.source_fingerprint(upgrade)
    env = dict(os.environ, PYTHONPATH=str(upgrade / 'src'))
    subprocess.run([sys.executable, '-c', f'import runpy; m=runpy.run_path({str(ROOT / "run_vnvoice.py")!r}); m["prepare_local_source"]({str(upgrade)!r})'], env=env, check=True)
    assert (upgrade / 'src/.vnvoice-source-release').exists()
    assert acceptance.source_fingerprint(upgrade) == before
    (upgrade / 'src/vnvoice/sample.py').write_text('value = 999\n')
    assert acceptance.source_fingerprint(upgrade) != before


def test_verify_active_install_uses_launcher_source_without_pythonpath(upgrade):
    for filename in ('run_vnvoice.py', 'VERIFY_ACTIVE_INSTALL.py'):
        shutil.copyfile(ROOT / filename, upgrade / filename)
    env = dict(os.environ)
    env.pop('PYTHONPATH', None)
    result = subprocess.run([sys.executable, str(upgrade / 'VERIFY_ACTIVE_INSTALL.py')], cwd=upgrade, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert '18.0.6rc347' in result.stdout
    assert 'DUNG MA NGUON VA PHIEN BAN' in result.stdout
    assert (upgrade / 'models/keep.pyc').read_bytes() == b'untouched'
