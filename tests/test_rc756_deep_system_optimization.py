import threading
from concurrent.futures import ThreadPoolExecutor
import pytest
from vnvoice import source_digest_memo as memo, decoded_audio_cache as pcm


def test_concurrent_digest_single_flight(tmp_path, monkeypatch):
    p = tmp_path / 'source'; p.write_bytes(b'a' * 1048576)
    monkeypatch.setattr(memo, 'change_token', lambda _: 123)
    entered, release = threading.Event(), threading.Event()
    calls = []
    def digest(path, cancel):
        calls.append(path); entered.set(); assert release.wait(5)
        return pcm.digest(path, cancel)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(memo.memoized_digest, p, pcm.source_signature, digest, pcm.check, None) for _ in range(4)]
        try: assert entered.wait(5)
        finally: release.set()
        results = [f.result(timeout=5) for f in futures]
    assert len(calls) == 1
    assert len({r[0] for r in results}) == 1
    assert sum(r[1] for r in results) == 3


def test_cancel_waiter_and_release_after_error(tmp_path, monkeypatch):
    p = tmp_path / 'source'; p.write_bytes(b'abc')
    monkeypatch.setattr(memo, 'change_token', lambda _: 123)
    entered, release, stop = threading.Event(), threading.Event(), threading.Event()
    def broken(path, cancel):
        entered.set(); assert release.wait(5); raise ValueError('failure')
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(memo.memoized_digest, p, pcm.source_signature, broken, pcm.check, None)
        try:
            assert entered.wait(5)
            second = pool.submit(memo.memoized_digest, p, pcm.source_signature, pcm.digest, pcm.check, stop)
            stop.set()
            with pytest.raises(InterruptedError): second.result(timeout=5)
        finally: release.set()
        with pytest.raises(ValueError): first.result(timeout=5)
    assert not memo.memoized_digest(p, pcm.source_signature, pcm.digest, pcm.check, None)[1]


def test_concurrent_without_change_token_still_hashes(tmp_path, monkeypatch):
    p = tmp_path / 'source'; p.write_bytes(b'abc')
    monkeypatch.setattr(memo, 'change_token', lambda _: None)
    calls = []
    def digest(path, cancel):
        calls.append(path)
        return pcm.digest(path, cancel)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(memo.memoized_digest, p, pcm.source_signature, digest, pcm.check, None) for _ in range(4)]
        results = [f.result(timeout=5) for f in futures]
    assert len(calls) == 4
    assert not any(r[1] for r in results)


def test_waiter_checks_new_content(tmp_path, monkeypatch):
    p = tmp_path / 'source'; p.write_bytes(b'old')
    monkeypatch.setattr(memo, 'change_token', lambda _: 123)
    entered, release = threading.Event(), threading.Event()
    def digest(path, cancel):
        result = pcm.digest(path, cancel)
        entered.set(); assert release.wait(5)
        return result
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(memo.memoized_digest, p, pcm.source_signature, digest, pcm.check, None)
        try:
            assert entered.wait(5)
            second = pool.submit(memo.memoized_digest, p, pcm.source_signature, pcm.digest, pcm.check, None)
            p.write_bytes(b'new content')
        finally: release.set()
        with pytest.raises(RuntimeError): first.result(timeout=5)
        assert second.result(timeout=5) == (pcm.digest(p, None), False)
