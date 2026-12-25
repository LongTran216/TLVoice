"""Conservative disk admission and cleanup of completed, abandoned workspaces."""
import math
import re
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from .composer_cache_manager import cache_lock, redirected

RESERVE = 16 * 1024**2
MARKER = '.mux-complete-v1'


def require_space(folder, needed=0):
    free = shutil.disk_usage(folder).free
    if free < needed + RESERVE:
        raise RuntimeError(f'Không đủ dung lượng ổ đĩa: cần khoảng {(needed+RESERVE)/1024**2:.1f} MiB, còn {free/1024**2:.1f} MiB')
    return free


def mux_budget(duration, cycle_bytes, cycle_seconds, audio_kbps):
    # Include container overhead and margin; estimate, not a guaranteed upper bound.
    return math.ceil(duration * (cycle_bytes / cycle_seconds + audio_kbps * 125) * 1.10)


@contextmanager
def workspace(parent):
    with tempfile.TemporaryDirectory(dir=parent, prefix='.vnvoice-compose-') as tmp:
        work = Path(tmp)
        with cache_lock(work):
            yield work


def mark_completed(work):
    (work / MARKER).write_text('vnvoice completed mux v1\n', encoding='ascii')


def maintain_completed(folder, clear=False, cancel=None):
    """Only consider marked workspaces with no live owner; never touch partial muxes."""
    stats = dict(files=0, bytes=0, removed=0, freed=0, skipped=False)
    for work in Path(folder).glob('.vnvoice-compose-*'):
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng')
        if redirected(work) or not work.is_dir(): continue
        marker = work / MARKER
        if redirected(marker) or not marker.is_file(): continue
        try:
            with cache_lock(work):
                if marker.read_text(encoding='ascii') != 'vnvoice completed mux v1\n': continue
                # Refuse redirects and unexpected nested directory structures.
                paths = list(work.rglob('*'))
                if any(redirected(p) for p in paths):
                    stats['skipped'] = True; continue
                def recognized(p):
                    rel = p.relative_to(work)
                    if len(rel.parts) == 1:
                        return p.name in {MARKER, '.lock', 'reference-cache', 'progress.txt', 'result.mp4', 'cycle.mp4', 'cycle.ffconcat', 'narration.ffconcat', 'music-cycle.wav', 'budget-retry.mp4'} or bool(re.fullmatch(r'(chapter-\d+\.wav|clip\d+\.mp4|(compression|target|fps)-(reference|ref|base|candidate|trial)\.(mp4|mkv))', p.name))
                    return len(rel.parts) == 2 and rel.parts[0] == 'reference-cache' and bool(re.fullmatch(r'(measure-)?[0-9a-f]{64}\.(mkv|json)', p.name))
                if any(not recognized(p) for p in paths):
                    stats['skipped'] = True; continue
                files = [p for p in paths if p.is_file() and p.name != '.lock']
                sizes = [(p, p.stat()) for p in files]
                stats['files'] += len(files)
                stats['bytes'] += sum(s.st_size for _,s in sizes)
                if clear:
                    for p,s in sizes:
                        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng')
                        # Keep marker until all other files have been removed.
                        if p == marker: continue
                        # Refresh link count: an earlier deletion may have removed a sibling link.
                        s = p.stat()
                        p.unlink(); stats['removed'] += 1
                        if s.st_nlink == 1: stats['freed'] += s.st_size
                    marker_stat = marker.stat()
                    marker.unlink(); stats['removed'] += 1
                    if marker_stat.st_nlink == 1: stats['freed'] += marker_stat.st_size
            if clear:
                # No new owner can acquire this unique workspace name.
                (work/'.lock').unlink(missing_ok=True)
                for p in sorted((p for p in work.rglob('*') if p.is_dir()), key=lambda p:len(p.parts), reverse=True): p.rmdir()
                work.rmdir()
        except InterruptedError: raise
        except (OSError, UnicodeError): stats['skipped'] = True
    return stats
