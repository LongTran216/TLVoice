"""Offline translation identity, warm model fingerprints and checkpoint lifecycle."""
import json
import os
import time
from dataclasses import replace
from threading import Event
from types import SimpleNamespace

import pytest

from vnvoice import local_ai_runtime as rt, local_translation as lt
from vnvoice import decoded_audio_cache as raw, source_digest_memo as memo
from vnvoice import smart_translation as st
from vnvoice.video_tools import Cue


@pytest.fixture
def artifacts(tmp_path, monkeypatch):
    root = tmp_path / 'app'
    for path, data in ((rt.model_path(root), b'model'), (rt.executable(root), b'exe'),
                       (rt.executable(root).parent / 'runtime.dll', b'dll')):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    monkeypatch.setattr(memo, '_entries', memo.OrderedDict())
    monkeypatch.setattr(rt, 'ROOT', root)
    monkeypatch.setattr(rt, 'ready', lambda: False)
    return root


def test_warm_hash_skips_unchanged_artifacts(artifacts, monkeypatch):
    calls = []
    original = raw.digest
    def count(path, cancel):
        calls.append(path.name)
        return original(path, cancel)
    monkeypatch.setattr(raw, 'digest', count)
    monkeypatch.setattr(memo, 'change_token', lambda p: p.stat().st_ctime_ns)
    a = rt.CheckpointIdentity(artifacts)
    b = rt.CheckpointIdentity(artifacts)
    assert a.key == b.key and len(calls) == 3
    (rt.executable(artifacts).parent / 'runtime.dll').write_bytes(b'new dll')
    c = rt.CheckpointIdentity(artifacts)
    assert c.key != b.key and len(calls) == 4


def test_unavailable_change_token_rehashes(artifacts, monkeypatch):
    calls = []
    original = raw.digest
    def count(path, cancel):
        calls.append(path)
        return original(path, cancel)
    monkeypatch.setattr(raw, 'digest', count)
    monkeypatch.setattr(memo, 'change_token', lambda p: None)
    assert rt.CheckpointIdentity(artifacts).key == rt.CheckpointIdentity(artifacts).key
    assert len(calls) == 6


def test_change_token_detects_restored_metadata(artifacts, monkeypatch):
    from vnvoice import cache_eviction
    model = rt.model_path(artifacts)
    stamps = {p: cache_eviction.fingerprint(p) for p in (model, rt.executable(artifacts), rt.executable(artifacts).parent / 'runtime.dll')}
    token = [1]
    monkeypatch.setattr(cache_eviction, 'fingerprint', lambda p: stamps[p])
    monkeypatch.setattr(memo, 'change_token', lambda p: token[0] if p == model else 1)
    old = rt.CheckpointIdentity(artifacts)
    model.write_bytes(b'other')
    token[0] += 1
    with pytest.raises(RuntimeError): old.check()
    assert rt.CheckpointIdentity(artifacts).key != old.key


def test_cancel_on_warm_identity(artifacts, monkeypatch):
    rt.CheckpointIdentity(artifacts)
    event = Event(); event.set()
    with pytest.raises(InterruptedError): rt.CheckpointIdentity(artifacts, event)


@pytest.fixture
def local(monkeypatch, tmp_path):
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path))
    state = SimpleNamespace(calls=[], starts=0, identity='model-a', valid=True)
    def verify():
        if not state.valid: raise RuntimeError('model changed')
    monkeypatch.setattr(rt, 'prepare_checkpoint', lambda opts: SimpleNamespace(key=state.identity, check=verify))
    class Session:
        def __init__(self, cancel): self.started = False
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def ensure_started(self):
            if not self.started: state.starts += 1; self.started = True
            return self
        def request(self, fn, *args): return fn(*args)
    monkeypatch.setattr(rt, 'ManagedSession', Session)
    def request(payload):
        rows = json.loads(payload['contents'][0]['parts'][0]['text'])['lines']
        state.calls.append(rows)
        return json.dumps({'translations': [{'id':r['id'], 'text':'Dịch '+r['text']} for r in rows]})
    monkeypatch.setattr(lt, 'request_translation', request)
    return state


def test_style_edit_reuses_local_translation_and_preserves_new_metadata(local):
    source = [Cue(0, 1000, '你好', speaker='A')]
    first = lt.local_translate_cues(source, 'zh', 'vi', reuse_completed=True)
    styled = [replace(source[0], x=100, y=200, karaoke=True)]
    second = lt.local_translate_cues(styled, 'zh', 'vi', reuse_completed=True)
    assert second == [replace(styled[0], text=first[0].text)]
    assert len(local.calls) == local.starts == 1


@pytest.mark.parametrize('field,value', [('text','再见'),('speaker','B'),('start_ms',10),('end_ms',1100)])
def test_changed_language_input_requires_inference(local, field, value):
    source = [Cue(0, 1000, '你好', speaker='A')]
    lt.local_translate_cues(source, 'zh', 'vi', reuse_completed=True)
    lt.local_translate_cues([replace(source[0], **{field:value})], 'zh', 'vi', reuse_completed=True)
    assert len(local.calls) == 2


def test_web_exchange_still_checks_presentation_digest():
    source = [Cue(0, 1000, '你好')]
    styled = [replace(source[0], karaoke=True)]
    assert st.fingerprint(source) != st.fingerprint(styled)
    bundle = {'source_digest':st.fingerprint(source), 'translations':[{'id':0,'text':'Chào'}]}
    with pytest.raises(ValueError): st.import_bundle(styled, json.dumps(bundle))


def test_completed_read_does_not_extend_ttl(local, tmp_path):
    source = [Cue(0,1000,'你好')]
    lt.local_translate_cues(source,'zh','vi',reuse_completed=True)
    path = next(tmp_path.rglob('local_translation_checkpoints/*.json'))
    six_days_ago = time.time_ns() - 6*86400*10**9
    os.utime(path, ns=(six_days_ago,six_days_ago))
    stamp = path.stat().st_mtime_ns
    lt.local_translate_cues(source,'zh','vi',reuse_completed=True)
    assert path.stat().st_mtime_ns == stamp and len(local.calls)==1


def test_model_change_from_final_progress_never_marks_completed(local,tmp_path):
    seen = 0
    def progress(done,total,msg):
        nonlocal seen
        if done == total:
            seen += 1
            if seen == 2: local.valid = False
    with pytest.raises(RuntimeError,match='model changed'):
        lt.local_translate_cues([Cue(0,1000,'你好')],'zh','vi',progress=progress,reuse_completed=True)
    checkpoint = json.loads(next(tmp_path.rglob('local_translation_checkpoints/*.json')).read_text())
    assert not checkpoint['completed']


def test_local_input_snapshot_isolated_from_progress_edits(local):
    source = [Cue(0,1000,'你好',speaker='A')]
    def progress(done,total,msg):
        if done == 0:
            source[0].text = '再见'
            source[0].speaker = 'B'
    result = lt.local_translate_cues(source,'zh','vi',progress=progress)
    assert result[0].text == 'Dịch 你好' and result[0].speaker == 'A'
    assert local.calls[0][0]['text'] == '你好'


def test_initial_progress_cancellation_skips_model_hash(local, monkeypatch):
    event = Event()
    def prepare(*args): pytest.fail('cancelled before model identity')
    monkeypatch.setattr(rt,'prepare_checkpoint',prepare)
    with pytest.raises(InterruptedError):
        lt.local_translate_cues([Cue(0,1000,'你好')],'zh','vi',cancel=event,progress=lambda *a:event.set())
