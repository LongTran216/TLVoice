from pathlib import Path
import csv
from .config import EXPORT_DIR, VOICE_DIR, PROJECT_DIR
from .db import add_voice, list_voices, get_voice, add_job
from .engine import VieNeuEngine
from .text_tools import split_text, parse_conversation
from .paths import output_path, audio_input_path

import threading

_ENGINE_INSTANCE = None
_ENGINE_INIT_LOCK = threading.Lock()


def get_engine() -> VieNeuEngine:
    """Lazily create the shared VieNeuEngine instance on first use."""
    global _ENGINE_INSTANCE
    if _ENGINE_INSTANCE is None:
        with _ENGINE_INIT_LOCK:
            if _ENGINE_INSTANCE is None:
                _ENGINE_INSTANCE = VieNeuEngine()
    return _ENGINE_INSTANCE


class _LazyEngineProxy:
    """Backward-compatible proxy so importing service does not eagerly instantiate VieNeuEngine."""

    @property
    def ready(self) -> bool:
        return bool(_ENGINE_INSTANCE is not None and getattr(_ENGINE_INSTANCE, 'ready', False))

    def __getattr__(self, name: str):
        return getattr(get_engine(), name)


engine = _LazyEngineProxy()

from contextvars import ContextVar
from contextlib import contextmanager
_record_tts_history = ContextVar('record_tts_history', default=True)
_shared_audio_override = ContextVar('shared_audio_override', default=None)

@contextmanager
def shared_audio_policy(enabled, *, cancel=None):
    status = {"enabled": bool(enabled), "cancel": cancel, "hit": False}
    token = _shared_audio_override.set(status)
    try:
        yield status
    finally:
        _shared_audio_override.reset(token)


@contextmanager
def suppress_tts_history():
    token = _record_tts_history.set(False)
    try:
        yield
    finally:
        _record_tts_history.reset(token)


def register_voice(name: str, source_path: str, notes: str = ""):
    src = audio_input_path(source_path)
    safe = "".join(c for c in name if c.isalnum() or c in " _-").strip()
    if not safe:
        raise ValueError("Tên giọng không hợp lệ.")
    from .preferences import load_preferences, folder_for
    from .resource_runtime import MODEL_LOCK
    import tempfile, shutil, os, re
    # Preserve the public voice name; protect the file name on Windows.
    directory = folder_for(load_preferences(), "voices")
    directory.mkdir(parents=True, exist_ok=True)
    stem = safe[:90].rstrip(' .')
    if re.fullmatch(r'CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³]', stem, re.I): stem = '_' + stem
    dest = directory / f"{stem}{src.suffix.lower()}"
    with MODEL_LOCK:
        if src.resolve() == dest.resolve():
            engine.enroll_voice(safe, str(dest))
            add_voice(safe, str(dest), notes)
            return str(dest)
        # A different profile may already refer to this path after sanitization.
        for row in list_voices():
            if row['name'] != safe and Path(row['reference_path']).resolve() == dest.resolve():
                raise FileExistsError('Tên file mẫu trùng với hồ sơ giọng khác')
        with tempfile.TemporaryDirectory(prefix='.enroll-', dir=directory) as td:
            staged = Path(td)/dest.name
            backup = Path(td)/'previous.bin'
            shutil.copy2(src,staged)
            engine.enroll_voice(safe,str(staged))
            if dest.exists(): shutil.copy2(dest,backup)
            os.replace(staged,dest)
            try:
                add_voice(safe,str(dest),notes)
            except BaseException:
                if backup.exists(): os.replace(backup,dest)
                else: dest.unlink(missing_ok=True)
                raise
    return str(dest)

def synthesize(text: str, output: str, voice: str = "", reference_audio: str = ""):
    voice_row = get_voice(voice) if voice else None
    ref = reference_audio or (voice_row["reference_path"] if voice_row else "")
    preset = "" if voice_row else voice
    target = output_path(output, ".wav")
    from .audio_tools import _staged_audio
    from .media_integrity import source_signature, source_unchanged
    stamp = source_signature(ref) if ref else None
    with _staged_audio(target, [ref] if ref else []) as staged:
        from . import narration_content_cache as shared
        from .engine import require_tts_inventory, _expected_inventory
        override = _shared_audio_override.get()
        eligible = override["enabled"] if override is not None else (_record_tts_history.get() and _expected_inventory.get() is None)
        cancel = override["cancel"] if override is not None else None
        profile = shared.shared_audio_profile() if eligible else None
        # Do not cross a caller's bound model inventory.
        expected = _expected_inventory.get()
        if expected is not None and profile != expected:
            profile = None
        if profile is None or not text.strip():
            engine.synthesize(text, str(staged), voice=preset or None, reference_audio=ref or None)
        else:
            # Validate inventory before the initial fingerprint. That fingerprint
            # already reads the entire reference and checks its identity.
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã dừng tạo giọng')
            if shared.local_model_profile() != profile:
                raise RuntimeError('Hồ sơ model TTS đã thay đổi; hãy chạy lại.')
            digest = shared.reference_fingerprint(ref, cancel) if ref else ''
            if ref and not source_unchanged(ref, stamp):
                raise RuntimeError('Mẫu giọng đã thay đổi trong lúc tạo giọng.')
            key = shared.content_key(text, preset, digest, profile)
            cache = shared.ContentAudioCache(PROJECT_DIR / shared.CACHE_DIRECTORY, evict=True)
            def acceptable(path):
                return shared.acceptable_raw_audio(path, cancel=cancel)
            def verify_identity():
                if cancel is not None and cancel.is_set():
                    raise InterruptedError("Đã dừng tạo giọng")
                if shared.local_model_profile() != profile:
                    raise RuntimeError('Hồ sơ model TTS đã thay đổi; hãy chạy lại.')
                if ref and (not source_unchanged(ref, stamp) or shared.reference_fingerprint(ref, cancel) != digest):
                    raise RuntimeError('Mẫu giọng đã thay đổi trong lúc tạo giọng.')
            hit = cache.fetch(key, staged, acceptable, cancel=cancel)
            if not hit:
                with require_tts_inventory(profile):
                    engine.synthesize(text, str(staged), voice=preset or None, reference_audio=ref or None)
                verify_identity()
                if acceptable(staged): cache.publish(key, staged, cancel=cancel, acceptable_existing=acceptable)
            verify_identity()
            if override is not None: override["hit"] = hit
        if ref and not source_unchanged(ref, stamp): raise RuntimeError('Mẫu giọng đã thay đổi trong lúc tạo giọng')
    if _record_tts_history.get():
        add_job("tts", "completed", str(target))
    return str(target)

def batch_from_lines(lines: list[str], voice: str = ""):
    results = []
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        out = output_path(EXPORT_DIR / f"batch_{i:04}.wav", ".wav")
        results.append(synthesize(line, str(out), voice=voice))
    return results

def conversation_to_files(script: str, speaker_map: dict[str, str]):
    results = []
    for i, (speaker, text) in enumerate(parse_conversation(script), 1):
        if speaker not in speaker_map:
            raise ValueError(f"Chưa ánh xạ giọng cho nhân vật: {speaker}")
        safe_speaker = "".join(c for c in speaker if c.isalnum() or c in " _-").strip() or f"speaker_{i}"
        out = output_path(EXPORT_DIR / f"conversation_{i:04}_{safe_speaker}.wav", ".wav")
        results.append(synthesize(text, str(out), voice=speaker_map[speaker]))
    return results
