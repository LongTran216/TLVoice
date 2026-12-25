"""Portable, opt-in CPU runtime. No changes to Python dependencies or PATH."""
from .task_outcome import ResourceDeferred, ModelIntegrityError
import argparse, hashlib, json, os, shutil, subprocess, tempfile, time, zipfile
from pathlib import Path
from contextlib import ExitStack
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[2]
MODEL='Qwen3.5-4B-Q4_K_M.gguf'
MODEL_URL='https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/resolve/8d43d97/'+MODEL
MODEL_SHA='217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14'
RUNTIME='llama-b13043-bin-win-cpu-x64.zip'
RUNTIME_URL='https://github.com/ggml-org/llama.cpp/releases/download/b13043/'+RUNTIME
RUNTIME_SHA='cda6bd83045242f4d1490bc7ff7bf44720db61e71175d23a67c7a86cc5d57886'
ALIAS='vnvoice-qwen35-4b'
from .story_local_client import api, ENDPOINT, NoRedirect  # compatibility exports

def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def download(url, dest, sha):
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.is_file() and digest(dest)==sha:return
    part=dest.with_suffix(dest.suffix+'.part')
    if part.exists() and digest(part)==sha:part.replace(dest);return
    offset=part.stat().st_size if part.exists() else 0
    req=Request(url,headers={'Range':f'bytes={offset}-'} if offset else {})
    with urlopen(req,timeout=90) as response:
        append=offset>0 and response.status==206
        if append and not response.headers.get('Content-Range','').startswith(f'bytes {offset}-'):raise ValueError('Invalid resume range')
        expected=response.headers.get("Content-Length")
        received=0
        count=offset if append else 0
        with part.open('ab' if append else 'wb') as f:
            tick=0
            while chunk:=response.read(1024*1024):
                f.write(chunk);count+=len(chunk);received+=len(chunk)
                if count-tick>=32*1024*1024:print(f'{dest.name}: {count/1048576:.0f} MiB',flush=True);tick=count
        if expected is not None and received!=int(expected):raise OSError("Incomplete download; rerun INSTALL_AI.bat to resume")
    if digest(part)!=sha:
        part.unlink();raise ValueError('SHA256 mismatch: '+dest.name)
    part.replace(dest)

def unpack(archive, target):
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage=Path(tmp)
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                p=(stage/info.filename).resolve()
                if not p.is_relative_to(stage.resolve()) or ':' in info.filename or '\\' in info.filename:raise ValueError('Unsafe archive path')
            z.extractall(stage)
        hits=list(stage.rglob('llama-server.exe'))
        if len(hits)!=1:raise ValueError('Runtime executable missing/ambiguous')
        if target.exists():raise ValueError('Existing runtime incomplete; rename '+str(target)+' before reinstalling')
        shutil.copytree(hits[0].parent,target)

def model_path(root):return root/'models'/'ai'/'qwen3.5-4b'/MODEL

def executable(root):return root/'tools'/'llama.cpp'/'llama-server.exe'

def install_runtime(root=ROOT):
    if os.name!='nt':raise RuntimeError('Windows x64 runtime installer only')
    if not executable(root).is_file():
        archive=root/'tools'/'ai-downloads'/RUNTIME
        download(RUNTIME_URL,archive,RUNTIME_SHA)
        unpack(archive,executable(root).parent)


def install(root=ROOT):
    if os.name!='nt':raise RuntimeError('Windows x64 runtime installer only')
    if shutil.disk_usage(root).free<4*1024**3 and not model_path(root).exists():raise RuntimeError('Need at least 4 GiB free disk')
    install_runtime(root)
    download(MODEL_URL,model_path(root),MODEL_SHA)
    print('Installed; run VERIFY_AI.bat',flush=True)


def ready(alias=ALIAS):
    try:return any(m.get('id')==alias for m in api('/v1/models').get('data',[])) and api('/health').get('status')=='ok'
    except (OSError,ValueError,TypeError):return False

def available_ram():
    if os.name!='nt':return None
    import ctypes
    class Mem(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ('total','available','page','pagefree','virtual','virtualfree','extended')]
    m=Mem();m.length=ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):raise OSError('RAM query failed')
    return m.available

def start(root=ROOT, timeout=180, cancel=None, *, model_file=None, alias=ALIAS, memory_profile=None):
    # Only the legacy Qwen path may attach to an existing service.
    if model_file is None and ready():return None
    import socket
    with socket.socket() as s:
        if s.connect_ex(('127.0.0.1',8080))==0:raise RuntimeError('Port 8080 occupied; no foreign process stopped')
    exe=executable(root);model=model_path(root) if model_file is None else Path(model_file)
    if not exe.is_file() or not model.is_file():raise FileNotFoundError('Run INSTALL_AI.bat first')
    ram=available_ram()
    from .ai_memory_profile import select_profile, admission_bytes, profile_dict
    profile=memory_profile or select_profile(ram)
    needed=admission_bytes(model.stat().st_size,profile)
    if ram is not None and ram<needed:raise ResourceDeferred(f'Need {needed/1024**3:.2f} GiB available RAM; close other heavy tasks')
    logs=root/'logs';logs.mkdir(exist_ok=True)
    from .resource_runtime import cpu_budget, worker_environment
    threads=cpu_budget(8)
    args=[str(exe),'-m',str(model),'-ngl','0','-c',str(profile.context),'-np','1','--host','127.0.0.1','--port','8080','--alias',alias,'-t',str(threads)]
    # Inspect the installed executable, not a guessed version's flags.
    help_text=''
    try:
        probe=subprocess.run([str(exe),'--help'],cwd=exe.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),env=worker_environment(threads))
        help_text=probe.stdout.decode('utf-8',errors='replace') if probe.returncode==0 else ''
    except (OSError,subprocess.SubprocessError,TypeError,AttributeError): pass
    extra=profile.flags(help_text)
    args.extend(extra)
    with (logs/'local_ai.log').open('ab') as f:
        f.write((json.dumps({'memory_profile':profile_dict(profile),'applied_flags':extra,'available_before_bytes':ram},ensure_ascii=False)+'\n').encode('utf-8'));f.flush()
        proc=subprocess.Popen(args,cwd=exe.parent,stdout=f,stderr=subprocess.STDOUT,env=worker_environment(threads),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    proc.vnvoice_memory_flags=tuple(extra)
    deadline=time.monotonic()+timeout
    try:
        while time.monotonic()<deadline:
            if cancel is not None and cancel.is_set():raise InterruptedError('Cancelled AI startup')
            if proc.poll() is not None:raise RuntimeError('llama-server exited; see logs/local_ai.log')
            if (ready() if model_file is None else ready(alias)):return proc
            time.sleep(1)
        raise TimeoutError('AI startup timed out; see logs/local_ai.log')
    except BaseException:
        stop(proc);raise

def stop(proc):
    # Only terminate a subprocess owned by the current caller, never a PID from disk.
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()

def verify(root=ROOT):
    if digest(model_path(root))!=MODEL_SHA:raise ValueError('Model SHA256 mismatch')
    proc=start(root)
    try:
        t=time.monotonic();response=api('/v1/chat/completions',{'model':ALIAS,'messages':[{'role':'user','content':'La Thiên nói: "Xin chào." Ai nói? Chỉ trả tên nhân vật.'}],'temperature':0,'max_tokens':64,'chat_template_kwargs':{'enable_thinking':False}},timeout=180)
        answer=response['choices'][0]['message']['content'];ok='La Thiên' in answer
        print(json.dumps({'smoke_passed':ok,'answer':answer,'seconds':round(time.monotonic()-t,2),'available_ram_bytes':available_ram()},ensure_ascii=False));return 0 if ok else 1
    finally:stop(proc)

def _artifact_signature(path):
    from .cache_eviction import fingerprint
    return (str(Path(path).absolute()), *fingerprint(path))


def _artifact_stamp(path):
    from .source_digest_memo import change_token
    return (_artifact_signature(path), change_token(path))


class CheckpointIdentity:
    """Bind cache to actual local artifacts, not the installer manifest or alias."""
    def __init__(self, root, cancel=None):
        from .decoded_audio_cache import digest as cancellable_digest, check
        from .source_digest_memo import memoized_digest
        self.root=root
        self.paths = self.artifacts()
        self.stamps = self.snapshot()
        self.artifact_digests = tuple((p.name, memoized_digest(p, _artifact_signature, cancellable_digest, check, cancel)[0]) for p in self.paths)
        self.key = hashlib.sha256(json.dumps(self.artifact_digests).encode()).hexdigest()
        check(cancel)
        self.check()

    def artifacts(self):
        return (model_path(self.root), executable(self.root), *sorted(executable(self.root).parent.glob('*.dll')))

    def snapshot(self):
        return tuple(_artifact_stamp(p) for p in self.paths)

    def check(self):
        if self.artifacts()!=self.paths or self.snapshot()!=self.stamps: raise ModelIntegrityError('Local AI artifacts changed during review')


def prepare_checkpoint(kwargs):
    """External servers cannot be identified reliably; run without cache."""
    if kwargs.get('checkpoint') is None: return None
    try:
        if ready(): raise ValueError('Existing service has unverified identity')
        identity=CheckpointIdentity(ROOT,kwargs.get('cancel'))
    except InterruptedError: raise
    except (OSError,ValueError,RuntimeError,TypeError):
        kwargs['checkpoint']=None
        return None
    kwargs['namespace']='rc492-actual:'+identity.key+':'+kwargs.get('namespace','')
    return identity


class ManagedSession:
    """Lazy, shared admission for local Qwen. Hold lease until owned child stops."""
    def __init__(self, cancel=None, *, memory_mode=None, kv=None, context=8192):
        self.cancel=cancel
        self.stack=ExitStack()
        self.proc=None
        self.started=False
        from .ai_memory_profile import select_profile, profile_dict
        self.memory_profile=select_profile(available_ram(),memory_mode,kv,context)
        self.metrics=dict(startup_seconds=0., admission_seconds=0., request_seconds=0., requests=0,
                          shutdown_seconds=0., owned_service=False, cpu_threads=None, memory_profile=profile_dict(self.memory_profile), sampled_peak_child_rss_bytes=None, sampled_min_available_ram_bytes=None)

    def __enter__(self): return self

    def _start(self):
        return start(cancel=self.cancel, memory_profile=self.memory_profile)

    def ensure_started(self):
        if self.started: return self.proc
        if self.cancel is not None and self.cancel.is_set(): raise InterruptedError('Cancelled AI startup')
        from .resource_runtime import model_scope, cpu_budget
        t=time.monotonic()
        self.stack.enter_context(model_scope(cancel=self.cancel, task='Qwen', external=True))
        self.metrics['admission_seconds']=round(time.monotonic()-t,6)
        self.metrics['cpu_threads']=cpu_budget(8)
        if self.cancel is not None and self.cancel.is_set(): raise InterruptedError('Cancelled AI startup')
        t=time.monotonic()
        try:
            self.proc=self._start()
            self.started=True
            self.metrics['owned_service']=self.proc is not None
            flags=getattr(self.proc,'vnvoice_memory_flags',None) if self.proc is not None else None
            self.metrics['applied_memory_flags']=list(flags) if isinstance(flags,tuple) else None
            return self.proc
        finally:
            self.metrics['startup_seconds']=round(time.monotonic()-t,6)

    def _sample_memory(self):
        try:
            import psutil
            ram=psutil.virtual_memory().available
            old=self.metrics['sampled_min_available_ram_bytes']
            self.metrics['sampled_min_available_ram_bytes']=ram if old is None else min(old,ram)
            if self.proc is not None and type(getattr(self.proc,'pid',None)) is int:
                rss=psutil.Process(self.proc.pid).memory_info().rss
                old=self.metrics['sampled_peak_child_rss_bytes']
                self.metrics['sampled_peak_child_rss_bytes']=rss if old is None else max(old,rss)
        except (ImportError,OSError,ValueError,TypeError,AttributeError): pass
        except Exception: pass # process may exit between samples

    def request(self, fn, *args, **kwargs):
        self.ensure_started()
        if self.cancel is not None and self.cancel.is_set(): raise InterruptedError('Cancelled AI request')
        t=time.monotonic()
        self.metrics['requests']+=1
        self._sample_memory()
        ram=available_ram()
        if self.proc is not None and ram is not None and ram<512*1024**2:
            self.metrics['memory_guard_triggered']=True
            raise ResourceDeferred('RAM thấp: dừng tại ranh giới yêu cầu, giữ checkpoint')
        from threading import Event, Thread
        done=Event()
        watcher=None
        # Only terminate our own child; retain the resource lease until the request exits.
        if self.proc is not None:
            def monitor():
                while not done.wait(.25):
                    self._sample_memory()
                    if self.cancel is not None and self.cancel.is_set():
                        try: stop(self.proc)
                        except OSError: pass
                        return
            watcher=Thread(target=monitor,daemon=True)
            watcher.start()
        try:
            try: result=fn(*args, **kwargs)
            except Exception:
                if self.cancel is not None and self.cancel.is_set(): raise InterruptedError('Cancelled AI request') from None
                raise
            if self.cancel is not None and self.cancel.is_set(): raise InterruptedError('Cancelled AI request')
            return result
        finally:
            done.set()
            self._sample_memory()
            if watcher is not None: watcher.join()
            self.metrics['request_seconds']+=time.monotonic()-t

    def __exit__(self, typ, exc, tb):
        try:
            if self.started:
                t=time.monotonic()
                try: stop(self.proc)
                finally: self.metrics['shutdown_seconds']=round(time.monotonic()-t,6)
        finally: self.stack.__exit__(typ, exc, tb)

def managed_review(source, segments, *, cancel=None, progress=None, memory_mode=None, kv=None, context=None, narrative_v2=False, **kwargs):
    from .story_scene_ai import scene_review, request_scene
    if narrative_v2:
        from .story_narrative_v2 import review as scene_review
    if cancel is not None and cancel.is_set():raise InterruptedError('Cancelled')
    identity=None
    prepared=False
    identity_seconds=0.
    checkpoint_requested=kwargs.get('checkpoint') is not None
    def prepare(path):
        nonlocal identity, prepared, identity_seconds
        if progress:progress(0,1,'Đang xác minh danh tính model cho checkpoint…')
        t=time.monotonic()
        options=dict(checkpoint=path,cancel=cancel)
        identity=prepare_checkpoint(options)
        identity_seconds=time.monotonic()-t
        prepared=True
        # Retain RC493 story namespace; fully verified checkpoints are reusable.
        return options['checkpoint'], ('rc1066i-actual:'+identity.key+':'+json.dumps(session.metrics['memory_profile'],sort_keys=True) if identity is not None else None)
    context=int(os.environ.get('VNVOICE_STORY_CONTEXT','8192')) if context is None else int(context)
    with ManagedSession(cancel,memory_mode=memory_mode,kv=kv,context=context) as session:
        def guarded(endpoint,model,prompt,**options):
            if identity is not None: identity.check()
            if not session.started and progress:progress(0,1,'Đang khởi động AI CPU…')
            if session.ensure_started() is None and identity is not None:
                # An unverified service appeared after preparation. Never mix
                # its results with verified cached phases, even within one group.
                raise ModelIntegrityError('Unverified service appeared during story checkpoint review; rerun without checkpoint')
            if identity is not None: identity.check()
            if session.proc is not None: options['context_limit']=session.memory_profile.context
            elif context==4096: raise RuntimeError('Không áp dụng context 4K cho dịch vụ bên ngoài')
            response=session.request(request_scene,endpoint,model,prompt,**options)
            if identity is not None: identity.check()
            return response
        t=time.monotonic()
        try:
            rows,stats=scene_review(source,segments,endpoint=ENDPOINT+'/v1/chat/completions',model=ALIAS,cancel=cancel,progress=progress,probe=False,prepare_cache=prepare,request=guarded,context_limit=context,**kwargs)
            if identity is not None: identity.check()
        finally: session.metrics['review_seconds']=round(time.monotonic()-t,6)
        if checkpoint_requested and prepared and identity is None:stats['checkpoint_unverified_service']=True
    stats['local_ai_resource']=dict(session.metrics,identity_seconds=round(identity_seconds,6))
    return rows,stats

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['install','verify','start']);a=p.parse_args()
    if a.action=='install':install();return 0
    from .resource_runtime import model_scope
    if a.action=='verify':
        with model_scope(task='Qwen', external=True):return verify()
    # Manual persistent service remains an explicit opt-out of admission.
    proc=start()
    if proc is None:print('Existing service already ready');return 0
    try:
        print('AI ready. Manual service is not coordinated; stop it before other heavy tasks. Press Enter to stop.',flush=True);input()
    finally:stop(proc)
    return 0

if __name__=='__main__':raise SystemExit(main())
