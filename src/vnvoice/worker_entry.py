"""Shared worker invocation for Python source and the windowed onedir executable."""
import sys
from pathlib import Path

KINDS = {'dubbing': 'vnvoice.dubbing_worker', 'book': 'vnvoice.book_worker',
         'speaker': 'vnvoice.speaker_worker', 'speaker_probe': 'vnvoice.speaker_probe',
         'model_smoke': 'vnvoice.model_smoke_worker'}
FLAG = '--vnvoice-worker'


def worker_command(kind, request):
    module = KINDS[kind]
    request = str(Path(request).resolve())
    if getattr(sys, 'frozen', False):
        return [sys.executable, FLAG, kind, request]
    return [sys.executable, '-m', module, request]


def dispatch_worker(argv):
    """Return None for GUI invocation; worker invocations must never start Qt."""
    if len(argv) < 2 or argv[1] != FLAG:
        return None
    if len(argv) != 4 or argv[2] not in KINDS:
        return 2
    request = Path(argv[3])
    if request.name != 'request.json' or not request.is_file():
        return 2
    old = sys.argv
    try:
        sys.argv = [argv[0], str(request.resolve())]
        # Explicit imports are visible to PyInstaller's analysis.
        if argv[2] == 'dubbing':
            from .dubbing_worker import main
        elif argv[2] == 'book':
            from .book_worker import main
        elif argv[2] == 'speaker':
            from .speaker_worker import main
        elif argv[2] == 'model_smoke':
            from .model_smoke_worker import main
        else:
            from .speaker_probe import main
        return main()
    finally:
        sys.argv = old
