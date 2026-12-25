import os
import sys
import pytest
from vnvoice.managed_process import managed_popen

@pytest.mark.skipif(os.name == 'nt', reason='POSIX process group')
def test_group_and_cleanup():
    with managed_popen([sys.executable, '-c', 'import time; time.sleep(60)']) as proc:
        assert os.getpgid(proc.pid) == proc.pid
    assert proc.poll() is not None

@pytest.mark.skipif(os.name == 'nt', reason='POSIX process group')
def test_cleanup_on_exception():
    with pytest.raises(ValueError, match='original'):
        with managed_popen([sys.executable, '-c', 'import time; time.sleep(60)']) as proc:
            raise ValueError('original')
    assert proc.poll() is not None

def test_normal_exit():
    with managed_popen([sys.executable, '-c', 'pass']) as proc:
        assert proc.wait(timeout=10) == 0
    assert proc.returncode == 0
