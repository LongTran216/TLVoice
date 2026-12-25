import json
import pytest
from vnvoice.autonomous import Production
from vnvoice.batch_production import create_batch, run_batch, inspect_batch
from vnvoice.tts_memory import TTSMemoryPause


def test_memory_pause_stops_queue_and_resume_reuses_completed(tmp_path):
    sources = [tmp_path/f'{i}.mp4' for i in range(3)]
    for p in sources: p.write_bytes(b'source')
    queue = tmp_path/'batch.json'
    create_batch(queue, [Production(str(p), str(tmp_path), dub=False) for p in sources])
    calls = []
    def runner(config, **kw):
        calls.append(config.source)
        if config.source == str(sources[1]): raise TTSMemoryPause('RAM thấp')
        return config.source
    with pytest.raises(TTSMemoryPause): run_batch(queue, runner=runner)
    assert calls == [str(p) for p in sources[:2]]
    assert [r['state'] for r in inspect_batch(queue)] == ['completed','paused','queued']
    assert json.loads(queue.read_text())['jobs'][1]['pause_reason'] == 'memory'
    calls.clear()
    def resume(config, **kw):
        calls.append(config.source)
        return config.source
    assert run_batch(queue, runner=resume)['completed'] == 3
    assert calls == [str(p) for p in sources[1:]]
    assert 'pause_reason' not in json.loads(queue.read_text())['jobs'][1]


def test_invalid_manifest_rejected_before_execution(tmp_path):
    queue = tmp_path/'batch.json'
    queue.write_text(json.dumps({'version':1,'jobs':[{'config':{}},None]}))
    with pytest.raises(ValueError): run_batch(queue, runner=lambda *a,**kw: pytest.fail('executed'))
    assert json.loads(queue.read_text())['jobs'][0] == {'config':{}}


def test_retry_clears_stale_completion_metadata(tmp_path):
    source = tmp_path/'source.mp4'; source.write_bytes(b'a')
    queue = tmp_path/'batch.json'
    create_batch(queue,[Production(str(source),str(tmp_path),dub=False)])
    run_batch(queue,runner=lambda c,**kw:c.source)
    source.write_bytes(b'changed')
    def fail(c,**kw):
        row=json.loads(queue.read_text())['jobs'][0]
        assert row['state']=='running' and not row['output']
        assert not {'output_signature','input_signatures','config_signature'} & row.keys()
        raise RuntimeError('error')
    assert run_batch(queue,runner=fail)['failed']==1
