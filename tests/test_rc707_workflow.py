import pytest
from vnvoice.production_director import StageDirector
from vnvoice.autonomous import signature


def setup(tmp_path):
    state = {'completed': {}}
    d = StageDirector(state, {'asr': (), 'clean': (), 'export': ('asr', 'clean')})
    paths = {n: tmp_path/n for n in d.graph}
    def run(n):
        d.run(n, paths[n], lambda p: p.write_text(n), lambda p: None,
              check=lambda: None, signature=signature, persist=lambda: None, report=lambda n: None)
    def finish(check=lambda: None):
        return d.finalize(check=check, signature=signature, persist=lambda: None)
    return state, paths, run, finish


def test_complete(tmp_path):
    state, paths, run, finish = setup(tmp_path)
    for n in paths: run(n)
    assert finish()['stage_count'] == 3
    assert finish()['scope'] == 'artifact_integrity_not_semantic_accuracy'


def test_missing(tmp_path):
    state, paths, run, finish = setup(tmp_path)
    run('asr')
    with pytest.raises(RuntimeError, match='Incomplete'): finish()

@pytest.mark.parametrize('delete', [True, False])
def test_changed_branch(tmp_path, delete):
    state, paths, run, finish = setup(tmp_path)
    for n in paths: run(n)
    if delete: paths['clean'].unlink()
    else: paths['clean'].write_text('changed')
    with pytest.raises(RuntimeError, match='changed'): finish()
    assert set(state['completed']) == {'asr'}


def test_cancel(tmp_path):
    state, paths, run, finish = setup(tmp_path)
    for n in paths: run(n)
    def stop(): raise InterruptedError()
    with pytest.raises(InterruptedError): finish(stop)
