"""Explicit Windows source maintenance commands, never mutate a live environment."""
from pathlib import Path

SETUP_COMMANDS = (
    ('Python & thư viện', 'INSTALL.bat', 'Cài môi trường Python và các thư viện bắt buộc.'),
    ('Model mặc định', 'INSTALL_ALL.bat', 'Cài môi trường và tải các model mặc định; cần Internet.'),
    ('Sherpa & model cơ bản', 'INSTALL_MODELS.bat', 'Tải model cơ bản và Sherpa theo script hiện có.'),
    ('Whisper', 'INSTALL_ASR.bat', 'Tải model nhận dạng; xem tùy chọn trong script.'),
    ('FFmpeg', 'INSTALL_FFMPEG.bat', 'Cài hoặc kiểm tra công cụ xử lý audio/video.'),
    ('OCR', 'INSTALL_OCR.bat', 'Cài hoặc kiểm tra OCR.'),
    ('Phân nhóm giọng', 'INSTALL_VOICE_CLASSIFIER.bat', 'Cài thư viện và model phân nhóm chất giọng Nam/Nữ.'),
    ('ACE-Step', 'INSTALL_MUSIC.bat', 'Cài môi trường tạo nhạc.'),
    ('ACE-Step model', 'INSTALL_MUSIC_MODELS.bat', 'Tải model tạo nhạc.'),
    ('Kiểm tra toàn bộ', 'VERIFY_ALL.bat', 'Kiểm tra cài đặt theo script hiện có.'),
)

def powershell_command(project, script):
    if script not in {row[1] for row in SETUP_COMMANDS}:
        raise ValueError('Unknown maintenance script')
    root = Path(project).resolve()
    if not (root / script).is_file():
        return None
    # PowerShell single quotes are escaped by doubling; script is allowlisted.
    return "Set-Location -LiteralPath '" + str(root).replace("'", "''") + "'; & '.\\" + script + "'"
