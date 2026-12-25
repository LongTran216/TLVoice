import multiprocessing as mp
import time
import numpy as np
from vnvoice import speaker_embedding_cache as ec


def _worker(root, ready, start, queue):
    from pathlib import Path
    root = Path(root)
    ec.version = lambda _: 'test-engine'
    def factory(_):
        def infer(x):
            with (root/'calls').open('a') as f: f.write('infer\n')
            time.sleep(.3)
            return np.array([.125,.75],dtype=np.float32)
        return infer
    cache = ec.EmbeddingCache(root/'cache',root/'model',16000,1,factory)
    ready.put(True)
    assert start.wait(10)
    queue.put(list(cache(np.ones(24000,dtype=np.float32))))
    cache.close()


def test_single_flight(tmp_path, monkeypatch):
    monkeypatch.delenv('VNVOICE_DISABLE_SPEAKER_CACHE', raising=False)
    (tmp_path/'model').write_bytes(b'model')
    ctx = mp.get_context('spawn')
    ready, results, start = ctx.Queue(), ctx.Queue(), ctx.Event()
    workers = [ctx.Process(target=_worker,args=(str(tmp_path),ready,start,results)) for _ in range(2)]
    try:
        for p in workers: p.start()
        for p in workers: assert ready.get(timeout=15)
        start.set()
        assert [results.get(timeout=15) for _ in workers] == [[.125,.75]]*2
        for p in workers:
            p.join(10); assert p.exitcode == 0
        assert (tmp_path/'calls').read_text().splitlines()==['infer']
    finally:
        for p in workers:
            if p.is_alive(): p.terminate(); p.join()


def test_no_publish_without_lock(tmp_path, monkeypatch):
    from contextlib import contextmanager
    @contextmanager
    def unavailable(*a): yield False
    monkeypatch.setattr(ec,'evidence_lock',unavailable)
    monkeypatch.setattr(ec,'version',lambda _: 'test-engine')
    monkeypatch.delenv('VNVOICE_DISABLE_SPEAKER_CACHE', raising=False)
    model=tmp_path/'model'; model.write_bytes(b'model')
    cache=ec.EmbeddingCache(tmp_path/'cache',model,16000,1,lambda _:lambda x:[1.,2.])
    assert cache(np.ones(16))==[1.,2.]
    assert not list(tmp_path.glob('cache/*/evidence.json'))
