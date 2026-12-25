"""Low-RAM TTS stability helpers for 8 GB laptops (no extra dependencies required)."""
from __future__ import annotations

import ctypes
import gc
import logging
import os
from typing import Dict, Tuple

logger = logging.getLogger(__name__)


def memory_status_gb() -> Tuple[float, float]:
    """Return (total_ram_gb, available_ram_gb), falling back cleanly if unavailable."""
    try:
        import psutil  # type: ignore
        vm = psutil.virtual_memory()
        return vm.total / (1024 ** 3), vm.available / (1024 ** 3)
    except Exception:
        pass

    if os.name == 'nt':
        try:
            class _MemStatus(ctypes.Structure):
                _fields_ = [
                    ('dwLength', ctypes.c_ulong),
                    ('dwMemoryLoad', ctypes.c_ulong),
                    ('ullTotalPhys', ctypes.c_ulonglong),
                    ('ullAvailPhys', ctypes.c_ulonglong),
                    ('ullTotalPageFile', ctypes.c_ulonglong),
                    ('ullAvailPageFile', ctypes.c_ulonglong),
                    ('ullTotalVirtual', ctypes.c_ulonglong),
                    ('ullAvailVirtual', ctypes.c_ulonglong),
                    ('ullAvailExtendedVirtual', ctypes.c_ulonglong),
                ]
            st = _MemStatus()
            st.dwLength = ctypes.sizeof(_MemStatus)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return st.ullTotalPhys / (1024 ** 3), st.ullAvailPhys / (1024 ** 3)
        except Exception as exc:
            logger.debug('Windows memory status unavailable: %s', exc)
    else:
        try:
            total_kb = avail_kb = 0
            with open('/proc/meminfo', 'r', encoding='utf-8') as f:
                for line in f:
                    if line.startswith('MemTotal:'):
                        total_kb = int(line.split()[1])
                    elif line.startswith('MemAvailable:'):
                        avail_kb = int(line.split()[1])
            if total_kb > 0:
                return total_kb / (1024 ** 2), avail_kb / (1024 ** 2)
        except OSError as exc:
            logger.debug('Linux /proc/meminfo unavailable: %s', exc)
    return 0.0, 0.0


def trim_process_memory() -> None:
    """Best-effort Python GC + OS working-set trim to ease RAM pressure on Windows."""
    try:
        gc.collect()
    except Exception as exc:
        logger.debug('gc.collect failed: %s', exc)
    if os.name == 'nt':
        try:
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            ctypes.windll.kernel32.SetProcessWorkingSetSize(handle, ctypes.c_size_t(-1), ctypes.c_size_t(-1))
        except Exception as exc:
            logger.debug('SetProcessWorkingSetSize trim skipped: %s', exc)


def recommend_tts_settings(total_ram_gb: float | None = None, avail_ram_gb: float | None = None) -> Dict[str, object]:
    """Return safe TTS settings tuned to keep ONNX RSS comfortably below OS RAM limits."""
    if total_ram_gb is None or avail_ram_gb is None:
        t_gb, a_gb = memory_status_gb()
        total_ram_gb = t_gb if total_ram_gb is None else total_ram_gb
        avail_ram_gb = a_gb if avail_ram_gb is None else avail_ram_gb
    low_ram = (total_ram_gb > 0 and total_ram_gb <= 9.5) or (0 < avail_ram_gb < 3.2)
    if low_ram:
        return {
            'tier': 'low_ram',
            'chunk_size': 420,
            'isolated': True,
            'auto_resume': True,
            'min_resume_gb': 1.25,
            'max_retries': 3,
            'backoff_seconds': (10, 20, 30),
            'label': 'Bền bỉ RAM thấp (≤9.5 GB · 420 ký tự/đoạn)',
        }
    return {
        'tier': 'balanced',
        'chunk_size': 620,
        'isolated': True,
        'auto_resume': True,
        'min_resume_gb': 1.5,
        'max_retries': 2,
        'backoff_seconds': (8, 16),
        'label': 'Cân bằng tiêu chuẩn (620 ký tự/đoạn)',
    }


def apply_low_ram_onnx_env() -> None:
    """Apply conservative thread limits without disabling CPU quality."""
    os.environ.setdefault('OMP_NUM_THREADS', '2')
    os.environ.setdefault('OMP_WAIT_POLICY', 'PASSIVE')
    os.environ.setdefault('MALLOC_TRIM_THRESHOLD_', '131072')


_ONNX_HOOK_INSTALLED = False


def install_low_ram_onnx_hook(max_intra_threads: int = 2) -> bool:
    """Safely patch onnxruntime.InferenceSession to disable CPU memory arena on low-RAM PCs.

    Returns True when the hook is active (or already installed), False if onnxruntime is absent
    or disabled via VNVOICE_DISABLE_ONNX_ARENA_HOOK=1.
    """
    global _ONNX_HOOK_INSTALLED
    if _ONNX_HOOK_INSTALLED:
        return True
    if os.environ.get('VNVOICE_DISABLE_ONNX_ARENA_HOOK') == '1':
        return False
    try:
        import onnxruntime as ort  # type: ignore
    except Exception:
        return False

    orig_init = getattr(ort.InferenceSession, '__init__', None)
    if orig_init is None:
        return False

    def _patched_init(self, path_or_bytes, sess_options=None, *args, **kwargs):
        try:
            if sess_options is None:
                sess_options = ort.SessionOptions()
            sess_options.enable_cpu_mem_arena = False
            sess_options.enable_mem_pattern = False
            cur_threads = getattr(sess_options, 'intra_op_num_threads', 0) or 0
            if cur_threads == 0 or cur_threads > max_intra_threads:
                sess_options.intra_op_num_threads = max(1, int(max_intra_threads))
        except Exception as exc:
            logger.debug('Could not tune ORT SessionOptions: %s', exc)
        return orig_init(self, path_or_bytes, sess_options=sess_options, *args, **kwargs)

    try:
        ort.InferenceSession.__init__ = _patched_init  # type: ignore[method-assign]
        _ONNX_HOOK_INSTALLED = True
        os.environ['VNVOICE_LOW_RAM_ARENA'] = '1'
        logger.info('Installed low-RAM ONNX hook (enable_cpu_mem_arena=False, intra_op<=%d)', max_intra_threads)
        return True
    except Exception as exc:
        logger.debug('Failed to install ONNX arena hook: %s', exc)
        return False
