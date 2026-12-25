"""Console-free GUI entry with native crash diagnostics and opt-in recovery."""
import ast
import faulthandler
import importlib
import tomllib
import logging
import os
import sys
import tempfile
from pathlib import Path


def source_release(root):
    """Read actual source, never imported bytecode or installed metadata."""
    init = root / 'src' / 'vnvoice' / '__init__.py'
    tree = ast.parse(init.read_text(encoding='utf-8'), filename=str(init))
    versions = [node.value.value for node in tree.body
                if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '__version__' for t in node.targets)
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)]
    if len(versions) != 1 or not versions[0]:
        raise RuntimeError('Cannot determine VNVoice source release')
    with (root / 'pyproject.toml').open('rb') as stream:
        declared = tomllib.load(stream)['project']['version']
    if declared != versions[0]:
        raise RuntimeError(f'Source release mismatch: {versions[0]} != {declared}')
    return versions[0]


def clear_source_bytecode(package):
    """Only generated Python caches inside the local package, no model/data files."""
    count = 0
    for folder, dirs, files in os.walk(package, followlinks=False, onerror=lambda exc: (_ for _ in ()).throw(exc)):
        # Do not traverse junctions or symlinks (including Windows reparse points).
        dirs[:] = [d for d in dirs if not (Path(folder) / d).is_symlink()
                   and not getattr((Path(folder) / d).lstat(), 'st_file_attributes', 0) & 0x400]
        for name in files:
            if name.endswith('.pyc'):
                (Path(folder) / name).unlink(missing_ok=True)
                count += 1
    return count


def prepare_local_source(root=None, *, force=False):
    if getattr(sys, 'frozen', False):
        return None
    root = Path(root or Path(__file__).resolve().parent).resolve()
    src = root / 'src'
    package = src / 'vnvoice'
    if not (package / 'main.py').is_file():
        return None
    version = source_release(root)
    # The release marker covers the local cache only. Never load stale files
    # from an externally redirected cache or delete that external directory.
    if sys.pycache_prefix is not None:
        logging.info('Using local source bytecode instead of external prefix %s', sys.pycache_prefix)
        sys.pycache_prefix = None
    marker = src / '.vnvoice-source-release'
    try:
        previous = marker.read_text(encoding='utf-8').strip()
    except (OSError, UnicodeError):
        previous = ''
    if force or previous != version:
        count = clear_source_bytecode(package)
        # Atomic marker; never mark success before cleanup succeeds.
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=src, delete=False) as stream:
            temp = Path(stream.name)
            stream.write(version + '\n')
        try:
            os.replace(temp, marker)
        finally:
            temp.unlink(missing_ok=True)
        logging.info('Source upgrade %s -> %s; removed %d bytecode files', previous or '(unknown)', version, count)
    sys.path.insert(0, str(src))
    importlib.invalidate_caches()
    return version, package


def verify_local_package(expected):
    import vnvoice
    if expected is not None:
        version, package = expected
        if Path(vnvoice.__file__).resolve() != (package / '__init__.py').resolve() or vnvoice.__version__ != version:
            raise RuntimeError(f'VNVoice package mismatch: expected {version} at {package}; loaded {vnvoice.__version__} at {vnvoice.__file__}. Close other instances and run VERIFY_ACTIVE_INSTALL.py --repair.')
    return vnvoice


def log_folder():
    base = Path(os.getenv('VNVOICE_DATA_DIR') or (Path(os.getenv('LOCALAPPDATA') or Path.home()) / 'VNVoice'))
    for folder in (base / 'logs', Path(tempfile.gettempdir()) / 'VNVoice-logs'):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / 'startup.log').open('a', encoding='utf-8'):
                pass
            return folder
        except OSError:
            continue
    raise OSError('No writable VNVoice log directory')


def launch():
    from logging.handlers import RotatingFileHandler
    folder = log_folder()
    handler = RotatingFileHandler(folder / 'startup.log', maxBytes=2_000_000, backupCount=3, encoding='utf-8')
    logging.basicConfig(level=logging.INFO, handlers=[handler], format='%(asctime)s %(levelname)s %(message)s', force=True)
    # Keep the file open throughout Qt's event loop, including native crashes.
    with (folder / f'native-{os.getpid()}.log').open('w', encoding='utf-8', buffering=1) as diagnostics:
        faulthandler.enable(file=diagnostics, all_threads=True)
        old_streams = sys.stdout, sys.stderr
        old_hook = sys.excepthook
        for name in ('stdout', 'stderr'):
            if getattr(sys, name) is None:
                setattr(sys, name, diagnostics)
        def report_error(kind, value, traceback):
            logging.error('Unhandled exception', exc_info=(kind, value, traceback))
        sys.excepthook = report_error
        try:
            safe = '--safe-start' in sys.argv or os.getenv('VNVOICE_SAFE_START') == '1'
            if safe:
                if '--safe-start' in sys.argv:
                    sys.argv.remove('--safe-start')
                os.environ['VNVOICE_SAFE_START'] = '1'
                os.environ.setdefault('QT_OPENGL', 'software')
                os.environ.setdefault('QT_QUICK_BACKEND', 'software')
            logging.info('Starting PID=%s Python=%s safe=%s executable=%s', os.getpid(), sys.version, safe, sys.executable)
            expected = prepare_local_source()
            vnvoice = verify_local_package(expected)
            logging.info('Version=%s package=%s', vnvoice.__version__, vnvoice.__file__)
            logging.info('Importing main module')
            from vnvoice.main import main
            logging.info('Entering GUI')
            main()
        except SystemExit as exc:
            logging.info('GUI exit code: %s', exc.code)
            raise
        except Exception:
            logging.exception('VNVoice startup failed')
            raise
        finally:
            faulthandler.disable()
            sys.stdout, sys.stderr = old_streams
            sys.excepthook = old_hook


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == "--vnvoice-worker":
        # The acceptance worker gets its own profile before any app imports/logs.
        if len(sys.argv) == 4 and sys.argv[2] == 'model_smoke':
            request = Path(sys.argv[3]).resolve()
            if request.name != 'request.json' or not request.is_file():
                raise SystemExit(2)
            os.environ['VNVOICE_DATA_DIR'] = str(request.parent / 'profile')
        # Windowed PyInstaller processes may have no stdout/stderr.
        with (log_folder() / f"worker-{os.getpid()}.log").open("a", encoding="utf-8", buffering=1) as stream:
            if sys.stdout is None:
                sys.stdout = stream
            if sys.stderr is None:
                sys.stderr = stream
            verify_local_package(prepare_local_source())
            from vnvoice.worker_entry import dispatch_worker
            raise SystemExit(dispatch_worker(sys.argv))
    launch()
