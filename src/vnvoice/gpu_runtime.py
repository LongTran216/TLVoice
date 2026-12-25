"""Conservative, optional GPU capability discovery for legacy mobile NVIDIA GPUs.

Never imports heavyweight frameworks at application startup. CUDA is opt-in by
capability and each engine retains its own CPU fallback.
"""
from __future__ import annotations
import os
import shutil
import subprocess


def _probe(callable_):
    try:
        return callable_()
    except Exception as exc:
        return {'available': False, 'error': f'{type(exc).__name__}: {exc}'}


def _module_available(name):
    """Check an optional module without importing its runtime or model stack."""
    import importlib.util
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError, ModuleNotFoundError):
        return False


def cuda_inventory():
    result = {'nvidia_smi': shutil.which('nvidia-smi'), 'cuda_driver': False,
              'ctranslate2_cuda_devices': 0, 'ctranslate2_cuda_compute_types': [], 'onnxruntime_providers': [],
              'opencv_cuda_devices': 0, 'ffmpeg_encoders': [], 'gpu_memory': [], 'notes': []}
    exe = result['nvidia_smi']
    if exe:
        try:
            p = subprocess.run([exe, '--query-gpu=name,memory.used,memory.total,driver_version,compute_cap', '--format=csv,noheader,nounits'],
                               capture_output=True, text=True, timeout=5,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            result['cuda_driver'] = p.returncode == 0
            result['gpu_rows'] = [x.strip() for x in p.stdout.splitlines() if x.strip()]
            if p.returncode and p.stderr.strip(): result['notes'].append(p.stderr.strip()[:300])
            if p.returncode == 0:
                for row in result['gpu_rows']:
                    fields = [part.strip() for part in row.split(',')]
                    if len(fields) >= 5:
                        try:
                            used_mib, total_mib = int(fields[1]), int(fields[2])
                        except ValueError:
                            continue
                        result['gpu_memory'].append({'name': fields[0], 'used_mib': used_mib,
                                                     'total_mib': total_mib, 'driver_version': fields[3],
                                                     'compute_capability': fields[4]})
        except (OSError, subprocess.TimeoutExpired) as exc:
            result['notes'].append(str(exc))
    def ct():
        import ctranslate2
        return int(ctranslate2.get_cuda_device_count())
    if _module_available('ctranslate2'):
        result['ctranslate2_cuda_devices'] = _probe(ct)
    else:
        result['ctranslate2_cuda_devices'] = {
            'available': False, 'reason': 'optional_dependency_not_installed',
            'install_command': 'uv sync --extra subtitle_offline',
        }
    def ct_types():
        import ctranslate2
        if int(ctranslate2.get_cuda_device_count()) <= 0:
            return []
        return sorted(ctranslate2.get_supported_compute_types('cuda'))
    if _module_available('ctranslate2'):
        result['ctranslate2_cuda_compute_types'] = _probe(ct_types)
    else:
        result['ctranslate2_cuda_compute_types'] = {
            'available': False, 'reason': 'optional_dependency_not_installed',
            'install_command': 'uv sync --extra subtitle_offline',
        }
    def ort():
        import onnxruntime as runtime
        return list(runtime.get_available_providers())
    result['onnxruntime_providers'] = _probe(ort)
    def cv():
        import cv2
        return int(cv2.cuda.getCudaEnabledDeviceCount())
    if _module_available('cv2'):
        result['opencv_cuda_devices'] = _probe(cv)
    else:
        result['opencv_cuda_devices'] = {
            'available': False, 'reason': 'optional_dependency_not_installed',
            'install_command': 'uv sync --extra ocr',
        }
    ffmpeg = shutil.which('ffmpeg')
    if ffmpeg:
        try:
            p = subprocess.run([ffmpeg, '-hide_banner', '-encoders'], capture_output=True, text=True, timeout=8,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            for name in ('h264_nvenc', 'hevc_nvenc'):
                if name in p.stdout: result['ffmpeg_encoders'].append(name)
        except (OSError, subprocess.TimeoutExpired): pass
    return result


def ocr_cuda_enabled():
    """Enable RapidOCR CUDA only when explicitly requested and ORT exposes it.

    Auto stays CPU on older 940MX systems unless user opts in, preventing
    driver/cuDNN mismatches from breaking OCR.
    """
    choice = os.environ.get('VNVOICE_OCR_DEVICE', 'auto').strip().lower()
    if choice not in ('auto', 'cpu', 'cuda'):
        raise ValueError('VNVOICE_OCR_DEVICE phải là auto, cpu hoặc cuda')
    if choice == 'cpu': return False
    try:
        import onnxruntime as ort
        ready = 'CUDAExecutionProvider' in ort.get_available_providers()
    except Exception:
        ready = False
    if choice == 'cuda' and not ready:
        raise RuntimeError('Đã yêu cầu OCR CUDA nhưng ONNX Runtime không có CUDAExecutionProvider.')
    return choice == 'cuda' and ready


def runtime_profile():
    """Small JSON-safe report; no model paths or user data."""
    inv = cuda_inventory()
    asr_missing = [name for name in ("faster_whisper", "ctranslate2") if not _module_available(name)]
    ocr_missing = [name for name in ("cv2", "PIL", "pytesseract", "pdf2image") if not _module_available(name)]
    vieneu_ready = _module_available("vieneu")
    optional_dependencies = {
        "asr": {"ready": not asr_missing, "missing_modules": asr_missing,
                "install_command": "uv sync --extra subtitle_offline"},
        "ocr": {"ready": not ocr_missing, "missing_modules": ocr_missing,
                "install_command": "uv sync --extra ocr"},
        "tts_vieneu": {"ready": vieneu_ready,
                        "missing_modules": [] if vieneu_ready else ["vieneu"],
                        "install_command": "uv sync --extra tts_vieneu"},
    }
    try:
        from .region_model_cache import _asr_backend
        asr_backend = dict(zip(('device', 'compute_type'), _asr_backend()))
    except Exception as exc:
        asr_backend = {'error': f'{type(exc).__name__}: {exc}'}
    try:
        ocr_backend = 'cuda' if ocr_cuda_enabled() else 'cpu'
    except Exception as exc:
        ocr_backend = f'unavailable: {type(exc).__name__}: {exc}'
    return {
        'gpu': inv,
        'optional_dependencies': optional_dependencies,
        'asr_policy': os.environ.get('VNVOICE_ASR_DEVICE', 'auto'),
        'asr_selected_backend': asr_backend,
        'asr_auto_policy': 'CPU/int8 when CUDA supports only float32; CUDA when an efficient low-precision type is reported',
        'ocr_policy': os.environ.get('VNVOICE_OCR_DEVICE', 'auto'),
        'ocr_selected_backend': ocr_backend,
        'tts_backend': 'VieNeu ONNX CPU (intentional low-VRAM policy)',
        'video_policy': 'CPU encode by default; FFmpeg NVENC entries are candidates only until a real encode test passes',
    }
