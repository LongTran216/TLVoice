"""Validate real child interpreter imports and test profile configuration."""
import os
from pathlib import Path
import subprocess
import sys


def test_child_imports_exact_test_source():
    root = Path(__file__).resolve().parents[1]
    code = 'import vnvoice; from pathlib import Path; print(Path(vnvoice.__file__).resolve())'
    result = subprocess.run([sys.executable, '-c', code], cwd=root.parent,
                            capture_output=True, text=True, check=True, timeout=20)
    assert Path(result.stdout.strip()) == root / 'src/vnvoice/__init__.py'


def test_profile_matches_config_and_has_database():
    from vnvoice.config import DATA_DIR, DB_PATH
    assert DATA_DIR.resolve() == Path(os.environ['VNVOICE_DATA_DIR']).resolve()
    assert DB_PATH.is_file()
