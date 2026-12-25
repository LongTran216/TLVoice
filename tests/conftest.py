"""Configure local tools and isolate test data before collection."""
import os
from pathlib import Path
import sys
import tempfile


def pytest_configure(config):
    root = Path(__file__).resolve().parents[1]
    previous = os.environ.get('PYTHONPATH')
    entries = [str(root / 'src'), str(root)]
    entries += [x for x in (previous or '').split(os.pathsep) if x and x not in entries]
    os.environ['PYTHONPATH'] = os.pathsep.join(entries)

    def restore_pythonpath():
        if previous is None:
            os.environ.pop('PYTHONPATH', None)
        else:
            os.environ['PYTHONPATH'] = previous
    config.add_cleanup(restore_pythonpath)

    # The acceptance runner already supplies a private profile and initializes it.
    # Direct pytest invocations must not fall back to the user's normal profile.
    if not os.environ.get('VNVOICE_DATA_DIR'):
        if 'vnvoice.config' in sys.modules:
            raise RuntimeError('VNVoice configuration already loaded; run pytest in a fresh process with an isolated VNVOICE_DATA_DIR')
        profile = tempfile.TemporaryDirectory(prefix='vnvoice-pytest-')
        previous_profile = os.environ.get('VNVOICE_DATA_DIR')
        os.environ['VNVOICE_DATA_DIR'] = profile.name

        def cleanup_profile():
            try:
                profile.cleanup()
            finally:
                if previous_profile is None:
                    os.environ.pop('VNVOICE_DATA_DIR', None)
                else:
                    os.environ['VNVOICE_DATA_DIR'] = previous_profile
        config.add_cleanup(cleanup_profile)
    from vnvoice.db import init_db
    init_db()
    from vnvoice.runtime_diagnostics import configure_ffmpeg
    configure_ffmpeg()
