"""Bounded in-process source digest reuse, with Windows change-time validation.

Never persist metadata-only identities; unsupported filesystems fall back to hashing.
"""
import os
from collections import OrderedDict
from threading import Lock

_lock = Lock()
_entries = OrderedDict()
# Bound concurrent full-file hashing without holding the global LRU lock.
_digest_locks = tuple(Lock() for _ in range(64))
LIMIT = 64


def change_token(path):
    if os.name != 'nt':
        return os.stat(path).st_ctime_ns
    # On Windows st_ctime is creation time, not a content-change indicator.
    # Obtain the actual NT file change time, or decline memoization.
    try:
        import ctypes
        import msvcrt
        from ctypes import wintypes
        class Basic(ctypes.Structure):
            _fields_ = [(n, ctypes.c_longlong) for n in ('creation','access','write','change')] + [('attributes', wintypes.DWORD)]
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        query = kernel.GetFileInformationByHandleEx
        query.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
        query.restype = wintypes.BOOL
        # Restrict reuse to local NTFS volumes, where ChangeTime is supported.
        volume_path = kernel.GetVolumePathNameW
        volume_path.argtypes = (wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD)
        volume_path.restype = wintypes.BOOL
        root_buffer = ctypes.create_unicode_buffer(32768)
        if not volume_path(os.path.realpath(path), root_buffer, len(root_buffer)):
            return None
        root = root_buffer.value
        if not root or root.startswith('\\\\'):
            return None
        drive_type = kernel.GetDriveTypeW
        drive_type.argtypes = (wintypes.LPCWSTR,)
        drive_type.restype = wintypes.UINT
        if drive_type(root) != 3:
            return None
        fs = ctypes.create_unicode_buffer(64)
        volume = kernel.GetVolumeInformationW
        volume.argtypes = (wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, wintypes.LPWSTR, wintypes.DWORD)
        volume.restype = wintypes.BOOL
        if not volume(root, None, 0, None, None, None, fs, len(fs)) or fs.value.upper() != 'NTFS':
            return None
        with open(path, 'rb') as f:
            info = Basic()
            if query(msvcrt.get_osfhandle(f.fileno()), 0, ctypes.byref(info), ctypes.sizeof(info)) and info.change > 0:
                return info.change
    except (OSError, ValueError, AttributeError):
        pass
    return None


def memoized_digest(path, signature, digest, check, cancel, *, namespace="raw-file-v1"):
    check(cancel)
    identity = os.path.normcase(os.path.realpath(path))
    lock = _digest_locks[hash(identity) % len(_digest_locks)]
    while not lock.acquire(timeout=.1):
        check(cancel)
    try:
        check(cancel)
        return _memoized_digest_locked(path, signature, digest, check, cancel, namespace)
    finally:
        lock.release()


def _memoized_digest_locked(path, signature, digest, check, cancel, namespace):
    before = signature(path)
    token = change_token(path)
    key = (namespace, before, token)
    if token is not None:
        with _lock:
            cached = _entries.get(key)
            if cached is not None:
                _entries.move_to_end(key)
        if cached is not None:
            check(cancel)
            if signature(path) != before or change_token(path) != token:
                raise RuntimeError('Nguồn đã thay đổi khi tra cứu hash')
            return cached, True
    result = digest(path, cancel)
    check(cancel)
    if signature(path) != before or change_token(path) != token:
        raise RuntimeError('Nguồn đã thay đổi khi tính hash')
    if token is not None:
        with _lock:
            _entries[key] = result
            _entries.move_to_end(key)
            while len(_entries) > LIMIT:
                _entries.popitem(last=False)
    return result, False
