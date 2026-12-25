"""Cooperative TTS admission at inference boundaries, not during native calls."""
import gc
from . import resource_runtime as resources

MIB = 1024**2
GIB = 1024**3

# Adaptive TTS target defaults: balanced RAM guard + balanced warm-model cache.
# The 8 GB tier deliberately keeps VieNeu on CPU/ONNX and does not alter audio quality.
RAM_POLICY = "balanced"
MODEL_CACHE_POLICY = "balanced"
TTS_MODE = "adaptive"


def admission_threshold(snapshot, *, loaded):
    """Return the adaptive available-RAM floor for the current load boundary.

    With trustworthy total-RAM telemetry, scale the balanced reserve to the
    machine. On the requested 8 GB tier this is 1 GiB warm / 2 GiB cold.
    Unknown telemetry preserves the previously audited 768 MiB / 2 GiB floors.
    """
    total = snapshot.get("total") if isinstance(snapshot, dict) else None
    base = 768 * MIB if loaded else 2048 * MIB
    if isinstance(total, int) and not isinstance(total, bool) and total > 0:
        ratio = 0.125 if loaded else 0.25
        return max(base, int(total * ratio))
    return base

class TTSMemoryPause(InterruptedError):
    """Resume from the existing checkpoint after freeing system memory."""


def check_inference(engine):
    """Caller owns MODEL_LOCK. Never reload repeatedly under pressure."""
    snapshot = resources.memory_snapshot()
    if snapshot is None:
        return
    loaded = engine.ready
    threshold = admission_threshold(snapshot, loaded=loaded)
    if snapshot['available'] >= threshold:
        return
    gc.collect()
    snapshot = resources.memory_snapshot()
    if snapshot is None or snapshot['available'] >= threshold:
        return
    was_loaded = bool(loaded)
    if was_loaded:
        from . import tts_idle
        tts_idle.release(engine)
        gc.collect()
        # Refresh telemetry after releasing the model; report the actual state
        # rather than a stale pre-release snapshot to the task UI.
        refreshed = resources.memory_snapshot()
        if refreshed is not None:
            snapshot = refreshed
    available = snapshot.get('available')
    total = snapshot.get('total')
    available_text = f'{available / MIB:.0f} MiB' if isinstance(available, (int, float)) else 'không xác định'
    total_text = f'{total / GIB:.1f} GiB' if isinstance(total, (int, float)) and total > 0 else 'không xác định'
    action = 'Model đã được nhả khỏi cache. ' if was_loaded else 'Model chưa được nạp. '
    # Do not immediately reload: the same model may recreate the pressure.
    raise TTSMemoryPause(
        f'TTS tạm dừng để bảo vệ RAM: còn {available_text} (tổng RAM {total_text}), '
        f'ngưỡng cần có {threshold / MIB:.0f} MiB. {action}'
        'Tác vụ giữ checkpoint/đoạn đã hoàn tất; giải phóng RAM rồi tiếp tục tác vụ để chạy phần còn lại.'
    )


def before_merge():
    """Reuse warm model when safe; reclaim it before non-AI work under pressure."""
    return resources.reclaim_idle_tts()


def policy_summary(snapshot=None, *, loaded=None):
    """Explain the existing conservative TTS memory admission policy."""
    if snapshot is None:
        snapshot = resources.memory_snapshot()
    if loaded is None:
        try:
            from . import service
            loaded = bool(getattr(service.engine, 'ready', False))
        except Exception:
            loaded = None
    available = snapshot.get('available') if isinstance(snapshot, dict) else None
    threshold = admission_threshold(snapshot, loaded=loaded) if loaded is not None else None
    if available is None:
        state = 'Chưa đo được RAM khả dụng; không tự kết luận thiếu bộ nhớ.'
    elif threshold is not None and available < threshold:
        state = f'RAM khả dụng {available/MIB:.0f} MiB, thấp hơn ngưỡng an toàn {threshold/MIB:.0f} MiB; TTS sẽ tạm dừng thay vì cố nạp/chạy gây thiếu RAM.'
    elif threshold is not None:
        state = f'RAM khả dụng {available/MIB:.0f} MiB, đạt ngưỡng an toàn {threshold/MIB:.0f} MiB cho model {"đang nạp" if loaded else "nạp mới"}.'
    else:
        state = f'RAM khả dụng {available/MIB:.0f} MiB; ngưỡng phụ thuộc model đang được giữ.'
    return ('TTS VieNeu dùng ONNX/CPU ở chế độ Adaptive; RAM Balanced và model cache Balanced. '
            'Ngưỡng RAM thích ứng theo tổng RAM, kiểm tra ở ranh giới suy luận; khi thiếu RAM sẽ nhả model và dừng tại ranh giới an toàn, không tự nạp lặp. '
            'Không giảm precision, sample rate hay chất lượng giọng để tiết kiệm RAM. ' + state)
