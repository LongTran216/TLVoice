import pytest
from vnvoice.production_runtime import ProjectLock, encoder_candidates

def test_lock_recovery(tmp_path):
    a=ProjectLock(tmp_path/'lock'); b=ProjectLock(tmp_path/'lock')
    a.acquire()
    try:
        with pytest.raises(RuntimeError): b.acquire()
    finally: a.release()
    b.acquire(); b.release()

def test_cpu_profiles():
    for mode,crf in [('quality','18'),('compact','27')]:
        args=list(encoder_candidates(mode,False))[0]
        assert 'libx264' in args and args[args.index('-crf')+1]==crf
