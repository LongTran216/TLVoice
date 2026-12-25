"""RC236 hardening: real crash injection, safe conflict recovery, worker containment."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace
import pytest


def _fixture(tmp_path, monkeypatch):
    from vnvoice import db, preferences
    monkeypatch.setattr(db, 'DB_PATH', tmp_path/'vnvoice.db')
    monkeypatch.setattr(preferences, 'SETTINGS_FILE', tmp_path/'settings.json')
    db.init_db()
    old = tmp_path/'old'; old.mkdir()
    new = tmp_path/'new'; new.mkdir()
    (old/'a.wav').write_bytes(b'a'*4096)
    (old/'b.wav').write_bytes(b'b'*4096)
    for name in ('a','b'):
        db.add_voice(name, str(old/(name+'.wav')))
    preferences.save_preferences(dict(voice_dir=str(old)))
    return db, preferences, old, new


CRASH = r'''
import os,sys
from pathlib import Path
from vnvoice import db, preferences, library_transaction as j
from vnvoice.voice_storage import migrate_voice_library
root=Path(sys.argv[1]); mode=sys.argv[2]
db.DB_PATH=root/'vnvoice.db'; preferences.SETTINGS_FILE=root/'settings.json'
if mode=='copy':
    def progress(*args): os._exit(71)
elif mode=='publish':
    progress=None
    def commit(*args): os._exit(72)
    j.commit=commit
elif mode=='committed':
    progress=None
    original=j.recover_locked
    calls=[0]
    def recover(**kw):
        calls[0]+=1
        if calls[0]>1: os._exit(73)
        return original(**kw)
    j.recover_locked=recover
else: raise AssertionError(mode)
migrate_voice_library(root/'new',progress=progress,preferences={'voice_dir':str(root/'new')})
'''


@pytest.mark.parametrize('mode,code', [('copy',71),('publish',72),('committed',73)])
def test_real_abrupt_exit_and_restart(tmp_path,monkeypatch,mode,code):
    from vnvoice import library_transaction as j
    db,prefs,old,new=_fixture(tmp_path,monkeypatch)
    env=dict(os.environ, VNVOICE_DATA_DIR=str(tmp_path))
    proc=subprocess.run([sys.executable,'-c',CRASH,str(tmp_path),mode],env=env,timeout=20)
    assert proc.returncode==code
    with db.connect() as conn:
        assert conn.execute('SELECT state FROM voice_copy_intent').fetchone()[0]==('committed' if mode=='committed' else 'pending')
    assert j.recover_voice_transactions()==1
    assert j.recover_voice_transactions()==0
    assert len(list(old.glob('*.wav')))==2
    assert not list(new.glob('.vnvoice-migration-*'))
    if mode=='committed':
        assert prefs.load_preferences()['voice_dir']==str(new)
        assert all(Path(v['reference_path']).parent==new for v in db.list_voices())
        assert all((new/p.name).read_bytes()==p.read_bytes() for p in old.glob('*.wav'))
    else:
        assert prefs.load_preferences()['voice_dir']==str(old)
        assert all(Path(v['reference_path']).parent==old for v in db.list_voices())
        assert not list(new.iterdir())


def test_recovery_preserves_replaced_file_and_registered_target(tmp_path,monkeypatch):
    from vnvoice import library_transaction as j
    db,prefs,old,new=_fixture(tmp_path,monkeypatch)
    env=dict(os.environ,VNVOICE_DATA_DIR=str(tmp_path))
    assert subprocess.run([sys.executable,'-c',CRASH,str(tmp_path),'publish'],env=env,timeout=20).returncode==72
    (new/'a.wav').unlink(); (new/'a.wav').write_bytes(b'external replacement')
    db.add_voice('registered',str(new/'b.wav'))
    assert j.recover_voice_transactions()==1
    assert (new/'a.wav').read_bytes()==b'external replacement'
    assert (new/'b.wav').read_bytes()==b'b'*4096
    assert all(p.exists() for p in old.glob('*.wav'))


def test_settings_conflict_never_overwrites_and_explicit_resolution(tmp_path,monkeypatch):
    from vnvoice import library_transaction as j
    db,prefs,old,new=_fixture(tmp_path,monkeypatch)
    env=dict(os.environ,VNVOICE_DATA_DIR=str(tmp_path))
    assert subprocess.run([sys.executable,'-c',CRASH,str(tmp_path),'committed'],env=env,timeout=20).returncode==73
    prefs.save_preferences({'voice_dir':str(old),'theme':'light'})
    before=prefs.SETTINGS_FILE.read_bytes()
    assert j.recover_voice_transactions() is None
    assert prefs.SETTINGS_FILE.read_bytes()==before
    with j.library_lock():
        assert j.recover_locked(keep_current=True)==1
    assert prefs.SETTINGS_FILE.read_bytes()==before
    assert all(Path(v['reference_path']).parent==new for v in db.list_voices())


def test_offline_destination_keeps_intent(tmp_path,monkeypatch):
    from vnvoice import library_transaction as j
    db,prefs,old,new=_fixture(tmp_path,monkeypatch)
    env=dict(os.environ,VNVOICE_DATA_DIR=str(tmp_path))
    assert subprocess.run([sys.executable,'-c',CRASH,str(tmp_path),'copy'],env=env,timeout=20).returncode==71
    moved=new.with_name('offline');new.rename(moved)
    assert j.recover_voice_transactions() is None
    moved.rename(new)
    assert j.recover_voice_transactions()==1
    assert not list(new.iterdir())


@pytest.mark.parametrize('fail',[False,True])
def test_managed_process_attach_before_use_and_fail_closed(monkeypatch,fail):
    from vnvoice import managed_process as m
    events=[]
    class FakeJob:
        def __init__(self): events.append('create')
        def attach_and_resume(self,proc):
            events.append('attach')
            if fail: raise OSError('test failure')
        def close(self): events.append('close')
    class Proc:
        stopped=False
        def poll(self): return 0 if self.stopped else None
        def kill(self): self.stopped=True;events.append('kill')
        def wait(self,timeout): events.append('wait')
    def spawn(*a,**kw):
        assert kw['creationflags'] & 4
        events.append('spawn');return Proc()
    monkeypatch.setattr(m,'_on_windows',lambda:True)
    monkeypatch.setattr(m,'_WindowsJob',FakeJob)
    monkeypatch.setattr(m.subprocess,'Popen',spawn)
    if fail:
        with pytest.raises(RuntimeError,match='Job Object'):
            with m.managed_popen(['fake']): pytest.fail('uncontained execution')
        assert events==['create','spawn','attach','close','kill','wait']
    else:
        with m.managed_popen(['fake']): events.append('use')
        assert events==['create','spawn','attach','use','close','kill','wait']


def test_managed_process_real_cancel():
    from vnvoice.managed_process import managed_popen
    with managed_popen([sys.executable,'-c','import time; time.sleep(60)']) as proc:
        assert proc.poll() is None
    assert proc.poll() is not None


@pytest.mark.skipif(os.name!='nt', reason='requires real Windows Job Objects')
def test_windows_job_kills_worker_and_descendant_after_parent_exit(tmp_path):
    import psutil
    ready=tmp_path/'pids.json'
    child="import json,os,subprocess,sys,time; from pathlib import Path; p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']); Path(sys.argv[1]).write_text(json.dumps([os.getpid(),p.pid])); time.sleep(60)"
    supervisor="import sys,time; from vnvoice.managed_process import managed_popen; exec('with managed_popen([sys.executable,\"-c\",sys.argv[1],sys.argv[2]]):\\n time.sleep(60)')"
    parent=subprocess.Popen([sys.executable,'-c',supervisor,child,str(ready)])
    children=[]
    try:
        deadline=time.monotonic()+15
        while not ready.exists() and parent.poll() is None and time.monotonic()<deadline: time.sleep(.05)
        assert ready.exists()
        children=[psutil.Process(pid) for pid in json.loads(ready.read_text())]
        parent.kill();parent.wait(timeout=10)
        _,alive=psutil.wait_procs(children,timeout=10)
        assert not alive
    finally:
        if parent.poll() is None: parent.kill();parent.wait(timeout=10)
        for child in children:
            if child.is_running(): child.kill()


def test_frozen_speaker_worker_and_probe_dispatch(tmp_path,monkeypatch):
    from vnvoice import worker_entry, speaker_diarization as d, speaker_worker, speaker_probe
    request=tmp_path/'request.json';request.write_text('{}')
    monkeypatch.setattr(sys,'frozen',True,raising=False)
    assert worker_entry.worker_command('speaker',request)[1:]==['--vnvoice-worker','speaker',str(request)]
    calls=[]
    def guarded(cmd,**kwargs):
        assert cmd[1:3]==['--vnvoice-worker','speaker_probe']
        assert json.loads(Path(cmd[3]).read_text())=={'engine':'sherpa_onnx'}
        calls.append('probe')
    monkeypatch.setattr(d,'_run_guarded',guarded)
    assert d.verify_engine('sherpa_onnx') and calls==['probe']
    monkeypatch.setattr(speaker_worker,'main',lambda:17)
    monkeypatch.setattr(speaker_probe,'main',lambda:19)
    assert worker_entry.dispatch_worker(['app','--vnvoice-worker','speaker',str(request)])==17
    assert worker_entry.dispatch_worker(['app','--vnvoice-worker','speaker_probe',str(request)])==19


@pytest.mark.parametrize('source_changed',[False,True])
def test_missing_committed_copy_is_repaired_only_from_verified_bytes(tmp_path,monkeypatch,source_changed):
    from vnvoice import library_transaction as j
    db,prefs,old,new=_fixture(tmp_path,monkeypatch)
    env=dict(os.environ,VNVOICE_DATA_DIR=str(tmp_path))
    assert subprocess.run([sys.executable,'-c',CRASH,str(tmp_path),'committed'],env=env,timeout=20).returncode==73
    # Simulate a lost directory entry plus loss of the stage, not a power-cycle.
    import shutil
    for stage in new.glob('.vnvoice-migration-*'): shutil.rmtree(stage)
    (new/'a.wav').unlink()
    if source_changed: (old/'a.wav').write_bytes(b'changed')
    if source_changed:
        assert j.recover_voice_transactions() is None
        assert not (new/'a.wav').exists()
        assert (old/'a.wav').read_bytes()==b'changed'
        with db.connect() as conn: assert conn.execute('SELECT COUNT(*) FROM voice_copy_intent').fetchone()[0]==1
    else:
        assert j.recover_voice_transactions()==1
        assert (new/'a.wav').read_bytes()==b'a'*4096
        assert prefs.load_preferences()['voice_dir']==str(new)
        assert not list(new.glob('.vnvoice-migration-*'))
