import threading
from pathlib import Path
import numpy as np
import pytest
import soundfile as sf
from vnvoice.voice_reference_quality import prepare_reference, reference_signature, inspect_reference_deep


def test_prepare_preserves_source_and_internal_pause(tmp_path):
    p=tmp_path/'original.wav'; out=tmp_path/'prepared.wav'; rate=16000
    tone=.03*np.sin(np.arange(rate)*.13)
    sf.write(p,np.concatenate([np.zeros(rate),tone,np.zeros(rate),tone,np.zeros(rate)]),rate)
    original=p.read_bytes()
    r=prepare_reference(p,out)
    assert p.read_bytes()==original and 3.1<r['quality']['duration']<3.4
    assert 1<r['gain']<=3 and r['quality']['near_clip_fraction']==0
    assert r['trim_start_ms']>=850 and r['trim_end_ms']>=850
    with pytest.raises(FileExistsError): prepare_reference(p,out)
    with pytest.raises(ValueError): prepare_reference(p,p)


def test_silent_cancel_and_oversize(tmp_path):
    p=tmp_path/'silent.wav'; out=tmp_path/'out.wav'; sf.write(p,np.zeros(16000),16000)
    with pytest.raises(ValueError): prepare_reference(p,out)
    e=threading.Event(); e.set()
    with pytest.raises(InterruptedError): prepare_reference(p,out,cancel=e)
    sf.write(p,np.zeros(31*16000),16000)
    with pytest.raises(ValueError): prepare_reference(p,out)
    assert not out.exists()


def test_signature_changes(tmp_path):
    p=tmp_path/'source.wav'; p.write_bytes(b'a'); old=reference_signature(p); p.write_bytes(b'ab'); assert reference_signature(p)!=old


def test_transcript_without_reference(tmp_path,monkeypatch):
    from vnvoice import model_manager,subtitle_ai
    from vnvoice.video_tools import Cue
    p=tmp_path/'sample.wav'; sf.write(p,.2*np.sin(np.arange(64000)*.13),16000)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a: {'ready':True})
    monkeypatch.setattr(subtitle_ai,'transcribe_video',lambda *a,**kw:[Cue(0,1000,'Xin chào')])
    r=inspect_reference_deep(p,recognize=True)
    assert r['recognized']=='Xin chào' and 'transcript_cer' not in r


def test_workspace_hooks():
    s=(((Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text() + (Path(__file__).resolve().parents[1]/'src/vnvoice/main_widgets.py').read_text()) + (Path(__file__).resolve().parents[1]/'src/vnvoice/main_widgets.py').read_text())
    assert 'class _CloneWorkspace' in s and 'QBoxLayout.TopToBottom' in s
    assert 'self._clone_signature() != signature' in s
    assert 'self.clone_transcript.setPlainText' in s
    assert 'self.clone_listen_btn.setEnabled' in s


def test_registration_failure_preserves_existing(tmp_path,monkeypatch):
    from vnvoice import service, preferences
    p=tmp_path/'source.wav'; p.write_bytes(b'new')
    directory=tmp_path/'voices'; directory.mkdir(); old=directory/'Voice.wav'; old.write_bytes(b'old')
    monkeypatch.setattr(preferences,'load_preferences',lambda:{'voice_dir':str(directory)})
    monkeypatch.setattr(service,'list_voices',lambda:[])
    def fail(*a): raise RuntimeError('model failed')
    monkeypatch.setattr(service.engine,'enroll_voice',fail)
    with pytest.raises(RuntimeError): service.register_voice('Voice',str(p))
    assert old.read_bytes()==b'old' and len(list(directory.iterdir()))==1
    monkeypatch.setattr(service.engine,'enroll_voice',lambda *a:True)
    monkeypatch.setattr(service,'add_voice',fail)
    with pytest.raises(RuntimeError): service.register_voice('Voice',str(p))
    assert old.read_bytes()==b'old' and len(list(directory.iterdir()))==1
    monkeypatch.setattr(service,'add_voice',lambda *a:None)
    assert service.register_voice('Voice',str(p))==str(old) and old.read_bytes()==b'new'
