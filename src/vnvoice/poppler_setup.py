"""Locate and explicitly provision PDF rendering tools for scanned PDF OCR."""
import os
import shutil
import subprocess
from pathlib import Path
from .model_manager import app_root


def candidates(root=None):
    root=Path(root or app_root())
    if os.environ.get('VNVOICE_POPPLER_BIN'):
        yield Path(os.environ['VNVOICE_POPPLER_BIN'])
    yield root/'tools'/'poppler'/'Library'/'bin'
    yield root/'tools'/'poppler'/'bin'
    for name in ('pdfinfo','pdftoppm'):
        path=shutil.which(name)
        if path: yield Path(path).parent
    if os.name=='nt' and os.environ.get('LOCALAPPDATA'):
        packages=Path(os.environ['LOCALAPPDATA'])/'Microsoft'/'WinGet'/'Packages'
        for package in sorted(packages.glob('oschwartz10612.Poppler*')):
            yield from package.glob('*/Library/bin')
            yield package/'Library'/'bin'


def find_poppler(root=None):
    suffix='.exe' if os.name=='nt' else ''
    for folder in candidates(root):
        try:
            for tool in ('pdfinfo','pdftoppm'):
                subprocess.run([str(folder/(tool+suffix)),'-v'],check=True,timeout=10,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            return folder
        except (OSError,subprocess.SubprocessError): continue
    return None


def prepare_poppler(*,offline=False):
    path=find_poppler()
    if path: return path
    if offline or os.getenv('VNVOICE_INSTALL_OFFLINE')=='1': raise RuntimeError('Thiếu Poppler; offline không tải. Đặt VNVOICE_POPPLER_BIN hoặc tools/poppler/Library/bin.')
    winget=shutil.which('winget')
    if os.name!='nt' or not winget: raise RuntimeError('Cần Poppler hoặc Windows WinGet để cài tự động.')
    subprocess.run([winget,'install','--id','oschwartz10612.Poppler','--exact','--architecture','x64','--accept-package-agreements','--accept-source-agreements'],check=True,timeout=900,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    path=find_poppler()
    if not path: raise RuntimeError('Poppler chưa tìm thấy sau khi cài; mở PowerShell mới hoặc đặt VNVOICE_POPPLER_BIN.')
    return path


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--offline',action='store_true');a=p.parse_args()
    print(prepare_poppler(offline=a.offline))
