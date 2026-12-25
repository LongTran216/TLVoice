from pathlib import Path
from unittest.mock import patch
from vnvoice.tesseract_runtime import candidates, resolve_tesseract


def test_portable_candidate(tmp_path):
    paths = list(candidates(root=tmp_path, environ={'PATH':''}))
    assert tmp_path / 'engines/tesseract/tesseract.exe' in paths


def test_missing_runtime_fails_with_guidance(tmp_path):
    try:
        resolve_tesseract(root=tmp_path, environ={'ProgramFiles':str(tmp_path), 'ProgramFiles(x86)':str(tmp_path),'PATH':''})
    except RuntimeError as exc:
        assert 'chi_sim' in str(exc)
    else:
        assert False


def test_available_runtime_validates_language(tmp_path):
    exe = tmp_path / 'engines/tesseract/tesseract.exe'
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b'dummy')
    class Result:
        returncode = 0
        stderr = ''
        stdout = 'List of available languages (2):\nchi_sim\neng\n'
    with patch('vnvoice.tesseract_runtime.subprocess.run',return_value=Result()) as run:
        assert resolve_tesseract(root=tmp_path,environ={'PATH':''}) == str(exe)
        assert run.call_count == 2
