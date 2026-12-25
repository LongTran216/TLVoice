import os
import pytest
from vnvoice.autonomous import signature
from vnvoice.production_director import StageDirector


def test_same_size_restored_timestamp(tmp_path):
    p = tmp_path / 'captions.json'
    p.write_bytes(b'old')
    old = signature(p)
    st = p.stat()
    p.write_bytes(b'new')
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
    assert signature(p)[:3] == old[:3]
    assert signature(p) != old


def test_large_media_metadata_only(tmp_path):
    p = tmp_path / 'video.mp4'
    p.write_bytes(b'x' * (1024 * 1024 + 1))
    assert len(signature(p)) == 3


def setup(tmp_path):
    state = {'completed': {}}
    d = StageDirector(state, {'asr': (), 'clean': (), 'independent': (), 'export': ('asr', 'clean')})
    paths = {n: tmp_path / n for n in d.graph}
    def run(n, sig=signature):
        d.run(n, paths[n], lambda p:p.write_text(n), lambda p:None, check=lambda:None,
              signature=sig, persist=lambda:None, report=lambda n:None)
    return state, d, paths, run


def test_all_invalid_branches_removed(tmp_path):
    state, d, paths, run = setup(tmp_path)
    for n in paths: run(n)
    paths['asr'].unlink(); paths['clean'].unlink()
    persisted = []
    with pytest.raises(RuntimeError, match='asr, clean'):
        d.finalize(check=lambda:None, signature=signature, persist=lambda:persisted.append(set(state['completed'])))
    assert persisted == [{'independent'}]


def test_dependency_read_error_invalidates(tmp_path):
    state, d, paths, run = setup(tmp_path)
    for n in ('asr', 'clean', 'independent'): run(n)
    def unreadable(p):
        if p == paths['asr']: raise PermissionError('locked')
        return signature(p)
    with pytest.raises(RuntimeError, match='dependency changed'):
        run('export', unreadable)
    assert set(state['completed']) == {'clean', 'independent'}


def test_legacy_small_checkpoint_rebuilt(tmp_path):
    state, d, paths, run = setup(tmp_path)
    paths['asr'].write_text('old')
    state['completed']['asr'] = signature(paths['asr'])[:3]
    run('asr')
    assert paths['asr'].read_text() == 'asr'
    assert len(state['completed']['asr']) == 4
