"""Explicit OCR provisioning; no Python dependency changes or silent downloads."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from .tesseract_runtime import resolve_tesseract

ROOT = Path(os.environ.get("VNVOICE_PORTABLE_ROOT") or Path(__file__).resolve().parents[2])
LANGS = frozenset(('chi_sim','chi_tra','eng','vie','jpn','kor'))
FLAGS = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def language_codes(language):
    codes = tuple(dict.fromkeys(language.split('+')))
    if not codes or any(c not in LANGS for c in codes):
        raise ValueError('Unsupported OCR language: '+language)
    return codes


def data_dir(profile, root=ROOT):
    if profile not in ('fast','best'):
        raise ValueError('Unknown OCR model profile')
    return Path(root)/'models'/'tesseract'/profile


def verify_model(exe, folder, lang):
    # Force actual model initialization, not merely a filename listing.
    image = b'P5\n64 64\n255\n'+bytes([255])*4096
    proc = subprocess.run([exe,'stdin','stdout','--tessdata-dir',str(folder),'-l',lang,'--psm','6'],input=image,capture_output=True,timeout=30,creationflags=FLAGS,env={**os.environ,'OMP_THREAD_LIMIT':'2'})
    if proc.returncode:
        raise RuntimeError('OCR model invalid: '+lang+' '+proc.stderr.decode('utf-8','replace')[-400:])


def ready_runtime(language, profile='system', root=ROOT):
    codes=language_codes(language)
    if profile=='system':
        return resolve_tesseract(root=root,required_languages=codes),None
    folder=data_dir(profile,root)
    exe=resolve_tesseract(root=root,required_languages=())
    missing=[c for c in codes if not (folder/(c+'.traineddata')).is_file()]
    if missing:
        raise RuntimeError('Thiếu model '+profile+': '+', '.join(missing)+'. Dùng nút Chuẩn bị OCR hoặc INSTALL_OCR.bat.')
    for c in codes: verify_model(exe,folder,c)
    return exe,folder


def prepare_ocr(language='chi_sim+eng', profile='fast', *, root=ROOT, offline=False, progress=None, cancel=None):
    from .secure_http import urlopen
    codes=language_codes(language)
    folder=data_dir(profile,root)
    offline=offline or os.environ.get('VNVOICE_INSTALL_OFFLINE')=='1' or os.environ.get('UV_OFFLINE','').lower() in ('1','true')
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('OCR setup cancelled')
    def update(n,stage):
        if progress: progress(n,len(codes)+1,stage)
        else: print(stage,flush=True)
    check()
    try: exe=resolve_tesseract(root=root,required_languages=())
    except RuntimeError:
        if offline or os.name!='nt': raise
        winget=shutil.which('winget')
        if not winget: raise RuntimeError('Không tìm thấy winget. Cài Tesseract thủ công hoặc đặt engine vào engines/tesseract.')
        update(0,'Installing Tesseract with winget (Windows may request elevation)')
        # User initiated setup; package manager verifies installer integrity.
        subprocess.run([winget,'install','--id','UB-Mannheim.TesseractOCR','--exact','--accept-package-agreements','--accept-source-agreements'],check=True,timeout=900,creationflags=FLAGS)
        exe=resolve_tesseract(root=root,required_languages=())
    update(1,'Tesseract ready: '+exe)
    for i,c in enumerate(codes,1):
        check(); target=folder/(c+'.traineddata')
        if target.is_file():
            try: verify_model(exe,folder,c)
            except RuntimeError:
                if offline: raise
            else:
                update(i+1,'Reusing '+c); continue
        if offline: raise RuntimeError('Offline: missing model '+str(target))
        folder.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            stage=Path(temp); file=stage/target.name
            url=f'https://raw.githubusercontent.com/tesseract-ocr/tessdata_{profile}/main/{c}.traineddata'
            with urlopen(url,timeout=60) as response, file.open('wb') as out:
                total=0
                while chunk:=response.read(256*1024):
                    check(); total+=len(chunk)
                    if total>100_000_000: raise ValueError('OCR model exceeds size limit')
                    out.write(chunk)
                if total<1024: raise ValueError('OCR model download incomplete')
            verify_model(exe,stage,c)
            check()
            os.replace(file,target)
        update(i+1,'Verified '+c)
    return {'exe':exe,'profile':profile,'directory':str(folder),'languages':list(codes)}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--language',default='chi_sim+eng');p.add_argument('--profile',choices=('fast','best','system'),default='fast');p.add_argument('--offline',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
    try:
        if a.check or a.profile=='system': print(ready_runtime(a.language,a.profile))
        else: print(prepare_ocr(a.language,a.profile,offline=a.offline))
    except Exception as e: print('OCR setup failed:',e);return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
