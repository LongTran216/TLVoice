import json
import threading
from pathlib import Path
import pytest
from vnvoice.autonomous import Production
from vnvoice.batch_production import create_batch, run_batch, inspect_batch, run_batch_gui
from vnvoice.resource_runtime import resource_warnings


def setup_batch(tmp_path):
    source = tmp_path/'source.mp4'; source.write_bytes(b'source')
    subs = tmp_path/'source.srt'; subs.write_text('first')
    output = tmp_path/'result.mp4'
    batch = tmp_path/'queue.json'
    create_batch(batch, [Production(str(source), str(tmp_path), str(subs), dub=False)])
    calls = []
    def runner(config, **kwargs):
        calls.append(config)
        output.write_bytes(b'output')
        return str(output)
    return batch, source, subs, output, runner, calls


def test_batch_reuse_and_changed_files(tmp_path):
    batch, source, subs, output, runner, calls = setup_batch(tmp_path)
    assert run_batch(batch, runner=runner)['completed'] == 1
    assert inspect_batch(batch)[0]['state'] == 'completed'
    run_batch(batch, runner=runner)
    assert len(calls) == 1
    for path in (source, subs, output):
        path.write_bytes(b'changed content')
        assert inspect_batch(batch)[0]['state'] == 'needs_review'
        assert run_batch(batch, runner=runner)['completed'] == 1
    assert len(calls) == 4


def test_batch_old_manifest_and_config_change(tmp_path):
    batch, _, _, _, runner, calls = setup_batch(tmp_path)
    run_batch(batch, runner=runner)
    state = json.loads(batch.read_text())
    del state['jobs'][0]['output_signature']
    batch.write_text(json.dumps(state))
    assert inspect_batch(batch)[0]['state'] == 'needs_review'
    run_batch(batch, runner=runner)
    state = json.loads(batch.read_text())
    state['jobs'][0]['config']['encoding'] = 'compact'
    batch.write_text(json.dumps(state))
    run_batch(batch, runner=runner)
    assert len(calls) == 3


def test_cancel_after_runner_does_not_claim_success(tmp_path):
    batch, _, _, _, runner, _ = setup_batch(tmp_path)
    cancel = threading.Event(); events = []
    def interrupted(config, **kwargs):
        output = runner(config, **kwargs); cancel.set(); return output
    with pytest.raises(InterruptedError):
        run_batch_gui(batch, cancel=cancel, runner=interrupted, progress=lambda *a: events.append(a))
    assert inspect_batch(batch)[0]['state'] == 'paused'
    assert not events or events[-1][0] < events[-1][1]


def test_partial_failure_details(tmp_path):
    batch, _, _, _, _, _ = setup_batch(tmp_path)
    def fail(*a, **kw): raise RuntimeError('test failure')
    with pytest.raises(RuntimeError, match='Chi tiết batch'):
        run_batch_gui(batch, runner=fail)
    assert inspect_batch(batch)[0]['error'] == 'test failure'


def test_mutated_source_during_batch(tmp_path):
    batch, source, _, _, runner, _ = setup_batch(tmp_path)
    def change(config, **kwargs):
        output = runner(config, **kwargs); source.write_bytes(b'new media'); return output
    assert run_batch(batch, runner=change)['failed'] == 1
    assert 'Nguồn thay đổi' in inspect_batch(batch)[0]['error']


def test_resource_advisories():
    assert resource_warnings(None, None) == []
    assert len(resource_warnings({'available': 2**30}, {'free': 2**30})) == 2
    assert len(resource_warnings({'available': 3*2**30}, {'free': 3*2**30})) == 1
    assert resource_warnings({'available': 8*2**30}, {'free': 8*2**30}) == []


def test_inspect_invalid_queue(tmp_path):
    p = tmp_path/'bad.json'; p.write_text('{"version":1,"jobs":null}')
    with pytest.raises(ValueError): inspect_batch(p)


