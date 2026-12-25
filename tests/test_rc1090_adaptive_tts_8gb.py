"""Adaptive TTS admission/cache policy for 8 GB RAM + low-VRAM systems."""
from vnvoice import tts_memory as tm
from vnvoice.model_lease_policy import idle_seconds, GIB


def test_adaptive_8gb_thresholds_are_balanced():
    snapshot = {"total": 8 * GIB, "available": 3 * GIB}
    assert tm.admission_threshold(snapshot, loaded=True) == GIB
    assert tm.admission_threshold(snapshot, loaded=False) == 2 * GIB


def test_unknown_ram_telemetry_keeps_audited_fallback():
    assert tm.admission_threshold({"available": 3 * GIB}, loaded=True) == 768 * tm.MIB
    assert tm.admission_threshold({"available": 3 * GIB}, loaded=False) == 2048 * tm.MIB


def test_8gb_balanced_tts_cache_is_bounded():
    total = 8 * GIB
    assert idle_seconds({"total": total, "available": 2 * GIB}, "balanced", tts=True) == 0
    assert idle_seconds({"total": total, "available": 3 * GIB}, "balanced", tts=True) == 15
    assert idle_seconds({"total": total, "available": 4 * GIB}, "balanced", reused=False, tts=True) == 20
    assert idle_seconds({"total": total, "available": 4 * GIB}, "balanced", reused=True, tts=True) == 30


def test_eco_still_disables_tts_cache():
    assert idle_seconds({"total": 8 * GIB, "available": 5 * GIB}, "eco", tts=True) == 0


def test_memory_pause_reports_measured_ram_and_safe_resume(monkeypatch):
    from vnvoice import tts_memory
    from vnvoice import resource_runtime
    from vnvoice import tts_idle
    snapshots = iter([
        {"total": 8 * GIB, "available": 512 * tm.MIB},
        {"total": 8 * GIB, "available": 512 * tm.MIB},
        {"total": 8 * GIB, "available": 1536 * tm.MIB},
    ])
    monkeypatch.setattr(resource_runtime, "memory_snapshot", lambda: next(snapshots))
    monkeypatch.setattr(tts_idle, "release", lambda engine: None)
    class Engine:
        ready = True
    try:
        tts_memory.check_inference(Engine())
    except tts_memory.TTSMemoryPause as exc:
        message = str(exc)
    else:
        raise AssertionError('Expected a safe TTS memory pause')
    assert '1536 MiB' in message
    assert '8.0 GiB' in message
    assert 'Model đã được nhả' in message
    assert 'checkpoint' in message
