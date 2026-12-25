import threading, wave
import pytest
from vnvoice import audio_tools
from vnvoice.task_runtime import TaskRunner

def wav(path):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,8000,0,'NONE','not compressed'))
        f.writeframes(b'\x01\x00'*8000)

def test_audio_precancel_preserves_output(tmp_path):
    src=tmp_path/'a.wav'; wav(src)
    dst=tmp_path/'out.wav'; dst.write_bytes(b'old')
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError): audio_tools.concat_audio([src],dst,cancel=stop)
    assert dst.read_bytes()==b'old'

def test_changed_source_rejects_publication(tmp_path):
    src=tmp_path/'a.wav'; wav(src)
    dst=tmp_path/'out.wav'; dst.write_bytes(b'old')
    with pytest.raises(RuntimeError,match='thay đổi'):
        with audio_tools._staged_audio(dst,[src]) as staged:
            wav(staged); src.write_bytes(b'changed')
    assert dst.read_bytes()==b'old'

def test_cancel_before_commit(tmp_path):
    src=tmp_path/'a.wav'; wav(src)
    dst=tmp_path/'out.wav'; dst.write_bytes(b'old')
    stop=threading.Event()
    with pytest.raises(InterruptedError):
        with audio_tools._staged_audio(dst,[src],cancel=stop) as staged:
            wav(staged); stop.set()
    assert dst.read_bytes()==b'old'

def test_queued_cancel_persistent(tmp_path):
    r=TaskRunner(tmp_path/'jobs.db'); r.register('x',lambda *args:pytest.fail('ran cancelled task'))
    jid=r.submit('x',{}); r.cancel(jid)
    assert r.run(jid) is None and r.store.get(jid)['state']=='cancelled'

def test_running_cancel(tmp_path):
    r=TaskRunner(tmp_path/'jobs.db')
    def work(ctx,*args):
        ctx.checkpoint({'chunk':1},1,3); r.cancel(ctx.job_id); ctx.check_cancelled()
    r.register('x',work); jid=r.submit('x',{}); r.run(jid)
    assert r.store.get(jid)['state']=='cancelled'
    assert r.store.get(jid)['checkpoint']=={'chunk':1}
