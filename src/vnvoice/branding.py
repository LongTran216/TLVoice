"""Optional user branding assets; never requires an icon to start."""
import os
from pathlib import Path
from PySide6.QtGui import QIcon


def branding_dir():
    root = Path(os.environ.get('VNVOICE_PORTABLE_ROOT', Path(__file__).resolve().parents[2]))
    return root / 'assets' / 'branding'


def brand_icon():
    folder = branding_dir()
    for name in ('app.ico', 'app.png', 'logo.png'):
        path = folder / name
        if path.is_file():
            icon = QIcon(str(path))
            if not icon.isNull():
                return icon
    return QIcon()
