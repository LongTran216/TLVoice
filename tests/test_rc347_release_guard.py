import os
from pathlib import Path
import py_compile
import subprocess
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture
def upgrade(tmp_path):
    root = tmp_path / 'app'
    pkg = root / 'src' / 'vnvoice'
    pkg.mkdir(parents=True)
    (pkg / 'main.py').write_text('def main(): pass\n')
    (root / 'pyproject.toml').write_text('[project]\nversion="18.0.6rc347"\n')
    for name, old, new in [('__init__.py', '__version__ = "18.0.6rc331"\n', '__version__ = "18.0.6rc347"\n'), ('sample.py', 'value = 331\n', 'value = 347\n')]:
        p = pkg / name
        p.write_text(old)
        os.utime(p, (1700000000, 1700000000))
        py_compile.compile(str(p), doraise=True, invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        p.write_text(new)
        os.utime(p, (1700000000, 1700000000))
    (root / 'models').mkdir()
    (root / 'models' / 'keep.pyc').write_bytes(b'untouched')
    return root


def run(root, code):
    return subprocess.check_output([sys.executable, '-c', code], env=dict(os.environ, PYTHONPATH=str(root/'src')), text=True, cwd=root).strip()


def guard(root, force=False):
    return f'import runpy; m=runpy.run_path({str(ROOT/"run_vnvoice.py")!r}); e=m["prepare_local_source"]({str(root)!r},force={force!r}); v=m["verify_local_package"](e); import vnvoice.sample; print(v.__version__,vnvoice.sample.value)'


def test_timestamp_collision_upgrade(upgrade):
    assert run(upgrade,'import vnvoice, vnvoice.sample; print(vnvoice.__version__,vnvoice.sample.value)') == '18.0.6rc331 331'
    assert run(upgrade,guard(upgrade)) == '18.0.6rc347 347'
    assert (upgrade/'models/keep.pyc').read_bytes()==b'untouched'
    assert (upgrade/'src/.vnvoice-source-release').read_text().strip()=='18.0.6rc347'
    cache = next((upgrade/'src/vnvoice/__pycache__').glob('sample.*.pyc'))
    before=cache.stat().st_mtime_ns
    assert run(upgrade,guard(upgrade))=='18.0.6rc347 347'
    assert cache.stat().st_mtime_ns==before


def test_manifest_mismatch_fails(upgrade):
    (upgrade/'pyproject.toml').write_text('[project]\nversion="18.0.6rc345"\n')
    with pytest.raises(subprocess.CalledProcessError): run(upgrade,guard(upgrade))
    assert not (upgrade/'src/.vnvoice-source-release').exists()


def test_explicit_repair(upgrade):
    (upgrade/'src/.vnvoice-source-release').write_text('18.0.6rc347')
    with pytest.raises(subprocess.CalledProcessError): run(upgrade,guard(upgrade))
    assert run(upgrade,guard(upgrade,True))=='18.0.6rc347 347'
