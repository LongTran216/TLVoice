"""Read-only compatibility gate for optional ACE-Step in the shared runtime."""
import importlib.metadata as metadata
import json, os, subprocess, sys, time, tomllib, uuid
from pathlib import Path
from .managed_process import managed_popen


def dependency_role(name):
    """Candidate groups for CPU audit, not permission to bypass requirements."""
    name=name.lower().replace('_','-')
    if name in {'torch','torchaudio','torchvision','torchao','torchcodec'}: return 'cpu_binary_review'
    if name in {'gradio','fastapi','uvicorn','python-multipart'}: return 'interface_review'
    if name in {'nano-vllm'}: return 'llm_review'
    if name in {'lightning','tensorboard','lycoris-lora','peft'}: return 'training_review'
    return 'inference_or_unknown'


def compatibility(root):
    from packaging.requirements import Requirement
    root=Path(root).resolve()
    if not (root/'acestep').is_dir() or not (root/'pyproject.toml').is_file():
        raise ValueError('Chọn thư mục mã nguồn ACE-Step chứa acestep và pyproject.toml.')
    project=tomllib.loads((root/'pyproject.toml').read_text(encoding='utf-8'))['project']
    from packaging.specifiers import SpecifierSet
    issues=[]; rows=[]
    if not SpecifierSet(project.get('requires-python','')).contains('.'.join(map(str,sys.version_info[:3]))):
        issues.append('Python không tương thích')
    for raw in project.get('dependencies',[]):
        req=Requirement(raw)
        if req.marker and not req.marker.evaluate(): continue
        try: installed=metadata.version(req.name)
        except metadata.PackageNotFoundError: installed=None
        # Windows CUDA pins are not silently replaced or assumed compatible.
        ok=installed is not None and req.specifier.contains(installed,prereleases=True) and not req.url
        rows.append({'requirement':raw,'installed':installed,'ok':ok,'role':dependency_role(req.name),'name':req.name,'reason':'satisfied' if ok else ('missing' if installed is None else 'version_or_source_mismatch')})
        if not ok: issues.append(raw)
    try:
        import torch
        if torch.version.cuda is not None or getattr(torch.version,'hip',None): issues.append('PyTorch không phải CPU-only')
    except Exception as exc: issues.append('PyTorch: '+str(exc))
    return {'root':str(root),'python':sys.executable,'compatible_metadata':not issues,'issues':issues,'dependencies':rows,'cpu_audit':{'status':'blocked_pending_import_and_inference_validation' if issues else 'metadata_only','missing':sorted({r['name'] for r in rows if r['reason']=='missing'}),'conflicts':sorted({r['name'] for r in rows if r['reason']=='version_or_source_mismatch'}),'candidate_review_groups':{g:sorted({r['name'] for r in rows if r['role']==g and not r['ok']}) for g in ('cpu_binary_review','interface_review','llm_review','training_review','inference_or_unknown')},'automatic_install':False},'note':'Chỉ kiểm tra metadata và PyTorch; chưa chứng minh suy luận hoặc tương thích API.'}


def benchmark(root, output, duration=15, song=False, caption='', lyrics='', cancel=None):
    if duration not in (15,30): raise ValueError('Chỉ thử 15 hoặc 30 giây')
    report=compatibility(root)
    if not report['compatible_metadata']: raise RuntimeError('Không thay đổi môi trường. Xung đột/thiếu: '+', '.join(report['issues']))
    root=Path(root).resolve(); output=Path(output).resolve()/('acestep_'+uuid.uuid4().hex[:12]); output.mkdir(parents=True)
    script=Path(__file__).resolve().parents[2]/'scripts'/'benchmark_acestep_cpu.py'
    cmd=[sys.executable,str(script),'--ace-root',str(root),'--output',str(output),'--duration',str(duration)]
    if song: cmd.append('--song')
    if caption: cmd.extend(['--caption',caption])
    if lyrics: cmd.extend(['--lyrics',lyrics])
    with (output/'worker.log').open('w',encoding='utf-8') as log, managed_popen(
            cmd,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as p:
        try:
            while p.poll() is None:
                if cancel is not None and cancel.is_set(): raise RuntimeError('Đã hủy benchmark')
                time.sleep(.2)
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:p.kill();p.wait()
    if p.returncode: raise RuntimeError('Benchmark lỗi. Xem '+str(output/'worker.log'))
    result=json.loads((output/'benchmark.json').read_text(encoding='utf-8'))
    if result.get('status')!='generated_needs_listening':raise RuntimeError('Benchmark chưa có audio hợp lệ')
    return str(output/'benchmark.json')


def fetch_source(root):
    """Optional official source download; no git/uv required, never install packages."""
    import tempfile, zipfile, shutil, stat, hashlib
    from .asr_setup import download
    root=Path(root).resolve()
    if root.exists():
        if (root/'acestep').is_dir() and (root/'pyproject.toml').is_file():return root
        raise ValueError('Thư mục đích đã tồn tại; không ghi đè.')
    root.parent.mkdir(parents=True,exist_ok=True)
    cache=root.parent/'.vnvoice_music_downloads';cache.mkdir(exist_ok=True)
    part=cache/'ACE-Step-1.5-main.zip.part'
    download('https://github.com/ACE-Step/ACE-Step-1.5/archive/refs/heads/main.zip',part)
    with tempfile.TemporaryDirectory(dir=root.parent,prefix='.ace-stage-') as td:
        stage=Path(td)/'source';stage.mkdir()
        with zipfile.ZipFile(part) as z:
            infos=z.infolist()
            if len(infos)>50000 or sum(x.file_size for x in infos)>2*1024**3:raise ValueError('Gói mã nguồn vượt giới hạn')
            for item in infos:
                parts=item.filename.split('/')
                if len(parts)<2 or any(x in ('.','..') or ':' in x or '\\' in x for x in parts) or item.filename.startswith('/') or stat.S_ISLNK(item.external_attr>>16):raise ValueError('Đường dẫn ZIP không hợp lệ')
                rel=Path(*parts[1:]);target=stage/rel
                if not target.resolve().is_relative_to(stage.resolve()):raise ValueError('Đường dẫn ZIP vượt phạm vi')
                if item.is_dir():target.mkdir(parents=True,exist_ok=True);continue
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(item) as src,target.open('xb') as dst:shutil.copyfileobj(src,dst)
        if not (stage/'acestep').is_dir() or not (stage/'pyproject.toml').is_file():raise ValueError('Gói không chứa mã nguồn ACE-Step')
        digest=hashlib.sha256()
        with part.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
        (stage/'VNVOICE_SOURCE_SHA256.txt').write_text(digest.hexdigest()+'\n')
        if root.exists():raise FileExistsError(root)
        stage.rename(root)
    return root
