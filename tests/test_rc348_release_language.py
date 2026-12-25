import os
import py_compile
import subprocess
import sys
import wave
from types import SimpleNamespace as S
import numpy as np
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice.release_info import active_install_report
from test_rc347_release_guard import upgrade, guard, ROOT
from test_rc339_gap_packing import segment
from test_rc342_acoustic_planning import write


def test_redirected_bytecode_is_not_loaded_or_deleted(upgrade, tmp_path):
    prefix = tmp_path/'external'
    env = dict(os.environ, PYTHONPATH=str(upgrade/'src'), PYTHONPYCACHEPREFIX=str(prefix))
    p = upgrade/'src/vnvoice/__init__.py'
    p.write_text('__version__ = "18.0.6rc331"\n'); os.utime(p,(1700000000,1700000000))
    def run(code):
        return subprocess.check_output([sys.executable,'-c',code],env=env,cwd=upgrade,text=True).strip()
    assert run('import vnvoice; print(vnvoice.__version__)')=='18.0.6rc331'
    p.write_text('__version__ = "18.0.6rc347"\n'); os.utime(p,(1700000000,1700000000))
    assert run('import vnvoice; print(vnvoice.__version__)')=='18.0.6rc331'
    assert run(guard(upgrade))=='18.0.6rc347 347'
    assert run('import vnvoice; print(vnvoice.__version__)')=='18.0.6rc331'


def test_report_loaded_and_disk_version():
    report=active_install_report()
    from vnvoice import __version__
    assert __version__ in report and 'Trạng thái: đồng nhất' in report
    assert 'Mã đang nạp:' in report and 'Python:' in report


def test_empty_auto_pack_does_not_lock_language(tmp_path):
    class Model:
        def __init__(self): self.calls=[]
        def transcribe(self,x,**kw):
            self.calls.append(kw['language'])
            if len(self.calls)==1: return iter([]),S(language='en')
            return iter([segment(.1,.4)]),S(language='zh')
    m=Model()
    x=np.ones(48*16000,dtype=np.int16)*2000
    with wave.open(str(write(tmp_path/'a.wav',x)),'rb') as f:
        cues=recognize_packed(m,f,[(0,24000),(24000,48000)],'auto',dict(beam_size=5,patience=1))
    assert m.calls[:2]==[None,None]
    assert m.calls[2]=='zh'
    assert len(cues)==2
