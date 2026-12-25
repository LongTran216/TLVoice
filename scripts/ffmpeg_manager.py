"""Install Windows FFmpeg essentials locally; no administrator or global PATH needed."""
import os
import hashlib
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
from vnvoice.secure_http import urlopen
from vnvoice.runtime_diagnostics import ffmpeg_candidates
import zipfile
from pathlib import Path

URL = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'
ROOT = Path(__file__).resolve().parents[1]

def valid(folder):
    try:
        for name in ('ffmpeg.exe', 'ffprobe.exe'):
            subprocess.run([str(Path(folder)/name), '-version'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        return True
    except (OSError, subprocess.SubprocessError):
        return False

def extract_pair(archive, target):
    with zipfile.ZipFile(archive) as z:
        for name in ('ffmpeg.exe', 'ffprobe.exe'):
            matches = [i for i in z.infolist() if i.filename.endswith('/bin/'+name) and not i.is_dir()]
            if len(matches) != 1 or not 0 < matches[0].file_size < 300_000_000:
                raise ValueError('Invalid archive member: '+name)
            with z.open(matches[0]) as src, (target/name).open('wb') as dst:
                shutil.copyfileobj(src,dst)

def verify_checksum(path, expected):
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        raise ValueError("Invalid SHA256 checksum")
    with Path(path).open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected.lower():
        raise ValueError("FFmpeg SHA256 mismatch; download rejected")

def install(root=ROOT):
    target = root/'tools'/'ffmpeg'/'bin'
    for folder in ffmpeg_candidates(root):
        if valid(folder):
            print('FFmpeg already available:',folder); return folder
    if os.environ.get('VNVOICE_INSTALL_OFFLINE') == '1':
        raise RuntimeError('FFmpeg missing; offline install cannot download it')
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage=Path(tmp); archive=stage/'ffmpeg.zip'; binaries=stage/'bin'; binaries.mkdir()
        print('Downloading FFmpeg essentials:',URL,flush=True)
        with urlopen(URL,timeout=90) as response, archive.open('wb') as out:
            total=0
            expected=response.headers.get("Content-Length")
            last=time.monotonic()
            while chunk:=response.read(1024*1024):
                total+=len(chunk)
                if total>500_000_000: raise ValueError('Download too large')
                out.write(chunk)
                now=time.monotonic()
                if now-last >= 2:
                    print(f"FFmpeg downloaded {total/1048576:.1f} MiB" + (f" / {int(expected)/1048576:.1f} MiB" if expected and expected.isdigit() else ""), flush=True)
                    last=now
        print(f"FFmpeg download finished: {total/1048576:.1f} MiB; verifying checksum", flush=True)
        with urlopen(URL + ".sha256", timeout=30) as response:
            checksum = response.read(4096).decode("ascii").strip().split()[0]
        verify_checksum(archive, checksum)
        extract_pair(archive,binaries)
        if not valid(binaries): raise RuntimeError('FFmpeg validation failed')
        backup=stage/'old-bin'
        if target.exists(): target.rename(backup)
        try: binaries.rename(target)
        except OSError:
            if backup.exists(): backup.rename(target)
            raise
    print('FFmpeg ready:',target)
    return target

if __name__=='__main__': install()
