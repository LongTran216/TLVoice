"""Explicit pip download-cache cleanup; never modify installed packages or uv cache."""
import subprocess
import sys


def pip_cache(action='info', *, confirmation='', runner=subprocess.run):
    if action not in ('info', 'purge'):
        raise ValueError('Unsupported cache operation')
    if action == 'purge' and confirmation != 'PURGE PIP':
        raise ValueError('Explicit confirmation required')
    result = runner([sys.executable, '-m', 'pip', '--disable-pip-version-check', 'cache', action],
                    capture_output=True, text=True, errors='replace', timeout=120, shell=False)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or 'pip cache failed').strip())
    return result.stdout.strip()
