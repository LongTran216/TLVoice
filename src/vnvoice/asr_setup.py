"""Explicit optional Sherpa model installation; never called at startup."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from urllib.request import Request
from .secure_http import urlopen
import shutil
import ssl
import time
from urllib.error import URLError
from .chinese_asr import VERIFIERS, inspect_asr, model_files
from .model_manager import app_root
from .production_runtime import ProjectLock

RELEASES = {'paraformer-zh':'sherpa-onnx-paraformer-zh-small-2024-03-09', 'sensevoice':'sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17','zipformer-vi':'sherpa-onnx-zipformer-vi-30M-int8-2026-02-09'}
BASE = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/'
FILES = ('model.int8.onnx','tokens.txt')
LIMIT = 1024**3

def check_cancel(cancel):
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy chuẩn bị model')

def certificate_failure(exc):
    while exc is not None:
        if isinstance(exc,ssl.SSLCertVerificationError): return True
        if isinstance(exc,URLError) and isinstance(exc.reason,ssl.SSLCertVerificationError): return True
        exc=exc.__cause__
    return False


def curl_command(url, target, *, limit=LIMIT):
    # Only trusted Windows system curl, no .curlrc and no insecure redirects.
    exe=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'curl.exe'
    return [str(exe),'--disable','--fail','--location','--proto','=https','--proto-redir','=https',
            '--silent','--show-error','--connect-timeout','30','--max-time','1800',
            '--max-filesize',str(limit),'--output',str(target),url]


def curl_download(url, part, *, cancel=None, progress=None, limit=LIMIT):
    if os.name!='nt': raise RuntimeError('Windows curl fallback is unavailable')
    with tempfile.TemporaryDirectory(dir=part.parent,prefix='.curl-asr-') as tmp:
        target=Path(tmp)/'download'; cmd=curl_command(url,target,limit=limit)
        if not Path(cmd[0]).is_file(): raise RuntimeError('Không tìm thấy curl.exe hệ thống Windows')
        with tempfile.TemporaryFile() as log, subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
            try:
                while proc.poll() is None:
                    check_cancel(cancel)
                    size=target.stat().st_size if target.exists() else 0
                    if size>limit: raise RuntimeError('Model archive quá lớn')
                    if progress: progress(size,0,f'Tải qua Windows curl · {size/1048576:.1f} MiB')
                    time.sleep(.5)
                if proc.returncode:
                    log.seek(0); raise RuntimeError('Windows curl thất bại: '+log.read(4096).decode(errors='replace'))
                check_cancel(cancel)
                if not target.is_file() or not 0<target.stat().st_size<=limit: raise RuntimeError('Gói tải không hợp lệ')
                size=target.stat().st_size
                # Never label an incomplete replacement as a completed download.
                part.with_suffix('.json').unlink(missing_ok=True)
                os.replace(target,part)
                part.with_suffix('.json').write_text(json.dumps({'url':url,'total':size,'etag':''}))
                if progress: progress(size,size,'Tải qua Windows curl hoàn tất')
            finally:
                if proc.poll() is None: proc.kill();proc.wait()


def download(url, part, *, cancel=None, progress=None, limit=LIMIT):
    """Resume only with matching strong ETag and validated byte range."""
    meta=part.with_suffix('.json')
    try: old=json.loads(meta.read_text())
    except (OSError, ValueError): old={}
    offset=part.stat().st_size if part.exists() else 0
    etag=old.get('etag','')
    check_cancel(cancel)
    # rc14 did not record total; this exact legacy release size is known.
    legacy_total=77920048 if url==BASE+RELEASES['paraformer-zh']+'.tar.bz2' else 0
    if offset>0 and old.get('url')==url and offset==old.get('total',legacy_total):
        if progress: progress(offset,offset,'Dùng lại gói model đã tải')
        return
    resume=offset>0 and old.get('url')==url and etag.startswith('"')
    headers={'Accept-Encoding':'identity','User-Agent':'VNVoice-model-installer'}
    if resume: headers.update(Range=f'bytes={offset}-', **{'If-Range':etag})
    check_cancel(cancel)
    try: response=urlopen(Request(url,headers=headers),timeout=30)
    except Exception as exc:
        if resume and getattr(exc,'code',None)==416:
            part.unlink(missing_ok=True);meta.unlink(missing_ok=True)
            return download(url,part,cancel=cancel,progress=progress,limit=limit)
        if os.name=='nt' and certificate_failure(exc):
            if progress: progress(0,0,'Python SSL thất bại; thử Windows curl (vẫn xác thực HTTPS)')
            return curl_download(url,part,cancel=cancel,progress=progress,limit=limit)
        raise
    with response as r:
        tag=r.headers.get('ETag',''); length=int(r.headers.get('Content-Length','0')); status=r.status
        if status==206:
            match=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',r.headers.get('Content-Range',''))
            if not resume or tag!=etag or not match or int(match[1])!=offset or int(match[2])+1!=int(match[3]) or length!=int(match[3])-offset: raise RuntimeError('Phản hồi tải tiếp không hợp lệ')
            total=int(match[3]); mode='ab'
        elif status==200:
            offset=0;total=length;mode='wb'
        else: raise RuntimeError(f'HTTP {status}')
        if total>limit: raise RuntimeError('Model archive quá lớn')
        with part.open(mode) as out:
            meta.write_text(json.dumps({'url':url,'etag':tag,'total':total}))
            while True:
                check_cancel(cancel); block=r.read(1024*1024)
                if not block: break
                offset+=len(block)
                if offset>limit or (total and offset>total): raise RuntimeError('Kích thước tải không hợp lệ')
                out.write(block)
                if progress: progress(offset,total,'Tải model ASR · bytes')
        if total and offset!=total: raise RuntimeError('Tải model chưa đủ; có thể chạy lại')

def extract(archive, stage, release, *, cancel=None, files=FILES):
    found=set()
    with tarfile.open(archive,'r:bz2') as tar:
        for member in tar:
            check_cancel(cancel)
            name=member.name.removeprefix('./')
            if name not in {release+'/'+f for f in files}: continue
            leaf=name.rsplit('/',1)[1]
            if leaf in found or not member.isfile() or not 0<member.size<=LIMIT: raise ValueError('Archive model không hợp lệ')
            with tar.extractfile(member) as src, (stage/leaf).open('xb') as dst:
                while True:
                    check_cancel(cancel); b=src.read(1024*1024)
                    if not b: break
                    dst.write(b)
            found.add(leaf)
    if found!=set(files): raise ValueError('Archive thiếu file model bắt buộc: '+', '.join(sorted(set(files)-found)))

def probe(name, path, *, cancel=None):
    # Isolate native ONNX failures in source installs; frozen runtime uses in-process probe.
    if getattr(sys,'frozen',False): raise RuntimeError('Hãy chuẩn bị và kiểm tra model bằng INSTALL_ASR.bat trước khi đóng gói Portable EXE.')
    code='from vnvoice.asr_setup import probe_local; import sys; probe_local(sys.argv[1],sys.argv[2])'
    # File-backed output avoids deadlocking on a full subprocess pipe.
    with tempfile.TemporaryFile() as log, subprocess.Popen([sys.executable,'-u','-c',code,name,str(path)], stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
        import time
        deadline=time.monotonic()+180
        try:
            while proc.poll() is None:
                check_cancel(cancel)
                if time.monotonic()>deadline: raise TimeoutError('Model probe quá thời gian')
                time.sleep(.15)
            if proc.returncode:
                log.seek(max(0,log.seek(0,os.SEEK_END)-16384))
                detail=log.read().decode('utf-8',errors='replace').strip()
                raise RuntimeError(f'Kiểm tra suy luận {name} thất bại ({proc.returncode})\n{detail}')
        finally:
            if proc.poll() is None: proc.kill();proc.wait()

def probe_local(name,path):
    import numpy as np
    from .chinese_asr import create_recognizer
    r=create_recognizer(name,'vi' if name=='zipformer-vi' else 'zh',path); s=r.create_stream(); s.accept_waveform(16000,np.zeros(16000,dtype=np.float32)); r.decode_stream(s); str(s.result.text)

def verify_hashes(path, files=FILES):
    manifest=Path(path)/'installation.json'
    if not manifest.exists(): return False  # manually installed, inference still tested
    hashes=json.loads(manifest.read_text())['sha256']
    for name in files:
        with (Path(path)/name).open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()!=hashes[name]:
                raise RuntimeError('Model đã thay đổi hoặc bị hỏng: '+name+'; chạy INSTALL_ASR.bat --repair')
    return True

def prepare_asr(name, root=None, *, allow_network=False, repair=False, cancel=None, progress=None, import_root=None):
    if name not in VERIFIERS: raise ValueError('Model ASR không hỗ trợ')
    files=model_files(name)
    if repair and not allow_network and import_root is None: raise PermissionError("Sửa model cần cho phép Internet")
    root=Path(root or app_root()).resolve(); target=Path(inspect_asr(name,root)['path']); target.parent.mkdir(parents=True,exist_ok=True)
    cache=root/'data'/'asr_downloads';cache.mkdir(parents=True,exist_ok=True)
    with_lock=ProjectLock(cache/(name+'.lock'));with_lock.acquire()
    try:
        if inspect_asr(name,root)['ready'] and not repair:
            verify_hashes(target,files)
            if progress: progress(0,0,'Kiểm tra suy luận model hiện có')
            probe(name,target,cancel=cancel);return inspect_asr(name,root)
        release=RELEASES[name];part=cache/(name+'.part')
        # Explicit local import, never silently trust a different model directory.
        local_dir=None; local_archive=None
        if import_root is not None:
            base=Path(import_root).resolve()
            for candidate in (base/'models'/'asr'/name,base/name,base/release,*((base,) if base.name in (name,release) else ())):
                if candidate.resolve()!=target.resolve() and all((candidate/f).is_file() and 0<(candidate/f).stat().st_size<=LIMIT for f in files):
                    local_dir=candidate;break
            for candidate in (base/(release+'.tar.bz2'),base/'data'/'asr_downloads'/(release+'.tar.bz2')):
                if candidate.is_file() and 0<candidate.stat().st_size<=LIMIT:
                    local_archive=candidate;break
            # A complete installer cache is safe to attempt; extraction and inference still required.
            cached=base/'data'/'asr_downloads'/(name+'.part')
            if local_archive is None and cached.is_file():
                try:
                    meta=json.loads(cached.with_suffix('.json').read_text())
                    if meta.get('url')==BASE+release+'.tar.bz2' and meta.get('total')==cached.stat().st_size and 0<cached.stat().st_size<=LIMIT:
                        local_archive=cached
                except (OSError,ValueError): pass
        if local_dir is None and local_archive is None and not allow_network:
            try:
                meta=json.loads(part.with_suffix('.json').read_text())
                if meta.get('url')==BASE+release+'.tar.bz2' and meta.get('total')==part.stat().st_size and 0<part.stat().st_size<=LIMIT:
                    local_archive=part
            except (OSError,ValueError): pass
        if local_dir is None and local_archive is None:
            if not allow_network: raise PermissionError('Chưa có model; dùng --import-root hoặc cho phép tải Internet')
            download(BASE+release+'.tar.bz2',part,cancel=cancel,progress=progress)
        if progress: progress(0,0,'Giải nén và kiểm tra suy luận')
        with tempfile.TemporaryDirectory(dir=target.parent,prefix='.asr-stage-') as temp:
            stage=Path(temp)/'model';stage.mkdir()
            if local_dir is not None:
                verify_hashes(local_dir,files)
                for file in files:
                    check_cancel(cancel);shutil.copyfile(local_dir/file,stage/file)
            else:
                try: extract(local_archive or part,stage,release,cancel=cancel,**({"files":files} if name=="zipformer-vi" else {}))
                except (tarfile.TarError,ValueError,EOFError):
                    if local_archive is None:
                        part.unlink(missing_ok=True);part.with_suffix('.json').unlink(missing_ok=True)
                    raise
            probe(name,stage,cancel=cancel);check_cancel(cancel)
            hashes={}
            for file in files:
                with (stage/file).open('rb') as stream: hashes[file]=hashlib.file_digest(stream,'sha256').hexdigest()
            (stage/'installation.json').write_text(json.dumps({'release':release,'sha256':hashes,'probe':'silence inference passed'}))
            backup=target.with_name(target.name+'.previous')
            if backup.exists(): raise RuntimeError('Còn bản sao model trước đó: '+str(backup)+'; kiểm tra trước khi sửa tiếp')
            if target.exists(): target.rename(backup)
            try: stage.rename(target)
            except BaseException:
                if backup.exists(): backup.rename(target)
                raise
            if backup.exists():
                shutil.rmtree(backup)
        if local_dir is None and local_archive is None:
            part.unlink(missing_ok=True);part.with_suffix('.json').unlink(missing_ok=True)
        return inspect_asr(name,root)
    finally: with_lock.release()
