import sys
from types import SimpleNamespace
import pytest
from vnvoice import gpu_runtime


def test_ocr_cuda_auto_stays_cpu_when_provider_missing(monkeypatch):
    monkeypatch.setenv('VNVOICE_OCR_DEVICE', 'auto')
    monkeypatch.setitem(sys.modules, 'onnxruntime', SimpleNamespace(get_available_providers=lambda: ['CPUExecutionProvider']))
    assert gpu_runtime.ocr_cuda_enabled() is False


def test_ocr_cuda_requires_provider(monkeypatch):
    monkeypatch.setenv('VNVOICE_OCR_DEVICE', 'cuda')
    monkeypatch.setitem(sys.modules, 'onnxruntime', SimpleNamespace(get_available_providers=lambda: ['CPUExecutionProvider']))
    with pytest.raises(RuntimeError, match='CUDAExecutionProvider'):
        gpu_runtime.ocr_cuda_enabled()


def test_ocr_cuda_opt_in_when_provider_exists(monkeypatch):
    monkeypatch.setenv('VNVOICE_OCR_DEVICE', 'cuda')
    monkeypatch.setitem(sys.modules, 'onnxruntime', SimpleNamespace(get_available_providers=lambda: ['CUDAExecutionProvider', 'CPUExecutionProvider']))
    assert gpu_runtime.ocr_cuda_enabled() is True


def test_ocr_device_rejects_unknown_value(monkeypatch):
    monkeypatch.setenv('VNVOICE_OCR_DEVICE', 'gpu')
    with pytest.raises(ValueError):
        gpu_runtime.ocr_cuda_enabled()


def test_runtime_profile_explains_missing_optional_packages(monkeypatch):
    monkeypatch.setattr(gpu_runtime, "_module_available", lambda name: False)
    monkeypatch.setenv('VNVOICE_ASR_DEVICE', 'auto')
    report = gpu_runtime.runtime_profile()
    assert report['optional_dependencies']['asr']['ready'] is False
    assert report['optional_dependencies']['asr']['install_command'] == 'uv sync --extra subtitle_offline'
    assert report['optional_dependencies']['ocr']['missing_modules'] == ['cv2', 'PIL', 'pytesseract', 'pdf2image']
    assert report['optional_dependencies']['tts_vieneu']['ready'] is False
