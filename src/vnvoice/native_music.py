"""Optional native ACE-Step DiT-only CPU integration; no Python package installation."""
import hashlib
import re
import math
from array import array
import json
import os
from pathlib import Path
from .managed_process import managed_popen
import subprocess
import sys
import time
import uuid
import wave

import psutil

BIN_URL = 'https://www.serveurperso.com/temp/acestep.cpp-win64/build/Release/'
MODEL_URL = 'https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/main/'
BINARIES = ('ace-synth.exe', 'ggml.dll', 'ggml-base.dll') + tuple('ggml-cpu-'+x+'.dll' for x in ('alderlake','cannonlake','cascadelake','haswell','icelake','sandybridge','skylakex','sse42','x64'))
MODELS = {
    'acestep-v15-turbo-Q4_K_M.gguf': '55b4d8514850f3d0f82536f37e99673aaf48df802b5ae5b153eea32a2e2daa5e',
    'Qwen3-Embedding-0.6B-Q8_0.gguf': '972f23255e46adfe744a0eb9a0039f3c63988f65753b0968d776e8b27168c321',
    'vae-BF16.gguf': '0599862ac5d15cd308e1d2e368373aea6c02e25ebd1737ad4a4562a0901b0ef8',
}
DEFAULT_ROOT = Path(os.environ.get('VNVOICE_PORTABLE_ROOT', str(Path(__file__).resolve().parents[2])))/'tools'/'acestep-native'
MIN_RAM = 6*1024**3


def digest(path, cancel=None):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while block:=f.read(1024*1024):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy')
            h.update(block)
    return h.hexdigest()


def verify(root, *, deep=False, cancel=None):
    root=Path(root).resolve(); exe=root/'bin'/'ace-synth.exe'; issues=[]
    for name in BINARIES:
        p=root/'bin'/name
        if not p.is_file() or p.stat().st_size<1024: issues.append('Thiếu hoặc hỏng '+name)
    for name, sha in MODELS.items():
        p=root/'models'/name
        if not p.is_file() or p.stat().st_size<1024: issues.append('Thiếu '+name); continue
        with p.open('rb') as f:
            if f.read(4)!=b'GGUF': issues.append('Sai định dạng '+name); continue
        if deep and digest(p,cancel)!=sha: issues.append('SHA256 không khớp '+name)
    # Automatic registry selection is safe only with the known model set.
    model_dir=root/'models'
    extras=sorted(p.name for p in model_dir.iterdir() if p.suffix.lower()=='.gguf' and p.name not in MODELS) if model_dir.is_dir() else []
    if extras: issues.append('Model GGUF ngoài bộ thử nghiệm; chuyển sang thư mục khác: '+', '.join(extras))
    manifest=root/'binary_hashes.json'
    if deep and not issues:
        if not manifest.is_file(): issues.append('Thiếu manifest binary; chạy INSTALL_MUSIC.bat')
        else:
            hashes=json.loads(manifest.read_text(encoding='utf-8'))
            for name in BINARIES:
                if digest(root/'bin'/name,cancel)!=hashes.get(name): issues.append('Binary đã thay đổi '+name)
    if deep and not issues:
        try:
            p=subprocess.run([str(exe),'--help'],cwd=exe.parent,capture_output=True,timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            msg=(p.stdout+p.stderr).decode('utf-8','replace')
            if '--device' not in msg or '--request' not in msg or '--models' not in msg: issues.append('CLI không tương thích: '+msg[-500:])
        except (OSError,subprocess.TimeoutExpired) as e: issues.append('Không chạy được CLI: '+str(e))
    return {'root':str(root),'ready':not issues,'issues':issues,'backend':'ACE-Step.cpp CPU DiT-only','available_ram_gib':round(psutil.virtual_memory().available/1024**3,2),'deep_checked':deep,'inference_tested':False,'model_selection':'automatic_known_bundle','models':list(MODELS)}


def install(root=DEFAULT_ROOT, *, cancel=None, progress=None):
    from .asr_setup import download
    if os.environ.get('VNVOICE_INSTALL_OFFLINE')=='1':
        return verify(root,deep=True,cancel=cancel)
    root=Path(root).resolve(); root.mkdir(parents=True,exist_ok=True)
    hashes={}; manifest=root/'binary_hashes.json'
    old=json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else {}
    for folder, names, base in [('bin',BINARIES,BIN_URL),('models',MODELS,MODEL_URL)]:
        dest=root/folder;dest.mkdir(exist_ok=True)
        for name in names:
            if cancel is not None and cancel.is_set():raise InterruptedError('Đã hủy')
            target=dest/name; expected=MODELS[name] if folder=='models' else old.get(name)
            if target.is_file() and expected and digest(target,cancel)==expected:
                if folder=='bin':hashes[name]=expected
                continue
            part=target.with_suffix(target.suffix+'.part')
            def report(done,total,_):
                if progress:progress(done,total,'ACE-Step · '+name)
            download(base+name,part,cancel=cancel,progress=report,limit=2*1024**3 if folder=='models' else 32*1024**2)
            with part.open('rb') as f: magic=f.read(4)
            sha=digest(part,cancel)
            if (folder=='models' and (magic!=b'GGUF' or sha!=expected)) or (folder=='bin' and magic[:2]!=b'MZ'):
                part.unlink(missing_ok=True);part.with_suffix('.json').unlink(missing_ok=True)
                raise RuntimeError('Tệp tải không hợp lệ: '+name)
            part.replace(target);part.with_suffix('.json').unlink(missing_ok=True)
            if folder=='bin':
                hashes[name]=sha
                # Keep partial installation resumable across interruption.
                tmp=manifest.with_suffix('.tmp');tmp.write_text(json.dumps({**old,**hashes},indent=2));tmp.replace(manifest)
    return verify(root,deep=True,cancel=cancel)


# Conservative product limits, not upstream model maximums.
VAE_PROFILES = {'safe': (256, 32), 'balanced': (384, 32), 'fast': (512, 32)}


def memory_policy(duration, profile='safe', low_memory=False):
    """Opt-in experiment, not a measured allocation forecast."""
    if profile not in VAE_PROFILES: raise ValueError('Cấu hình VAE không hợp lệ')
    if low_memory and profile != 'safe': raise ValueError('RAM thấp chỉ hỗ trợ VAE An toàn 256')
    required = MIN_RAM + (2*1024**3 if duration>60 or profile!='safe' else 0)
    return (4*1024**3 if low_memory else required, 1024**3 if low_memory else 512*1024**2)


def lyric_density(lyrics, duration):
    # Vietnamese space-delimited syllables; approximate planning heuristic only.
    plain = re.sub(r'\[[^\]]*\]', ' ', lyrics)
    count = len(re.findall(r'[^\W_]+', plain, re.UNICODE))
    recommended = max(15, math.ceil(count / 2.5 / 5) * 5 + 10)
    return {'units': count, 'recommended_seconds': recommended,
            'warning': count > max(0, duration - 5) * 3}


def log_progress(text):
    """Report observable milestones, not estimated wall-clock percentages."""
    if '[Ace-Synth] All done' in text: return 98, 'Engine đã ghi âm thanh'
    if '[VAE] Tiled decode done' in text: return 95, 'VAE giải mã xong'
    if '[VAE] Tiled decode:' in text:
        tiles = re.findall(r'Tiled decode: (\d+) tiles', text)
        return 75, 'VAE đang giải mã'+(f' · {tiles[-1]} tile' if tiles else '')
    if '[DiT-Generate] Total:' in text: return 70, 'Diffusion hoàn tất · nạp VAE'
    matches = re.findall(r'\[DiT\] Step (\d+)/(\d+)', text)
    if matches:
        i,n=map(int,matches[-1]); return min(69, 20+int(49*max(0,i-1)/max(n,1))), f'Diffusion bước {i}/{n}'
    if '[Encode-Text' in text: return 18, 'Đã mã hóa lời và phong cách'
    if '[Store] Load TextEnc' in text: return 10, 'Mã hóa văn bản'
    return 3, 'Đang nạp model'


def stage_metrics(text):
    result={}
    for key, pattern in [('dit_seconds', r'\[DiT-Generate\] Total: ([\d.]+) ms'), ('vae_seconds',r'\[VAE-Decode[^\]]*\] Decode: ([\d.]+) ms')]:
        found=re.findall(pattern,text)
        if found: result[key]=round(sum(map(float,found))/1000,3)
    return result


def audio_metrics(data):
    samples=array('h'); samples.frombytes(data)
    if sys.byteorder!='little': samples.byteswap()
    peak=max((abs(x) for x in samples),default=0)
    rms=math.sqrt(sum(x*x for x in samples)/max(1,len(samples)))
    return {'peak_dbfs':round(20*math.log10(max(peak,1)/32768),2), 'rms_dbfs':round(20*math.log10(max(rms,1)/32768),2), 'clipped_samples':sum(abs(x)>=32767 for x in samples)}


def request_data(duration=15,song=False,caption='',lyrics='',language='vi', *, bpm=90, seed=42, steps=8):
    if not isinstance(duration,int) or not 15<=duration<=180:raise ValueError('Thời lượng thử nghiệm 15–180 giây')
    if not isinstance(bpm,int) or not 30<=bpm<=240:raise ValueError('BPM phải từ 30 đến 240')
    if not isinstance(seed,int) or not 0<=seed<=2147483647:raise ValueError('Seed không hợp lệ')
    if not isinstance(steps,int) or not 1<=steps<=16:raise ValueError('Số bước phải từ 1 đến 16')
    if song and not lyrics.strip():lyrics='[Verse]\nNắng lên trên con đường\nGió hát bên dòng sông\n[Chorus]\nMột ngày mới bình yên'
    return {'caption':caption.strip() or ('Gentle Vietnamese pop ballad, acoustic piano, warm strings' if song else 'Gentle instrumental piano, cinematic, warm strings'), 'lyrics':lyrics.strip() if song else '[Instrumental]', 'duration':duration,'bpm':bpm,'keyscale':'C major','timesignature':'4','vocal_language':language if song else 'unknown','seed':seed,'inference_steps':steps,'guidance_scale':1.0,'shift':3.0,'task_type':'text2music','output_format':'wav16','synth_model':'','synth_batch_size':1}


from .resource_runtime import coordinated_external_model

@coordinated_external_model
def benchmark(root, output, duration=15, song=False, caption='', lyrics='', cancel=None, language='vi', *, bpm=90, seed=42, steps=8, progress=None, profile='safe', low_memory=False):
    req=request_data(duration,song,caption,lyrics,language,bpm=bpm,seed=seed,steps=steps)
    if profile not in VAE_PROFILES: raise ValueError('Cấu hình VAE không hợp lệ')
    chunk,overlap=VAE_PROFILES[profile]
    def notify(message, percent=None):
        if progress:progress(percent or 0,100 if percent is not None else 0,message)
    notify('Kiểm tra engine và SHA-256 model')
    report=verify(root,deep=True,cancel=cancel)
    if not report['ready']:raise RuntimeError('; '.join(report['issues']))
    required, reserve=memory_policy(duration,profile,low_memory)
    available=psutil.virtual_memory().available
    if available<required:raise RuntimeError(f'RAM khả dụng {available/1024**3:.2f} GiB / cần {required/1024**3:.0f} GiB. Giảm thời lượng hoặc chọn RAM thấp (VAE An toàn, thử nghiệm).')
    root=Path(root).resolve();output=Path(output).resolve()/('acestep_native_'+uuid.uuid4().hex[:12]);output.mkdir(parents=True)
    request=output/'request.json';request.write_text(json.dumps(req,ensure_ascii=False,indent=2),encoding='utf-8')
    exe=root/'bin'/'ace-synth.exe';cmd=[str(exe),'--models',str(root/'models'),'--device','CPU','--request',str(request),'--vae-chunk',str(chunk),'--vae-overlap',str(overlap)]
    start=time.monotonic();peak=0; min_available=psutil.virtual_memory().available
    result={'backend':'ACE-Step.cpp CPU DiT-only','requested_seconds':duration,'status':'failed','request':req,'model_selection':'automatic_known_bundle','model_files':list(MODELS),'low_memory_experimental':low_memory,'minimum_start_ram_mib':required/1024**2,'stop_ram_mib':reserve/1024**2,'vae_profile':profile,'vae_chunk':chunk,'vae_overlap':overlap,'lyric_density':lyric_density(req['lyrics'],duration) if song else None,'binary_sha256':digest(exe,cancel) if exe.is_file() else None}
    try:
        notify('Khởi động ACE-Step CPU · tự chọn model')
        with (output/'worker.log').open('wb') as log, managed_popen(
                cmd,cwd=output,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as p:
            try:
                try:process=psutil.Process(p.pid)
                except psutil.NoSuchProcess:process=None
                last_update=0.0
                while p.poll() is None:
                    if cancel is not None and cancel.is_set():raise InterruptedError('Đã hủy tạo nhạc')
                    available=psutil.virtual_memory().available;min_available=min(min_available,available)
                    try:
                        if process is not None:peak=max(peak,process.memory_info().rss)
                    except psutil.NoSuchProcess:pass
                    if time.monotonic()-last_update>=2:
                        last_update=time.monotonic()
                        with (output/'worker.log').open('rb') as detail:
                            detail.seek(max(0,detail.seek(0,2)-65536)); tail=detail.read().decode('utf-8','replace')
                        percent,stage=log_progress(tail)
                        notify(f'{stage} · {int(last_update-start)} giây · RSS {peak/1024**2:.0f} MiB · RAM trống {available/1024**3:.2f} GiB',percent)
                    if available<reserve:raise RuntimeError('RAM khả dụng quá thấp; đã dừng engine')
                    time.sleep(.25)
                if p.returncode:
                    log.flush()
                    with (output/'worker.log').open('rb') as detail:
                        detail.seek(max(0,detail.seek(0,2)-8192))
                        tail=detail.read().decode('utf-8','replace')
                    result['worker_tail']=tail
                    fatal=next((line for line in reversed(tail.splitlines()) if 'FATAL' in line),'')
                    raise RuntimeError(f'ACE-Step lỗi {p.returncode}: {fatal or "xem worker.log"}')
            finally:
                if p.poll() is None:
                    p.terminate()
                    try:p.wait(timeout=5)
                    except subprocess.TimeoutExpired:p.kill();p.wait()
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy tạo nhạc')
        notify('Kiểm tra WAV đầu ra')
        files=list(output.glob('*.wav'))
        if len(files)!=1:raise RuntimeError('Không tìm thấy đúng một WAV đầu ra')
        audio=files[0]
        with wave.open(str(audio),'rb') as w:
            rate=w.getframerate();channels=w.getnchannels();frames=w.getnframes();width=w.getsampwidth()
        actual=frames/rate
        if rate!=48000 or channels!=2 or width!=2 or abs(actual-duration)>1:raise RuntimeError('WAV đầu ra không đạt kiểm tra định dạng/thời lượng/tín hiệu')
        elapsed=time.monotonic()-start
        result.update(stage_metrics((output/'worker.log').read_text(encoding='utf-8',errors='replace')))
        from .music_quality import inspect_audio
        result.update(inspect_audio(audio,cancel,expected_frames=frames))
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy tạo nhạc')
        result.update(status='generated_needs_listening',audio=str(audio),actual_seconds=actual,sample_rate=rate,channels=channels,rtf=round(elapsed/actual,3))
    except Exception as exc:
        result['error']=str(exc)
        if isinstance(exc, InterruptedError):
            result['status']='cancelled'
            raise
        raise RuntimeError(str(exc)+' · '+str(output)) from exc
    finally:
        result.update(elapsed_seconds=round(time.monotonic()-start,3),peak_sampled_rss_mib=round(peak/1024**2,2),min_available_ram_mib=round(min_available/1024**2,2))
        (output/'benchmark.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return str(output/'benchmark.json')
