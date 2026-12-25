"""Bounded, read-only model duplicate audit; never recommends deleting paths."""
import hashlib
import os
import stat
from collections import defaultdict
from pathlib import Path

EXTENSIONS = {'.onnx', '.gguf', '.safetensors', '.bin', '.pt', '.pth', '.ckpt', '.nemo', '.ort', '.tflite'}


def _link(s):
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, 'st_file_attributes', 0) & 1024)


def _signature(s):
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def _digest(path, before):
    # Recheck identity and metadata before and after reading; not a lock.
    if _link(path.lstat()) or _signature(path.lstat()) != _signature(before):
        raise OSError('Tệp thay đổi trước khi đọc')
    h = hashlib.sha256()
    with path.open('rb') as f:
        if _signature(os.fstat(f.fileno())) != _signature(before):
            raise OSError('Tệp thay đổi khi mở')
        remaining = before.st_size
        while remaining:
            chunk = f.read(min(1024 * 1024, remaining))
            if not chunk: raise OSError('Tệp bị rút ngắn khi đọc')
            h.update(chunk)
            remaining -= len(chunk)
        if _signature(os.fstat(f.fileno())) != _signature(before):
            raise OSError('Tệp thay đổi khi đọc')
    after = path.lstat()
    if _link(after) or _signature(after) != _signature(before):
        raise OSError('Tệp thay đổi sau khi đọc')
    return h.hexdigest()


def audit_duplicates(roots, *, min_bytes=1024*1024, max_entries=100000, hash_budget=16*2**30):
    """Scan selected roots; extensionless HF blobs included, no symlink traversal."""
    buckets = defaultdict(list)
    seen_paths, seen_files = set(), set()
    warnings, groups = [], []
    visited = hashed = aliases = 0
    complete = True
    def warn(message):
        nonlocal complete
        complete = False
        if len(warnings) < 100: warnings.append(message)
    stack = [Path(p).expanduser().absolute() for p in roots if p]
    while stack and visited < max_entries:
        p = stack.pop()
        key = os.path.normcase(os.path.abspath(p))
        if key in seen_paths: continue
        seen_paths.add(key)
        visited += 1
        try:
            # Also reject linked ancestors, including a root supplied through a junction.
            if any(_link(a.lstat()) for a in (p, *p.parents)):
                warn(f'Bỏ qua liên kết: {p}'); continue
            s = p.lstat()
            if stat.S_ISDIR(s.st_mode):
                with os.scandir(p) as entries:
                    for e in entries:
                        if visited + len(stack) >= max_entries:
                            warn('Đạt giới hạn số mục'); break
                        stack.append(Path(e.path))
            elif stat.S_ISREG(s.st_mode) and s.st_size >= min_bytes and (p.suffix.lower() in EXTENSIONS or p.parent.name == 'blobs'):
                identity = (s.st_dev, s.st_ino)
                if s.st_ino and identity in seen_files:
                    aliases += 1; continue
                if s.st_ino: seen_files.add(identity)
                buckets[s.st_size].append((p,s))
        except OSError as exc:
            warn(f'{p}: {exc}')
    if stack: warn('Đạt giới hạn số mục')
    for size, entries in sorted(buckets.items()):
        if len(entries) < 2: continue
        if size * len(entries) > hash_budget - hashed:
            warn(f'Bỏ qua nhóm {size} byte do giới hạn đọc'); continue
        by_hash = defaultdict(list)
        for p,s in entries:
            hashed += size
            try:
                by_hash[_digest(p,s)].append((p,s))
            except OSError as exc:
                warn(f'{p}: {exc}')
        for digest, matches in by_hash.items():
            valid = []
            for p,s in matches:
                try:
                    current = p.lstat()
                    if _link(current) or _signature(current) != _signature(s): raise OSError('Tệp thay đổi')
                    valid.append(p)
                except OSError as exc: warn(f'{p}: {exc}')
            if len(valid) > 1:
                groups.append({'sha256':digest,'bytes_each':size,'paths':[str(p) for p in valid], 'duplicate_logical_bytes':size*(len(valid)-1)})
    return {'groups':groups,'visited':visited,'hash_bytes':hashed,'hardlink_aliases':aliases,'complete':complete,'warnings':warnings}


def format_duplicates(result):
    lines = ['ĐỐI CHIẾU MODEL TRÙNG NỘI DUNG (CHỈ ĐỌC)', 'Không xác định model dư thừa; không xóa hoặc tạo hard link.',
             f"Nhóm trùng: {len(result['groups'])} | Hard link bỏ qua: {result['hardlink_aliases']} | Ngân sách đọc đã dùng: {result['hash_bytes']/2**30:.3f} GiB",
             f"Phạm vi: {'đã quét trong giới hạn' if result['complete'] else 'chưa đầy đủ'}"]
    for group in result['groups']:
        lines.extend(['', f"SHA-256: {group['sha256']}", f"Dung lượng logic bản sao: {group['duplicate_logical_bytes']/2**30:.3f} GiB (không phải dung lượng thu hồi)", *group['paths']])
    lines.extend('CẢNH BÁO: '+w for w in result['warnings'])
    return '\n'.join(lines)
