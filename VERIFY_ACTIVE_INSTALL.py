"""Verify the same local source selected by the launcher; --repair forces cache cleanup."""
import importlib.metadata
from pathlib import Path
import sys
from run_vnvoice import prepare_local_source, source_release, verify_local_package

root = Path(__file__).resolve().parent
expected = source_release(root)
print('THU MUC MA NGUON:', root)
print('PHIEN BAN MA NGUON:', expected)
try:
    prepared = prepare_local_source(root, force='--repair' in sys.argv)
    if prepared is None:
        raise RuntimeError('Local source package is missing')
    vnvoice = verify_local_package(prepared)
    print('VNVOICE DANG IMPORT:', vnvoice.__file__)
    print('PHIEN BAN DANG CHAY:', vnvoice.__version__)
    try:
        print('METADATA CAI DAT (co the cu):', importlib.metadata.version('vnvoice'))
    except importlib.metadata.PackageNotFoundError:
        pass
except Exception as exc:
    print('KET QUA: KHONG KHOP:', exc)
    raise SystemExit(1)
print('KET QUA: DUNG MA NGUON VA PHIEN BAN')
