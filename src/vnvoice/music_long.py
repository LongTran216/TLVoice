"""Sequential long music production, bounded PCM memory and atomic publication."""
import json
import math
import shutil
import time
import uuid
from .music_quality import inspect_audio
from .music_arrangement import arrangement_rows
from pathlib import Path

RATE=48000

def plan(duration, limit=60, overlap=1):
    if type(duration) is not int or duration<15 or limit not in (30,60,120,180) or not 0<=overlap<=5:
        raise ValueError('Thời lượng tối thiểu 15 giây; cấu hình phân đoạn không hợp lệ')
    count=max(1,math.ceil((duration-overlap)/(limit-overlap)))
    total=duration+(count-1)*overlap
    q,r=divmod(total,count)
    return [q+(i<r) for i in range(count)]

def split_lyrics(text, count):
    # Preserve every word in original order; prefer line boundaries when possible.
    lines=text.splitlines()
    if count==1:return [text]
    if len(lines)<count and len(text.split())>=count:
        words=text.split();return [' '.join(words[i*len(words)//count:(i+1)*len(words)//count]) for i in range(count)]
    result=[]
    for i in range(count):
        a=i*len(lines)//count;b=(i+1)*len(lines)//count
        result.append('\n'.join(lines[a:b]).strip() or '[Instrumental]')
    return result

def cancelled(cancel):
    if cancel is not None and cancel.is_set():raise InterruptedError('Đã hủy tạo nhạc')

def atomic_json(path, obj):
    from .atomic_storage import write_json
    write_json(path, obj, indent=2, allow_nan=True, durable=True)

def join_audio(parts, lengths, target, overlap, cancel=None):
    import numpy as np
    import soundfile as sf
    if not lengths or len(parts)!=len(lengths) or type(overlap) is not int or overlap<0 or any(type(n) is not int or n<=0 for n in lengths) or (len(lengths)>1 and any(n<2*overlap for n in lengths)):
        raise ValueError('Kế hoạch ghép không hợp lệ')
    cross=RATE*overlap
    expected=(sum(lengths)-(len(lengths)-1)*overlap)*RATE
    tmp=target.with_name(f'.{target.stem}.{uuid.uuid4().hex}.partial.wav')
    try:
        with sf.SoundFile(str(tmp),'w',samplerate=RATE,channels=2,subtype='PCM_16',format='RF64' if expected*4>=0xffff0000 else 'WAV') as out:
            tail=None
            for i,(path,seconds) in enumerate(zip(parts,lengths,strict=True)):
                cancelled(cancel)
                with sf.SoundFile(str(path)) as src:
                    if src.samplerate!=RATE or src.channels!=2 or abs(len(src)-seconds*RATE)>RATE:raise ValueError('Phân đoạn WAV không hợp lệ')
                    remaining=seconds*RATE
                    def read(n):
                        nonlocal remaining
                        cancelled(cancel); a=src.read(n,dtype='float32',always_2d=True);remaining-=n
                        if len(a)<n:a=np.pad(a,((0,n-len(a)),(0,0)))
                        return a
                    if tail is not None and cross:
                        head=read(cross); weights=np.linspace(0,1,cross,dtype=np.float32)[:,None]
                        out.write(tail*(1-weights)+head*weights)
                    keep=cross if i<len(parts)-1 else 0
                    while remaining>keep:out.write(read(min(65536,remaining-keep)))
                    tail=read(keep) if keep else None
        cancelled(cancel)
        with sf.SoundFile(str(tmp)) as check:
            if len(check)!=expected:raise RuntimeError('Sai thời lượng ghép')
        quality=inspect_audio(tmp,cancel,expected_frames=expected)
        cancelled(cancel)
        tmp.replace(target)
        return quality
    finally:tmp.unlink(missing_ok=True)

def generate(root, output, duration=15, song=False, caption='', lyrics='', cancel=None, language='vi', *, bpm=90, seed=42, steps=8, progress=None, profile='safe', low_memory=False, segment_limit=60, overlap=1, resume=None):
    from . import native_music as native
    if type(duration) is not int or duration<15:raise ValueError('Thời lượng tối thiểu 15 giây')
    # Preserve native single-pass for short tracks; long mode is independent generations.
    base=Path(output).resolve();base.mkdir(parents=True,exist_ok=True)
    lengths=plan(duration,segment_limit,overlap)
    if song and not lyrics.strip():lyrics=native.request_data(15,True)['lyrics']
    settings=dict(root=str(Path(root).resolve()),duration=duration,song=song,caption=caption,lyrics=lyrics,language=language,bpm=bpm,seed=seed,steps=steps,profile=profile,low_memory=low_memory,segment_limit=segment_limit,overlap=overlap)
    job=Path(resume).resolve() if resume else base/('acestep_long_'+uuid.uuid4().hex[:12])
    if not job.is_relative_to(base) or job==base:raise ValueError('Checkpoint phải nằm trong thư mục báo cáo')
    job.mkdir(parents=True,exist_ok=bool(resume)); manifest=job/'production.json'
    state=json.loads(manifest.read_text(encoding='utf-8')) if resume else dict(settings=settings,segments=[],status='running')
    if state['settings']!=settings:raise ValueError('Thông số checkpoint không khớp')
    # Refuse resume after engine/model identity changes when files are available.
    engine_files=[Path(root)/'bin'/'ace-synth.exe',*(Path(root)/'models'/name for name in native.MODELS)]
    identity=[(str(p.resolve()),p.stat().st_size,p.stat().st_mtime_ns) for p in engine_files if p.is_file()]
    identity=[list(x) for x in identity]
    if resume and state.get('engine_identity')!=identity:raise ValueError('Engine/model đã thay đổi từ checkpoint')
    state['engine_identity']=identity
    # Old checkpoints retain the original allocation to avoid mixing arrangements.
    arrangement_version=state.get('arrangement_version',1) if resume else 2
    state['arrangement_version']=arrangement_version
    start=time.monotonic();state['status']='running';state.pop('error',None);atomic_json(manifest,state)
    try:
        cancelled(cancel)
        # Account for already validated segments below; recheck free space before each write.
        def require_space(seconds):
            if shutil.disk_usage(job).free<seconds*RATE*4+64*1024**2:raise RuntimeError('Không đủ dung lượng đĩa')
        arrangement=arrangement_rows(lengths,overlap,lyrics,song) if arrangement_version==2 else None
        chunks=[r['lyrics'] for r in arrangement] if arrangement is not None else split_lyrics(lyrics,len(lengths))
        if arrangement is not None: atomic_json(job/'arrangement.json',arrangement)
        paths=[];reports=[]
        for i,seconds in enumerate(lengths):
            cancelled(cancel)
            existing=next((x for x in state['segments'] if x['index']==i),None)
            if existing:
                p=(job/existing['audio']).resolve()
                if p.is_relative_to(job) and p.is_file() and native.digest(p,cancel)==existing['sha256']:
                    try:
                        inspect_audio(p,cancel)
                        import soundfile as sf
                        if abs(sf.info(str(p)).frames-seconds*RATE)>RATE: raise ValueError('Sai thời lượng checkpoint')
                    except (ValueError, OSError, RuntimeError):
                        pass
                    else:
                        paths.append(p);reports.append(existing)
                        if progress:progress(int((i+1)*95/len(lengths)),100,f'Khôi phục đoạn {i+1}/{len(lengths)}')
                        continue
                state['segments'].remove(existing)
            require_space(seconds+duration)
            def update(d,t,msg):
                if progress:progress(min(94,int((i+(d/max(t,1) if t else 0))*95/len(lengths))),100,f'Đoạn {i+1}/{len(lengths)} · {msg}')
            # Same prompt/key/BPM, varied deterministic seed; no latent continuation.
            section=chunks[i]; vocal=song and section!='[Instrumental]'
            report=Path(native.benchmark(root,job,seconds,vocal,caption,section,cancel,language,bpm=bpm,seed=(seed+i)%2147483648,steps=steps,progress=update,profile=profile,low_memory=low_memory))
            r=json.loads(report.read_text(encoding='utf-8')); p=Path(r['audio']).resolve()
            if not p.is_relative_to(job):raise RuntimeError('Đường dẫn phân đoạn không hợp lệ')
            quality=inspect_audio(p,cancel)
            entry=dict(quality=quality,index=i,audio=str(p.relative_to(job)),sha256=native.digest(p,cancel),rss=r.get('peak_sampled_rss_mib',0));state['segments'].append(entry);atomic_json(manifest,state);paths.append(p);reports.append(entry)
        if progress:progress(95,100,'Ghép chuyển tiếp và kiểm tra thời lượng')
        require_space(duration)
        target=job/'music.wav';quality=join_audio(paths,lengths,target,overlap,cancel)
        elapsed=time.monotonic()-start
        result=dict(quality=quality,status='generated_needs_listening',audio=str(target),actual_seconds=duration,requested_seconds=duration,elapsed_seconds=round(elapsed,3),rtf=round(elapsed/duration,3),peak_sampled_rss_mib=max((r['rss'] for r in reports),default=0),segments=len(lengths),continuity='independent_crossfade',arrangement_version=arrangement_version,checkpoint=str(job),sample_rate=RATE,channels=2)
        atomic_json(job/'benchmark.json',result);state['status']='complete';atomic_json(manifest,state)
        if progress:progress(100,100,'Hoàn tất')
        return str(job/'benchmark.json')
    except BaseException as exc:
        state['status']='cancelled' if isinstance(exc,InterruptedError) else 'failed';state['error']=str(exc);atomic_json(manifest,state)
        if isinstance(exc,InterruptedError):raise InterruptedError(f'{exc} · Checkpoint: {job}') from exc
        if isinstance(exc,Exception):raise RuntimeError(f'{exc} · Checkpoint: {job}') from exc
        raise
