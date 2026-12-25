from pathlib import Path
from vnvoice.runtime_diagnostics import find_executable, require_executable, dependency_report


def test_find_ffmpeg_in_env_folder(tmp_path, monkeypatch):
    monkeypatch.setattr('vnvoice.runtime_diagnostics.shutil.which', lambda name: None)
    monkeypatch.setenv('VNVOICE_FFMPEG_BIN', str(tmp_path))
    exe = tmp_path / 'ffmpeg'
    exe.write_text('stub')
    if __import__('os').name == 'nt':
        exe = tmp_path / 'ffmpeg.exe'
        exe.write_text('stub')
    assert find_executable('ffmpeg') == str(exe)


def test_missing_binary_has_actionable_error(monkeypatch):
    monkeypatch.setattr('vnvoice.runtime_diagnostics.find_executable', lambda name: None)
    try:
        require_executable('ffmpeg')
    except RuntimeError as exc:
        assert 'VNVOICE_FFMPEG_BIN' in str(exc)
    else:
        assert False


def test_report_has_both_tools():
    report = dependency_report()
    assert 'ffmpeg:' in report and 'ffprobe:' in report
