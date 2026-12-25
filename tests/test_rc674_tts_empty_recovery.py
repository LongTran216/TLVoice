import numpy as np
import pytest
import soundfile as sf

from vnvoice import engine, resource_runtime, tts_idle, tts_memory

@pytest.fixture
def harness(tmp_path, monkeypatch):
    state = {"loads": 0, "closed": 0, "calls": [], "results": [], "available": 10*2**30}
    monkeypatch.setattr(resource_runtime, "memory_snapshot", lambda: {"available": state["available"], "total": 16*2**30})
    e = engine.VieNeuEngine(reference_reuse=False, use_calibration=False)
    class SDK:
        def infer(self, text, **kwargs):
            state["calls"].append((text, kwargs.copy()))
            item = state["results"].pop(0)
            return item() if callable(item) else item
        def save(self, audio, path):
            sf.write(path, audio, 24000)
        def close(self):
            state["closed"] += 1
    def create(threads):
        state["loads"] += 1
        return SDK()
    monkeypatch.setattr(e, "_create_sdk", create)
    yield e, state, tmp_path
    with resource_runtime.MODEL_LOCK:
        tts_idle.release(e)

@pytest.mark.parametrize("empty", [None, np.array([], dtype="float32")])
def test_recovers_exact_request_once(harness, empty):
    e, s, tmp = harness
    s["results"] = [empty, np.ones(800, dtype="float32")*.1]
    ref = tmp/"ref.wav"
    ref.write_bytes(b"reference")
    out = tmp/"out.wav"
    e.synthesize("Xin chào.", str(out), reference_audio=str(ref))
    assert s["loads"] == 2 and s["closed"] == 1
    assert s["calls"][0] == s["calls"][1]
    assert sf.info(out).frames == 800
    assert e.performance_status()["empty_recovered"] == 1
    assert e.performance_status()["infer_calls"] == 2

def test_persistent_empty_preserves_output(harness):
    e, s, tmp = harness
    s["results"] = [None, None]
    out = tmp/"out.wav"; out.write_bytes(b"existing")
    with pytest.raises(engine.EmptySynthesisAudio, match="Đã thử lại một lần"):
        e.synthesize("Xin chào.", str(out), voice="voice")
    assert s["loads"] == 2 and len(s["calls"]) == 2 and not e.ready
    assert out.read_bytes() == b"existing"

def test_no_retry_when_memory_pressure(harness):
    e, s, tmp = harness
    def pressure():
        s["available"] = 900*2**20
        return None
    s["results"] = [pressure]
    with pytest.raises(tts_memory.TTSMemoryPause):
        e.synthesize("Xin chào.", str(tmp/"out.wav"))
    assert s["loads"] == 1 and len(s["calls"]) == 1 and not e.ready

def test_reference_change_prevents_retry(harness):
    e, s, tmp = harness
    ref = tmp/"ref.wav"; ref.write_bytes(b"old")
    def mutate():
        ref.write_bytes(b"new sample")
        return None
    s["results"] = [mutate]
    with pytest.raises(RuntimeError, match="Mẫu giọng thay đổi"):
        e.synthesize("Xin chào.", str(tmp/"out.wav"), reference_audio=str(ref))
    assert s["loads"] == 1 and len(s["calls"]) == 1

def test_nonempty_invalid_no_retry(harness):
    e, s, tmp = harness
    s["results"] = [np.array([np.nan])]
    with pytest.raises(engine.InvalidSynthesisAudio, match="NaN/Inf"):
        e.synthesize("Xin chào.", str(tmp/"out.wav"))
    assert s["loads"] == 1 and len(s["calls"]) == 1

def test_long_does_not_repeat_exhausted_engine_retry(tmp_path, monkeypatch):
    from vnvoice import pipeline, service
    monkeypatch.setattr(pipeline, "PROJECT_DIR", tmp_path/"projects")
    class Fake:
        calls = 0
        def synthesize(self,*args,**kw):
            self.calls += 1
            raise engine.EmptySynthesisAudio("empty")
    fake = Fake()
    monkeypatch.setattr(service, "engine", fake)
    out = tmp_path/"out.wav"; out.write_bytes(b"old")
    with pytest.raises(engine.EmptySynthesisAudio, match="Đoạn 1/1"):
        pipeline.synthesize_long("Xin chào.", str(out), verify_signal=True)
    assert fake.calls == 1 and out.read_bytes() == b"old"
