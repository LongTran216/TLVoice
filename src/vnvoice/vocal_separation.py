"""Opt-in Demucs CPU subprocess using an explicitly local model repository."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import wave
import re
import zipfile

from .decoded_audio_cache import digest, source_signature, source_unchanged
from .speech_first import check

MODEL = 'htdemucs'


def run_child(command, cancel, log, env=None, on_progress=None):
    check(cancel)
    with open(log, 'wb') as output:
        p = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, env=env,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        last=-1
        def update():
            nonlocal last
            if on_progress is None: return
            try:
                with open(log,'rb') as f:
                    f.seek(max(0,f.seek(0,2)-8192)); tail=f.read()
                values=[int(n) for n in re.findall(rb'(?<![0-9])([0-9]{1,3})%\|',tail) if int(n)<=100]
                if values and max(values)>last:
                    last=max(values); on_progress(last)
            except OSError: pass
        try:
            while p.poll() is None:
                check(cancel)
                update()
                time.sleep(.15)
            update()
            check(cancel)
            if p.returncode:
                with open(log, 'rb') as f:
                    f.seek(max(0, f.seek(0, 2)-4000))
                    detail = f.read().decode('utf-8', errors='replace')
                raise RuntimeError('Tách vocal thất bại: '+detail)
        finally:
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()


def model_files(repo):
    repo = Path(repo).resolve(strict=True)
    # htdemucs is a local bag with a single checkpoint in the official repository.
    yaml = repo / 'htdemucs.yaml'
    weights = repo / '955717e8-8726e21a.th'
    if not yaml.is_file() or not weights.is_file() or not weights.stat().st_size:
        raise ValueError('Cần htdemucs.yaml và checkpoint chính thức 955717e8-8726e21a.th trong thư mục model Demucs.')
    if yaml.stat().st_size>4096 or yaml.read_text(encoding='utf-8').strip()!="models: ['955717e8']":
        raise ValueError('Cấu hình htdemucs không đúng model được hỗ trợ.')
    if any(p!=weights for p in repo.glob('*.th') if p.stem.split('-')[0] in ('955717e8','htdemucs')):
        raise ValueError('Có checkpoint Demucs trùng tên; chỉ giữ model chính thức.')
    return [yaml, weights]


def validate_pcm(path, frames, cancel=None):
    with wave.open(str(path),'rb') as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes()) != (1,2,16000,frames):
            raise ValueError('Vocal không cùng số mẫu PCM với nguồn.')
        nonzero=False; count=0
        while block:=f.readframes(65536):
            check(cancel); count+=len(block); nonzero |= any(block)
        if count!=frames*2 or not nonzero:
            raise ValueError('Vocal trống hoặc PCM bị cắt.')


def separate_vocal(source, reference_pcm, target, *, python, repo, checkpoint_dir=None, cancel=None, progress=None):
    from .runtime_diagnostics import require_executable
    from .resource_runtime import cpu_budget, worker_environment, memory_snapshot
    from .region_model_cache import release
    from .media_integrity import ensure_distinct_audio_target
    from .cache_eviction import linked, fingerprint, safe_evict
    source=Path(source).resolve(strict=True); python=Path(python).resolve(strict=True)
    repo=Path(repo).resolve(strict=True); target=Path(target)
    ensure_distinct_audio_target(source,target)
    ensure_distinct_audio_target(reference_pcm,target)
    files=model_files(repo)
    ffmpeg=require_executable("ffmpeg")
    # Include local engine package files in the cache identity, not just python.exe.
    site=python.parent.parent/"Lib"/"site-packages"
    if site.is_dir():
        files += sorted(site.glob("demucs-*.dist-info/METADATA")) + sorted(site.glob("torch-*.dist-info/METADATA"))
    ffprobe=require_executable("ffprobe")
    files += [Path(ffmpeg),Path(ffprobe)]
    stamps=[source_signature(p) for p in [source,python,*files]]
    check(cancel)
    with wave.open(str(reference_pcm),'rb') as f: frames=f.getnframes()
    key=hashlib.sha256(json.dumps(['demucs-htdemucs-v2',stamps,digest(source,cancel),digest(reference_pcm,cancel)],sort_keys=True).encode()).hexdigest()
    root=Path(checkpoint_dir)/'vocal_cache' if checkpoint_dir is not None else None
    if root is not None and linked(root): root=None
    cached=root/(key+'.zip') if root is not None else None
    def unchanged():
        if not all(source_unchanged(p,s) for p,s in zip([source,python,*files],stamps)):
            raise RuntimeError('Nguồn hoặc model Demucs đã thay đổi.')
    if cached is not None and cached.is_file() and not linked(cached):
        try:
            with zipfile.ZipFile(cached) as z:
                info=z.getinfo('vocal.wav')
                if len(z.infolist())!=2 or info.file_size>frames*2+4096 or z.getinfo('meta.json').file_size>4096:
                    raise ValueError('invalid cache size')
                meta=json.loads(z.read('meta.json'))
                with z.open(info) as src,target.open('wb') as dst:
                    for block in iter(lambda:src.read(1024**2),b''):
                        check(cancel); dst.write(block)
                if meta!={'key':key,'sha256':digest(target,cancel)}: raise ValueError('invalid cache checksum')
                validate_pcm(target,frames,cancel); unchanged()
            if progress: progress(90,1000,'Dùng lại vocal đã tách')
            return True
        except InterruptedError: raise
        except (OSError,ValueError,EOFError,wave.Error,KeyError,zipfile.BadZipFile): pass
    release()
    snapshot=memory_snapshot()
    # Conservative estimate, not a measured peak: full-track tensors scale with duration.
    need=3*1024**3+frames*128
    if snapshot is not None and snapshot['available']<need:
        raise RuntimeError(f'Cần khoảng {need/1024**3:.1f} GiB RAM khả dụng để thử tách vocal CPU; chọn clip ngắn hơn hoặc dùng vocal đã tách.')
    threads=cpu_budget(4); env=worker_environment(threads)
    env.update(CUDA_VISIBLE_DEVICES='', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    env['PATH']=os.pathsep.join([str(Path(ffmpeg).parent),str(Path(ffprobe).parent),env.get('PATH','')])
    with tempfile.TemporaryDirectory(prefix='vnvoice_vocal_') as temp:
        work=Path(temp); log=work/'engine.log'; stereo=work/'input.wav'
        if progress: progress(15,1000,'Chuẩn bị âm thanh stereo cho Demucs')
        run_child([ffmpeg,'-nostdin','-xerror','-v','error','-i',str(source),'-map','0:a:0','-af','aresample=44100:async=1:first_pts=0','-ac','2','-ar','44100','-c:a','pcm_s16le',str(stereo)],cancel,log)
        if progress: progress(30,1000,'Tách giọng Demucs CPU · có thể mất nhiều phút')
        run_child([str(python),'-m','demucs','--repo',str(repo),'-n',MODEL,'-d','cpu','-j','1','--shifts','0','--two-stems','vocals','-o',str(work/'out'),str(stereo)],cancel,log,env,on_progress=(lambda percent: progress(30+round(55*percent/100),1000,f'Tách vocal Demucs CPU · {percent}%')) if progress else None)
        vocal=work/'out'/MODEL/'input'/'vocals.wav'
        if not vocal.is_file(): raise RuntimeError('Demucs không tạo vocals.wav.')
        decoded=work/'mono.wav'
        run_child([ffmpeg,'-nostdin','-v','error','-i',str(vocal),'-ac','1','-ar','16000','-c:a','pcm_s16le',str(decoded)],cancel,log)
        # Resampling may differ by a few samples. Reject larger discrepancies.
        with wave.open(str(decoded),'rb') as f:
            actual=f.getnframes()
            if abs(actual-frames)>16: raise ValueError('Vocal lệch thời lượng nguồn quá 1 ms.')
            with wave.open(str(target),'wb') as out:
                out.setparams((1,2,16000,0,'NONE','')); remaining=frames
                while remaining:
                    check(cancel); chunk=f.readframes(min(remaining,65536))
                    if not chunk: break
                    out.writeframesraw(chunk); remaining-=len(chunk)//2
                if remaining: out.writeframesraw(bytes(remaining*2))
        validate_pcm(target,frames,cancel); unchanged(); check(cancel)
        if cached is not None and target.stat().st_size<=256*1024**2:
            root.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=root,suffix='.tmp',delete=False) as tmp: staging=Path(tmp.name)
            try:
                with zipfile.ZipFile(staging,'w',compression=zipfile.ZIP_STORED) as z:
                    z.write(target,'vocal.wav'); z.writestr('meta.json',json.dumps({'key':key,'sha256':digest(target,cancel)}))
                check(cancel); os.replace(staging,cached)
            finally: staging.unlink(missing_ok=True)
            entries=[]
            for p in root.glob('*.zip'):
                if re.fullmatch(r'[0-9a-f]{64}\.zip',p.name) and not linked(p):
                    try: entries.append((p,fingerprint(p)))
                    except (OSError,ValueError): pass
            total=sum(stamp[2] for _,stamp in entries); count=len(entries)
            for p,stamp in sorted(entries,key=lambda item:item[1][3]):
                if total<=512*1024**2 and count<=8: break
                if p!=cached and safe_evict(root,p,stamp): total-=stamp[2]; count-=1
        if progress: progress(90,1000,'Đã tách vocal · chuẩn bị nhận dạng')
        return False
