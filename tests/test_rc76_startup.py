import importlib.util
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def test_launcher_reports_import_failure(tmp_path):
    env = dict(os.environ, VNVOICE_DATA_DIR=str(tmp_path))
    code = f'import runpy, sys; sys.modules["vnvoice.main"] = None; runpy.run_path({str(ROOT / "run_vnvoice.py")!r}, run_name="__main__")'
    result = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True)
    assert result.returncode != 0
    log = (tmp_path / 'logs' / 'startup.log').read_text(encoding='utf-8')
    assert 'Importing main module' in log and 'VNVoice startup failed' in log
    assert list((tmp_path / 'logs').glob('native-*.log'))

def test_safe_start_is_opt_in_and_no_data_deletion():
    source = (ROOT / 'src/vnvoice/main.py').read_text(encoding='utf-8')
    assert "QTimer.singleShot(1500, self._video_offer_recovery)" not in source
    assert "geometry = None if os.getenv('VNVOICE_SAFE_START') == '1'" in source
    assert 'Startup: event loop active' in source
    script = (ROOT / 'START_VNVOICE.vbs').read_text()
    assert 'shell.Run(command, 0, True)' in script and 'If result <> 0 Then' in script
    assert '--safe-start' in (ROOT / 'START_SAFE.vbs').read_text()
