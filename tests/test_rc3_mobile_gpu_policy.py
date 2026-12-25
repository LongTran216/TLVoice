import sys
from types import SimpleNamespace
import pytest

from vnvoice import region_model_cache as cache


@pytest.mark.parametrize('supported, expected', [
    ({'float32'}, ('cpu', 'int8')),
    ({'int8_float16', 'float32'}, ('cuda', 'int8_float16')),
    ({'float16', 'float32'}, ('cuda', 'float16')),
    ({'int8', 'float32'}, ('cuda', 'int8')),
    (set(), ('cpu', 'int8')),
])
def test_asr_auto_chooses_only_efficient_supported_cuda_types(monkeypatch, supported, expected):
    monkeypatch.setenv('VNVOICE_ASR_DEVICE', 'auto')
    monkeypatch.setitem(sys.modules, 'ctranslate2', SimpleNamespace(
        get_cuda_device_count=lambda: 1,
        get_supported_compute_types=lambda device: supported,
    ))
    assert cache._asr_backend() == expected


def test_asr_explicit_cuda_allows_float32_only_legacy_gpu(monkeypatch):
    monkeypatch.setenv('VNVOICE_ASR_DEVICE', 'cuda')
    monkeypatch.setitem(sys.modules, 'ctranslate2', SimpleNamespace(
        get_cuda_device_count=lambda: 1,
        get_supported_compute_types=lambda device: {'float32'},
    ))
    assert cache._asr_backend() == ('cuda', 'float32')


def test_asr_explicit_cuda_fails_if_no_device(monkeypatch):
    monkeypatch.setenv('VNVOICE_ASR_DEVICE', 'cuda')
    monkeypatch.setitem(sys.modules, 'ctranslate2', SimpleNamespace(
        get_cuda_device_count=lambda: 0,
        get_supported_compute_types=lambda device: set(),
    ))
    with pytest.raises(RuntimeError, match='compute type'):
        cache._asr_backend()


def test_asr_cpu_policy_does_not_probe_cuda(monkeypatch):
    monkeypatch.setenv('VNVOICE_ASR_DEVICE', 'cpu')
    monkeypatch.setitem(sys.modules, 'ctranslate2', SimpleNamespace(
        get_cuda_device_count=lambda: pytest.fail('must not probe CUDA'),
    ))
    assert cache._asr_backend() == ('cpu', 'int8')


def test_cuda_inventory_reports_gpu_memory_without_assuming_units(monkeypatch):
    import subprocess
    from vnvoice import gpu_runtime

    monkeypatch.setattr(gpu_runtime.shutil, 'which', lambda name: 'nvidia-smi' if name == 'nvidia-smi' else None)
    monkeypatch.setattr(gpu_runtime.subprocess, 'run', lambda *a, **k: SimpleNamespace(
        returncode=0,
        stdout='NVIDIA GeForce 940MX, 256, 4096, 582.78, 5.0\n',
        stderr='',
    ))
    monkeypatch.setitem(sys.modules, 'ctranslate2', SimpleNamespace(
        get_cuda_device_count=lambda: 1,
        get_supported_compute_types=lambda device: {'float32'},
    ))
    monkeypatch.setitem(sys.modules, 'onnxruntime', SimpleNamespace(get_available_providers=lambda: ['CPUExecutionProvider']))
    monkeypatch.setitem(sys.modules, 'cv2', SimpleNamespace(cuda=SimpleNamespace(getCudaEnabledDeviceCount=lambda: 0)))
    result = gpu_runtime.cuda_inventory()
    assert result['gpu_memory'] == [{
        'name': 'NVIDIA GeForce 940MX', 'used_mib': 256, 'total_mib': 4096,
        'driver_version': '582.78', 'compute_capability': '5.0',
    }]
