from pathlib import Path
from types import SimpleNamespace as S
import wave
from vnvoice.asr_recovery import recover_gaps

ROOT=Path(__file__).resolve().parents[1]

def test_manual_recovery_and_lifecycle():
    text=(ROOT/'src/vnvoice/main.py').read_text(encoding='utf-8')
    assert 'QTimer.singleShot(1500, self._video_offer_recovery)' not in text
    assert "restore_session.clicked.connect(self._video_offer_recovery)" in text
    assert 'source_form.addRow(restore_session)' in text
    assert 'app.lastWindowClosed.connect' in text
    assert 'app.aboutToQuit.connect' in text
    assert 'dialog.setAttribute(Qt.WA_QuitOnClose, False)' in text
    assert 'app.setQuitOnLastWindowClosed(False)' not in text

def test_gap_limit_and_skip_failed_second_pass(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*16000*30)
    class Model:
        calls=0
        def transcribe(self,*a,**kw):
            self.calls+=1
            return iter([]),None
    model=Model()
    progress=[]
    result=recover_gaps(model,p,[],'zh',30,{'beam_size':4},gate=lambda a:[(i*16000,i*16000+8000) for i in range(10)],fraction=.5,max_candidates=3,progress=lambda *x:progress.append(x))
    assert result==[] and model.calls==3
    assert progress[-1][0]==progress[-1][1]

def test_safe_environment_flag(tmp_path):
    import os,sys,subprocess
    code=f'import runpy,sys; sys.modules["vnvoice.main"]=None; runpy.run_path({str(ROOT/"run_vnvoice.py")!r},run_name="__main__")'
    subprocess.run([sys.executable,'-c',code],env=dict(os.environ,VNVOICE_DATA_DIR=str(tmp_path),VNVOICE_SAFE_START='1'),capture_output=True)
    assert 'safe=True' in (tmp_path/'logs/startup.log').read_text(encoding='utf-8')
