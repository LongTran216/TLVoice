"""Readable, Windows-safe names for GUI deliverables. Never rename input media."""
from datetime import datetime
from pathlib import Path, PureWindowsPath
import re
import os
import errno
import unicodedata
import shutil
import tempfile


def safe_component(value, limit=90):
    text = unicodedata.normalize('NFC', str(value or ''))
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', text)
    text = re.sub(r'\s+', '_', text).strip(' ._')[:limit].rstrip(' ._') or 'VNVoice'
    if re.match(r'^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)', text, re.I):
        text = '_' + text
    return text


def suggested_path(folder, source, task, suffix, *, language='', title='', now=None):
    if not re.fullmatch(r'\.[a-zA-Z0-9]{1,8}', suffix):
        raise ValueError('Đuôi file không hợp lệ')
    stem = title or (PureWindowsPath(str(source)).stem if source else 'VNVoice')
    pieces = [safe_component(stem), safe_component(task, 32)]
    if language:
        pieces.append(safe_component(language, 24))
    pieces.append((now or datetime.now()).strftime('%Y%m%d-%H%M%S'))
    return Path(folder) / ('__'.join(pieces) + suffix.lower())


def available_path(path, reserved=()):
    path = Path(path)
    keys = {str(Path(x).resolve()).casefold() for x in reserved}
    for n in range(1, 10000):
        p = path if n == 1 else path.with_name(f'{path.stem}__{n:02d}{path.suffix}')
        if not p.exists() and str(p.resolve()).casefold() not in keys:
            return p
    raise RuntimeError('Không tìm được tên đầu ra chưa sử dụng')


def publish_subtitles(cues, path, writer):
    """Stage first, then exclusively create a new destination; never overwrite."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent, prefix='.subtitle-') as tmp:
        staged = Path(tmp) / ('result' + path.suffix)
        writer(cues, staged)
        for _ in range(100):
            target = available_path(path)
            try:
                os.link(staged, target)
                return target
            except FileExistsError:
                continue
            except OSError as exc:
                if exc.errno not in (errno.EPERM, errno.EACCES, errno.EXDEV, errno.ENOSYS, errno.ENOTSUP, errno.EINVAL):
                    raise
            try:
                dest = target.open('xb')
            except FileExistsError:
                continue
            try:
                with dest, staged.open('rb') as src:
                    shutil.copyfileobj(src, dest)
            except BaseException:
                target.unlink(missing_ok=True)
                raise
            return target
    raise RuntimeError('Không thể lưu phụ đề: trùng tên liên tục')
