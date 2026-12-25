from .resource_runtime import model_scope, protect_model_load
from functools import wraps
from time import perf_counter
from .resource_runtime import cpu_budget, MODEL_LOCK


from contextvars import ContextVar
from contextlib import contextmanager

_expected_inventory = ContextVar('tts_expected_inventory', default=None)


@contextmanager
def require_tts_inventory(profile):
    """Bind a known checkpoint inventory to native inference in this task."""
    token = _expected_inventory.set(profile)
    try:
        yield
    finally:
        _expected_inventory.reset(token)


class TTSInventoryChanged(RuntimeError):
    pass


class InvalidSynthesisAudio(RuntimeError):
    """Native inference produced unusable samples before encoding."""


class EmptySynthesisAudio(InvalidSynthesisAudio):
    """SDK returned None or an empty sample array; eligible for one cold retry."""


def validate_synthesis_samples(audio):
    """Reject invalid native samples before PCM quantization can conceal them.

    No normalization, clipping, trimming, silence gate or timing modification.
    Bound temporary masks even on long synthesis outputs.
    """
    import numpy as np
    if audio is None:
        raise EmptySynthesisAudio("VieNeu-TTS trả về None (không có dữ liệu âm thanh).")
    try:
        samples = np.asarray(audio)
    except (ValueError, TypeError, OverflowError) as exc:
        raise InvalidSynthesisAudio("VieNeu-TTS trả về cấu trúc mẫu âm thanh không hợp lệ.") from exc
    if not samples.size:
        raise EmptySynthesisAudio(f"VieNeu-TTS trả về mảng âm thanh rỗng (shape={samples.shape}).")
    if samples.ndim not in (1, 2) or samples.dtype.kind not in "fiu":
        raise InvalidSynthesisAudio(f"VieNeu-TTS trả về mẫu âm thanh sai định dạng (shape={samples.shape}, dtype={samples.dtype}).")
    if samples.dtype.kind == "f":
        for block in np.nditer(samples, flags=["external_loop", "buffered"],
                               op_flags=["readonly"], buffersize=65536):
            if not np.isfinite(block).all():
                raise InvalidSynthesisAudio("VieNeu-TTS trả về mẫu NaN/Inf; không lưu âm thanh lỗi.")


def publish_synthesis_wav(sdk, audio, output_path):
    """Validate and publish a WAV atomically; leave existing output untouched on error."""
    import os
    import tempfile
    from pathlib import Path
    import soundfile as sf
    target = Path(output_path)
    with tempfile.TemporaryDirectory(prefix=".vnvoice-tts-", dir=target.parent) as tmp:
        staged = Path(tmp) / "audio.wav"
        sdk.save(audio, str(staged))
        try:
            with sf.SoundFile(str(staged)) as f:
                if f.format not in ("WAV", "WAVEX", "RF64") or f.frames <= 0 or f.samplerate <= 0 or f.channels <= 0:
                    raise InvalidSynthesisAudio("WAV tạo giọng không hợp lệ.")
                f.seek(f.frames - 1)
                if len(f.read(1)) != 1:
                    raise InvalidSynthesisAudio("WAV tạo giọng thiếu dữ liệu.")
        except (OSError, ValueError, RuntimeError) as exc:
            if isinstance(exc, InvalidSynthesisAudio):
                raise
            raise InvalidSynthesisAudio("Không đọc được WAV tạo giọng.") from exc
        os.replace(staged, target)


def synchronized(fn):
    @wraps(fn)
    def run(*args, **kwargs):
        # Reject invalid input before admission: user input is not an SDK failure.
        if fn.__name__ == 'synthesize':
            text = args[1] if len(args) > 1 else kwargs.get('text')
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Văn bản trống hoặc không hợp lệ.")
        def preflight():
            from .resource_runtime import owns_outer_model_scope
            from . import tts_idle
            # A different private engine may still own a large idle SDK. Reclaim
            # it before checking cold-load RAM, never during a nested inference.
            if owns_outer_model_scope('TTS'):
                tts_idle.release_other_idle(args[0])
            if fn.__name__ in ('synthesize', 'load'):
                from .tts_memory import check_inference
                check_inference(args[0])
        with model_scope(task='TTS', preflight=preflight):
            from . import tts_idle
            try:
                result = fn(*args, **kwargs)
            except BaseException:
                tts_idle.release(args[0])
                raise
            tts_idle.touch(args[0])
            return result
    return run

def supports_reference_reuse(sdk):
    """Only the audited SDK version/backend; never guess API compatibility."""
    from importlib.metadata import version, PackageNotFoundError
    try:
        return (version('vieneu') == '3.8.5' and
                type(sdk).__module__ == 'vieneu.v3turbo' and
                type(sdk).__name__ == 'V3TurboVieNeuTTS' and
                getattr(sdk, 'backend', None) == 'onnx' and
                callable(getattr(sdk, 'encode_reference', None)))
    except PackageNotFoundError:
        return False


class VieNeuEngine:
    """Thin adapter around the public VieNeu Python SDK. CPU/ONNX only."""
    def __init__(self, *, reference_reuse=None, use_calibration=True):
        import os
        from collections import OrderedDict
        self._reference_reuse = (os.environ.get('VNVOICE_TTS_REF_REUSE') == '1' if reference_reuse is None else bool(reference_reuse))
        from .tts_calibration import load_threads
        self._calibrated_threads = load_threads() if use_calibration else None
        self._use_calibration = use_calibration
        self._reference_cache = OrderedDict()
        self._reference_capable = False
        self._tts = None
        self._error = None
        self._threads = None
        self._loaded_inventory = None
        self._metrics = dict(loads=0, load_seconds=0.0, infer_calls=0, infer_seconds=0.0, save_seconds=0.0, completed=0, cpu_budget_reloads=0, reference_hits=0, reference_encodes=0, reference_seconds=0.0, empty_retries=0, empty_recovered=0)

    @property
    def ready(self):
        return self._tts is not None

    def performance_status(self):
        """Process-local counters; no text, audio or private paths.

        Read under the model lock for a consistent snapshot.
        """
        with MODEL_LOCK:
            return dict(self._metrics, ready=self.ready, cpu_threads=self._threads if self.ready else None)

    def _cpu_ceiling(self):
        """Optional calibrated TTS-only ceiling; resource policy remains authoritative."""
        import os
        value = os.environ.get("VNVOICE_TTS_CPU_THREADS", "") if self._use_calibration else ""
        limit = int(value) if value in tuple(str(n) for n in range(1, 9)) else (self._calibrated_threads or 8)
        return min(limit, cpu_budget(limit))

    def _fits_cpu_budget(self):
        return self._threads is not None and self._threads <= self._cpu_ceiling()

    def _create_sdk(self, threads):
        from vieneu import Vieneu
        return Vieneu(backend="onnx", device="cpu", threads=threads)

    @synchronized
    def load(self):
        return self._load_locked()

    def _load_locked(self):
        """Caller holds model admission; avoid re-entering it from synthesis."""
        expected = _expected_inventory.get()
        if self._tts is not None:
            fits_budget = self._fits_cpu_budget()
            if (expected is None or self._loaded_inventory == expected) and fits_budget:
                return
            if not fits_budget:
                self._metrics["cpu_budget_reloads"] += 1
            # Release stale inventory or an SDK configured above the current CPU ceiling.
            from . import tts_idle
            tts_idle.release(self)
        self._loaded_inventory = None
        # Recheck cold-load threshold after releasing a stale warm SDK.
        # A warm admission (768 MiB) does not authorize a new load (2 GiB).
        from .tts_memory import check_inference
        check_inference(self)
        try:
            protect_model_load()
            if expected is not None:
                from .narration_content_cache import local_model_profile
                if local_model_profile() != expected:
                    raise TTSInventoryChanged('Danh tính model TTS đã thay đổi trước khi nạp model.')
            # Force ONNX: do not attempt CUDA/PyTorch on this target.
            threads = self._cpu_ceiling()
            started = perf_counter()
            self._tts = self._create_sdk(threads)
            self._threads = threads
            self._reference_capable = self._reference_reuse and supports_reference_reuse(self._tts)
            if expected is not None:
                if local_model_profile() != expected:
                    raise TTSInventoryChanged('Danh tính model TTS đã thay đổi khi nạp model.')
                self._loaded_inventory = expected
            self._metrics["loads"] += 1
            self._metrics["load_seconds"] += perf_counter() - started
            self._error = None
        except TTSInventoryChanged:
            raise
        except Exception as exc:
            self._error = str(exc)
            raise RuntimeError(
                "Không tải được VieNeu-TTS. Hãy chạy `uv sync`, kiểm tra Internet ở lần tải model đầu tiên "
                "và xem log. Chi tiết: " + str(exc)
            ) from exc

    @synchronized
    def synthesize(self, text: str, output_path: str, voice: str | None = None,
                   reference_audio: str | None = None):
        """One bounded cold retry for empty SDK results; never change voice/text."""
        import logging
        from .voice_reference_quality import reference_signature, reference_unchanged
        from . import tts_idle
        from .tts_memory import check_inference
        if not text.strip():
            raise ValueError("Văn bản trống.")
        stamp = reference_signature(reference_audio) if reference_audio else None
        route = "mẫu giọng" if reference_audio else ("giọng chọn" if voice and voice != "Mặc định" else "mặc định")
        for attempt in range(2):
            if stamp is not None and not reference_unchanged(reference_audio, stamp):
                raise RuntimeError("Mẫu giọng thay đổi trong khi tạo giọng.")
            try:
                result = self._synthesize_once(text, output_path, voice, reference_audio, reference_stamp=stamp)
            except EmptySynthesisAudio as exc:
                if attempt:
                    raise EmptySynthesisAudio(
                        f"{exc} Đã thử lại một lần sau khi nạp lại model; "
                        f"đoạn {len(text)} ký tự, chế độ {route}. "
                        "Hãy kiểm tra văn bản, mẫu giọng và log; không lưu đoạn lỗi."
                    ) from exc
                logging.getLogger(__name__).warning(
                    "TTS output empty; one cold retry (chars=%d, route=%s, reason=%s)",
                    len(text), route, exc)
            else:
                if attempt:
                    self._metrics["empty_recovered"] += 1
                return result
            # Leave the exception scope before reloading, so its traceback is not retained.
            tts_idle.release(self)
            check_inference(self)
            self._metrics["empty_retries"] += 1

    def _synthesize_once(self, text, output_path, voice, reference_audio, *, reference_stamp=None):
        expected = _expected_inventory.get()
        if not self.ready or not self._fits_cpu_budget() or (expected is not None and self._loaded_inventory != expected):
            self._load_locked()
            from .tts_memory import check_inference
            check_inference(self)
        kwargs = {"denoise": True}
        if reference_audio:
            kwargs["ref_audio"] = str(reference_audio)
            if self._reference_capable:
                try:
                    voice_data = self._prepared_reference(reference_audio, reference_stamp)
                except (TypeError, ValueError, AttributeError, NotImplementedError):
                    # An incompatible optional adapter must not prevent the public SDK route.
                    # Source changes and resource failures remain hard errors.
                    from .voice_reference_quality import reference_unchanged
                    if not reference_unchanged(reference_audio, reference_stamp):
                        raise RuntimeError('Mẫu giọng thay đổi trong khi mã hóa.')
                    self._reference_cache.clear()
                    self._reference_capable = False
                    voice_data = None
                if voice_data is not None:
                    kwargs = {"denoise": True, "voice": voice_data}
        elif voice and voice != "Mặc định":
            kwargs["voice"] = voice
        started = perf_counter()
        self._metrics["infer_calls"] += 1
        try:
            audio = self._tts.infer(text, **kwargs)
        finally:
            self._metrics["infer_seconds"] += perf_counter() - started
        started = perf_counter()
        try:
            validate_synthesis_samples(audio)
            if reference_stamp is not None:
                from .voice_reference_quality import reference_unchanged
                if not reference_unchanged(reference_audio, reference_stamp):
                    raise RuntimeError('Mẫu giọng thay đổi trong khi suy luận.')
            publish_synthesis_wav(self._tts, audio, output_path)
        finally:
            self._metrics["save_seconds"] += perf_counter() - started
        self._metrics["completed"] += 1
        return str(output_path)

    def _prepared_reference(self, path, stamp):
        """Experimental: reuse SDK's public voice dictionary, only within a live SDK.

        Metadata identity is checked before and after inference. No disk cache,
        no change to sampling parameters, no second model. This avoids repeated
        reads/hashes by the SDK, not repeated enrollment already cached there.
        """
        from .voice_reference_quality import reference_unchanged
        import numpy as np
        started = perf_counter()
        try:
            cached = self._reference_cache.get(stamp)
            if cached is not None:
                self._reference_cache.move_to_end(stamp)
                self._metrics['reference_hits'] += 1
            else:
                self._metrics['reference_encodes'] += 1
                emb, codes = self._tts.encode_reference(str(path), denoise=True)
                if not reference_unchanged(path, stamp):
                    raise RuntimeError('Mẫu giọng thay đổi trong khi mã hóa.')
                emb, codes = np.asarray(emb), np.asarray(codes)
                # Unexpected SDK result: use the original public path, not an
                # unverified voice dictionary. Bound native cache memory.
                if (emb.dtype.kind != 'f' or codes.dtype.kind not in 'iu' or
                    not emb.size or not codes.size or emb.nbytes + codes.nbytes > 512*1024 or
                    not np.isfinite(emb).all()):
                    return None
                cached = (emb.copy(), codes.copy())
                self._reference_cache[stamp] = cached
                while len(self._reference_cache) > 16:
                    self._reference_cache.popitem(last=False)
            # SDK may mutate inputs; cached values never leave the adapter.
            return {'speaker_emb': cached[0].copy(), 'codes': cached[1].copy()}
        finally:
            self._metrics['reference_seconds'] += perf_counter() - started

    @synchronized
    def enroll_voice(self, name: str, reference_audio: str):
        # VNVoice stores the reference file and its metadata locally. At synthesis
        # time it passes ref_audio to VieNeu, which is the portable zero-shot path.
        self.load()
        return True

    @synchronized
    def denoise(self, input_path: str, output_path: str):
        self.load()
        result = self._tts.denoise(str(input_path), out_path=str(output_path))
        return str(output_path)
