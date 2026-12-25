"""Single-flight background library operations; no Qt access in workers."""
from concurrent.futures import Future
from threading import Thread


def scan_snapshot(directory):
    from .voice_storage import _directory_snapshot
    root, files = _directory_snapshot(directory)
    entries = []
    for file in files:
        stat = file.stat()
        entries.append((file.name, stat.st_size, stat.st_mtime_ns, stat.st_ino, stat.st_dev, stat.st_ctime_ns))
    return (str(root), tuple(entries)), (root, files)


class VoiceScanWorker:
    def __init__(self, scanner=scan_snapshot, *, normalize=str):
        self.scanner = scanner
        self.normalize = normalize
        self.pending = None
        self.generation = 0

    def invalidate(self):
        self.generation += 1

    def start(self, directory):
        if self.pending is not None:
            return False
        directory = self.normalize(directory)
        future = Future()
        self.pending = (self.generation, directory, future)
        def run():
            try:
                future.set_result(self.scanner(directory))
            except Exception as exc:
                future.set_exception(exc)
        Thread(target=run, daemon=True, name='voice-library-scan').start()
        return True

    def poll(self, directory):
        if self.pending is None or not self.pending[2].done():
            return None
        generation, requested, future = self.pending
        self.pending = None
        if generation != self.generation or requested != self.normalize(directory):
            return None
        return future.result()


def library_operation(request):
    """Single-flight I/O, including DB repair and status checks. No Qt access.

    The caller keeps the directory fixed while a request is in flight. An
    approved deletion is always revalidated by voice_storage before commit.
    """
    from .voice_storage import (reconcile_voice_library, plan_voice_library_sync,
                                remove_missing_voice_records, voice_reference_status)
    from .db import list_voices
    directory, mode, approved, previous = request
    if mode == 'plan':
        return {'plan': plan_voice_library_sync(directory, remove_missing=True)}
    if mode in ('remove_all', 'remove_selected'):
        records = list_voices() if mode == 'remove_all' else approved
        records = [r for r in records if r and voice_reference_status(r['reference_path']) == 'missing']
        return {'removal_plan': records}
    result = None
    error = None
    signature = None
    if mode == 'remove_apply':
        removed = remove_missing_voice_records(approved)
        result = {'removed': len(removed), 'approved': len(approved)}
    else:
        try:
            signature, snapshot = scan_snapshot(directory)
            if mode == 'auto' and previous is not None:
                voices = list_voices()
                statuses = {v['id']: voice_reference_status(v['reference_path']) for v in voices}
                if (signature, voices, statuses) == previous:
                    return {'unchanged': True}
            result = reconcile_voice_library(directory, snapshot=snapshot, remove_missing=False)
            if mode == 'apply':
                removed = remove_missing_voice_records(approved)
                result['removed'] = len(removed)
                result['missing'] = [name for name in result['missing'] if name not in removed]
        except (OSError, RuntimeError) as exc:
            if mode == 'apply':
                raise
            error = str(exc)
            signature = None
    voices = list_voices()
    statuses = {v['id']: voice_reference_status(v['reference_path']) for v in voices}
    return {'signature': signature, 'voices': voices, 'statuses': statuses, 'result': result, 'error': error}
