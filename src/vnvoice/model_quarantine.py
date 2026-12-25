"""Explicit, reversible quarantine of HF model repos; explicit confirmed deletion only after quarantine.

Only direct model repositories in the configured HF hub may move. Relative
snapshot links must remain inside the repo. No arbitrary paths from manifests
are trusted. A pending manifest precedes rename, so interrupted moves recover.
External programs must be stopped by the user before moving a shared cache.
"""
import json
import os
from pathlib import Path
import re
import stat
import shutil
import uuid
from .model_cache_audit import classify

_ID = re.compile(r'[0-9a-f]{32}\Z')
_REPO = re.compile(r'models--[A-Za-z0-9_.-]+(?:--[A-Za-z0-9_.-]+)?\Z')


def _link(p):
    s = p.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, 'st_file_attributes', 0) & 0x400)


def _hub(cache_dir=None):
    if cache_dir is None:
        from huggingface_hub.constants import HF_HUB_CACHE
        cache_dir = HF_HUB_CACHE
    p = Path(cache_dir).expanduser().absolute()
    if not p.is_dir() or _link(p) or p.resolve() != p:
        raise ValueError('Cache không tồn tại hoặc có đường dẫn liên kết; không di chuyển.')
    return p


def _repo_name(name):
    if not isinstance(name, str) or not _REPO.fullmatch(name) or '..' in name or name.endswith('.'):
        raise ValueError('Tên repository không hợp lệ.')
    return name


def _eligible(name):
    _repo_name(name)
    if classify(name.replace('models--', '', 1).replace('--', '/')).startswith('Bảo vệ'):
        raise ValueError('Model được bảo vệ.')


def _tree_safe(repo):
    if not repo.is_dir() or _link(repo):
        raise ValueError('Repository không phải thư mục thật.')
    def fail(exc):
        raise exc
    for base, dirs, files in os.walk(repo, followlinks=False, onerror=fail):
        for name in dirs + files:
            p = Path(base) / name
            if _link(p):
                # Windows junctions and absolute links cannot safely relocate.
                if not p.is_symlink() or p.is_dir():
                    raise ValueError('Liên kết thư mục không được hỗ trợ.')
                target = Path(os.readlink(p))
                if target.is_absolute() or not p.resolve().is_relative_to(repo.resolve()):
                    raise ValueError('Liên kết ngoài repository; không di chuyển.')
                if not p.exists():
                    raise ValueError('Liên kết snapshot bị hỏng.')
            elif not (p.is_dir() or p.is_file()):
                raise ValueError('Tệp đặc biệt không được hỗ trợ.')


def _store(hub, create=False):
    p = hub.parent / (hub.name + '.vnvoice-quarantine')
    if create:
        p.mkdir(exist_ok=True)
    if p.exists() and (not p.is_dir() or _link(p) or p.resolve() != p):
        raise ValueError('Thư mục cách ly không an toàn.')
    return p


def _entry(store, token):
    if not isinstance(token, str) or not _ID.fullmatch(token):
        raise ValueError('Mã cách ly không hợp lệ.')
    p = store / token
    if not p.is_dir() or _link(p):
        raise ValueError('Mục cách ly không hợp lệ.')
    return p


def _manifest(entry):
    p = entry / 'restore.json'
    if not p.is_file() or _link(p) or p.stat().st_size > 4096:
        raise ValueError('Manifest không hợp lệ.')
    data = json.loads(p.read_text(encoding='utf-8'))
    if data.get('version') != 1:
        raise ValueError('Phiên bản manifest không hợp lệ.')
    return _repo_name(data.get('repo'))


def quarantine(name, cache_dir=None):
    """Move one repo only; never copy, delete or overwrite existing content."""
    hub = _hub(cache_dir)
    _eligible(name)
    source = hub / name
    _tree_safe(source)
    store = _store(hub, create=True)
    token = uuid.uuid4().hex
    entry = store / token
    entry.mkdir()
    with (entry / 'restore.json').open('x', encoding='utf-8') as f:
        json.dump({'version': 1, 'repo': name}, f)
        f.flush()
        os.fsync(f.fileno())
    # Same filesystem rename; no shutil.move fallback across volumes.
    # Destination is inside a freshly created private entry.
    source.rename(entry / 'payload')
    return token


def payload_bytes(repo):
    """Logical size, excluding snapshot links and counting hardlinks once."""
    _tree_safe(repo)
    size = 0
    seen = set()
    def fail(exc):
        raise exc
    for base, _, files in os.walk(repo, followlinks=False, onerror=fail):
        for name in files:
            p = Path(base) / name
            if _link(p):
                continue
            info = p.stat()
            key = (info.st_dev, info.st_ino)
            if info.st_ino and key in seen:
                continue
            if info.st_ino:
                seen.add(key)
            size += info.st_size
    return size


def inventory(cache_dir=None):
    hub = _hub(cache_dir)
    store = _store(hub)
    rows = []
    if not store.exists():
        return rows
    for entry in sorted(store.iterdir()):
        if not _ID.fullmatch(entry.name):
            continue
        try:
            name = _manifest(_entry(store, entry.name))
            payload = entry / 'payload'
            if (entry / 'purge.started').exists() or (entry / 'purge.started').is_symlink():
                status = 'purge_interrupted' if payload.exists() or payload.is_symlink() else 'purged'
            elif payload.is_dir() and not _link(payload):
                status = 'conflict' if (hub / name).exists() else 'ready'
            elif payload.exists() or payload.is_symlink():
                status = 'invalid'
            else:
                status = 'no_payload'
            size = payload_bytes(payload) if status in ('ready', 'conflict') else 0
            rows.append({'id': entry.name, 'name': name, 'status': status, 'path': str(entry), 'bytes': size})
        except (ValueError, OSError, TypeError, AttributeError):
            rows.append({'id': entry.name, 'name': 'Manifest lỗi', 'status': 'invalid', 'path': str(entry), 'bytes': None})
    return rows


def restore(token, cache_dir=None):
    hub = _hub(cache_dir)
    entry = _entry(_store(hub), token)
    name = _manifest(entry)
    source = entry / 'payload'
    if (entry / 'purge.started').exists() or (entry / 'purge.started').is_symlink():
        raise ValueError('Đã bắt đầu xóa; không khôi phục dữ liệu có thể thiếu.')
    _tree_safe(source)
    dest = hub / name
    if dest.exists() or dest.is_symlink():
        raise FileExistsError('Repository đích đã tồn tại; không ghi đè.')
    source.rename(dest)
    # Keep the manifest as a recoverable audit trail, with no payload.
    return str(dest)


def purge(token, cache_dir=None, *, confirmation):
    """Delete only a quarantined payload, retaining its audit trail.

    Requires exact repository name. No automatic retry after partial deletion.
    All other AI processes must be stopped; concurrent external writes are unsupported.
    """
    hub = _hub(cache_dir)
    entry = _entry(_store(hub), token)
    name = _manifest(entry)
    _eligible(name)
    if confirmation != name:
        raise ValueError('Tên xác nhận không khớp repository.')
    source = entry / 'payload'
    marker = entry / 'purge.started'
    if marker.exists() or marker.is_symlink():
        raise ValueError('Đã bắt đầu xóa; cần kiểm tra thủ công.')
    if (hub / name).exists() or (hub / name).is_symlink():
        raise ValueError('Model đã xuất hiện lại trong cache; không xóa.')
    _tree_safe(source)
    with marker.open('x', encoding='utf-8') as f:
        f.write(name)
        f.flush()
        os.fsync(f.fileno())
    shutil.rmtree(source)
    return name
