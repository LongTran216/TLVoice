import os
import subprocess
import sys
import time
from threading import Event
from pathlib import Path
import pytest
from vnvoice.evidence_lock import evidence_lock


def test_real_process_single_flight(tmp_path):
    (tmp_path/'wav').write_bytes(b'audio')
    (tmp_path/'model').write_bytes(b'model')
    script = '''
import sys, time
from pathlib import Path
from vnvoice import resource_runtime as r
from vnvoice.asr_evidence_cache import evidence
from vnvoice.video_tools import Cue
r.memory_snapshot=lambda:None
p=Path(sys.argv[1])
def compute():
    with (p/'calls').open('a') as f: f.write('call\\n')
    time.sleep(.8)
    return [dict(row=1,reference_text='test',event='speech')]
assert evidence(p/'wav',[Cue(0,1000,'test')],[0],'sensevoice','zh',p/'model',compute,checkpoint_dir=p/'cache')[0]['reference_text']=='test'
'''
    processes=[subprocess.Popen([sys.executable,'-c',script,str(tmp_path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(2)]
    try:
        for p in processes:
            out,err=p.communicate(timeout=20)
            assert p.returncode==0,(out,err)
        assert (tmp_path/'calls').read_text()=='call\n'
    finally:
        for p in processes:
            if p.poll() is None: p.kill(); p.wait()


def test_lock_wait_cancel_and_timeout(tmp_path):
    import threading
    token=Event()
    with evidence_lock(tmp_path,'ab'*32) as locked:
        assert locked
        with evidence_lock(tmp_path,'ab'*32,timeout=.15) as acquired:
            assert not acquired  # optional cache timeout: compute without publishing
        timer=threading.Timer(.15,token.set); timer.start()
        try:
            with pytest.raises(InterruptedError):
                with evidence_lock(tmp_path,'ab'*32,token): pass
        finally: timer.join()
    with evidence_lock(tmp_path,'ab'*32) as locked: assert locked


def test_lock_symlink_refuses(tmp_path):
    outside=tmp_path/'other'; outside.mkdir()
    root=tmp_path/'cache'; root.mkdir()
    try: (root/'.locks').symlink_to(outside,target_is_directory=True)
    except OSError: pytest.skip('symlink unavailable')
    with evidence_lock(root,'ab'*32) as locked: assert not locked
    assert not list(outside.iterdir())


def test_portable_turbo_requires_same_snapshot_and_local_assets(tmp_path):
    import importlib.util
    spec=importlib.util.spec_from_file_location('verify_portable',Path(__file__).resolve().parents[1]/'portable_build/verify_portable.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    root=tmp_path/'dist'; hub=root/'models/hf_home/hub/models--pnnbao-ump--VieNeu-TTS-v3-Turbo/snapshots'
    a=hub/'a'; b=hub/'b'; a.mkdir(parents=True); b.mkdir()
    (a/'vieneu_prefill.onnx').write_bytes(b'fake')
    (b/'vieneu_decode_step.onnx').write_bytes(b'fake')
    assert not mod.vieneu_turbo_inventory(root)
    (a/'vieneu_decode_step.onnx').write_bytes(b'fake')
    assert mod.vieneu_turbo_inventory(root)
    (a/'vieneu_decode_step.onnx').unlink()
    outside=tmp_path/'outside.onnx';outside.write_bytes(b'fake')
    try: (a/'vieneu_decode_step.onnx').symlink_to(outside)
    except OSError: return
    assert not mod.vieneu_turbo_inventory(root)
