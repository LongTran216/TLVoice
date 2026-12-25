import io
import os
import pytest
from vnvoice import asr_runtime, media_compatibility as mc
from vnvoice.media_decode_diagnostics import inspect_log, aac_recovery_allowed
from test_rc22_media_recovery import fake_decoder

@pytest.mark.parametrize('marker', ['illegal icc', 'PS bits actually read', 'env_facs_q'])
def test_middle_warning_and_retry(marker, monkeypatch, tmp_path):
    log='x'*65530+marker+'x'*90000
    assert aac_recovery_allowed(inspect_log(io.BytesIO(log.encode())))
    source=tmp_path/'src.mp4'; source.write_bytes(b'media')
    calls=fake_decoder(monkeypatch, [(1,log,0),(0,'',16000)])
    assert asr_runtime.extract_audio(source,tmp_path/'out.wav')['recovered']
    assert len(calls)==2

@pytest.mark.parametrize('failure',['disk full','permission denied','error writing trailer'])
def test_output_failure_not_retried(failure, monkeypatch, tmp_path):
    source=tmp_path/'src.mp4'; source.write_bytes(b'media')
    target=tmp_path/'out.wav'; target.write_bytes(b'old')
    calls=fake_decoder(monkeypatch,[(1,'Reserved SBR\n'+'x'*20000+failure+'x'*20000,0)])
    with pytest.raises(RuntimeError): asr_runtime.extract_audio(source,target)
    assert len(calls)==1 and target.read_bytes()==b'old'

def test_audit_classifies_ps(tmp_path, monkeypatch):
    source=tmp_path/'src.mp4'; source.write_bytes(b'media')
    monkeypatch.setattr(mc,'_run',lambda *args:'Expected to read 54 PS bits actually read 73.')
    assert mc.audit_source_audio(source)['aac_warnings']==['ps bits actually read']

def test_normalize_rejects_hardlink(tmp_path):
    source=tmp_path/'src.mp4'; source.write_bytes(b'media')
    target=tmp_path/'out.mp4'; os.link(source,target)
    with pytest.raises(ValueError,match='ghi đè'): mc.normalize_video_audio(source,target)
    assert target.samefile(source)

def test_recovery_output_failure_preserves_old(tmp_path, monkeypatch):
    source=tmp_path/'src.mp4'; source.write_bytes(b'media')
    target=tmp_path/'out.wav'; target.write_bytes(b'old')
    calls=fake_decoder(monkeypatch,[(1,'illegal icc',0),(0,'error writing trailer',16000)])
    with pytest.raises(RuntimeError,match='phục hồi AAC'): asr_runtime.extract_audio(source,target)
    assert len(calls)==2 and target.read_bytes()==b'old'
