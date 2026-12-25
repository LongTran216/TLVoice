import io
import pytest
from vnvoice import media_compatibility as mc, asr_runtime
from vnvoice.media_decode_diagnostics import inspect_log
from test_rc22_media_recovery import fake_decoder

@pytest.mark.parametrize('log', ['partial file', '[aac @ 123] Reserved SBR\npartial file'])
def test_audit_refuses_partial(tmp_path, monkeypatch, log):
    src = tmp_path/'source.mp4'; src.write_bytes(b'original')
    monkeypatch.setattr(mc, '_run', lambda *a: log)
    with pytest.raises(RuntimeError, match='tải lại'): mc.audit_source_audio(src)

@pytest.mark.parametrize('logs', [[(0,'partial file',16000)],[(1,'[aac @ 123] Reserved SBR\npartial file',0)],[(1,'Reserved SBR',0),(0,'partial file',16000)]])
def test_extract_preserves_output(tmp_path, monkeypatch, logs):
    src = tmp_path/'source.mp4'; src.write_bytes(b'original')
    dst = tmp_path/'out.wav'; dst.write_bytes(b'old')
    calls = fake_decoder(monkeypatch, logs)
    with pytest.raises(RuntimeError, match='tải lại'): asr_runtime.extract_audio(src,dst)
    assert dst.read_bytes()==b'old' and len(calls)==len(logs)

def test_middle_and_chunk_boundary():
    log=io.BytesIO(b'x'*65530+b'partial file'+b'x'*90000)
    assert 'partial file' in inspect_log(log)

def test_real_truncated_mp4(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('ffmpeg unavailable')
    src=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=128x96:rate=15','-f','lavfi','-i','sine=frequency=440','-t','3','-c:v','mpeg4','-c:a','aac','-movflags','+faststart',str(src)],check=True)
    assert not mc.audit_source_audio(src)['sbr_warning']
    dst=tmp_path/'out.wav'; asr_runtime.extract_audio(src,dst)
    old=dst.read_bytes(); data=src.read_bytes(); src.write_bytes(data[:len(data)//2])
    with pytest.raises(RuntimeError): mc.audit_source_audio(src)
    with pytest.raises(RuntimeError): asr_runtime.extract_audio(src,dst)
    assert dst.read_bytes()==old
