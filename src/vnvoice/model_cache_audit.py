"""Read-only Hugging Face cache audit. Never infer that an unused-looking repo is safe to delete."""
from pathlib import Path
from importlib.metadata import distributions


def classify(repo_id):
    name=repo_id.casefold()
    if any(x in name for x in ('whisper','vieneu','hy-mt','sherpa','nemotron','ace-step','acestep','silero','tesseract','vosk')):
        return 'Bảo vệ – có thể được VNVoice sử dụng'
    if name.startswith(('speechbrain/','pyannote/')):
        return 'Tùy chọn cũ – kiểm tra trước khi dọn'
    if 'opus-mt' in name:
        return 'Dịch cũ – kiểm tra ứng dụng khác'
    return 'Chưa rõ ứng dụng sử dụng – kiểm tra thủ công'


def audit_cache(cache_dir=None):
    """Use HF's own blob-aware scanner; no network, writes or model imports."""
    from huggingface_hub import scan_cache_dir, constants
    path=Path(cache_dir if cache_dir is not None else constants.HF_HUB_CACHE).expanduser()
    result={'path':str(path),'repos':[],'warnings':[],'bytes':0}
    if not path.exists():
        return result
    info=scan_cache_dir(path)
    result['bytes']=info.size_on_disk
    result['warnings']=[str(w) for w in info.warnings]
    for repo in sorted(info.repos,key=lambda r:(-r.size_on_disk,r.repo_id)):
        result['repos'].append({'name':repo.repo_id,'type':repo.repo_type,'bytes':repo.size_on_disk,'path':str(repo.repo_path),'status':classify(repo.repo_id) if repo.repo_type=='model' else 'Không phải model – kiểm tra thủ công'})
    return result


def audit_environment():
    packages=sorted({(d.metadata.get('Name') or '',d.version) for d in distributions()})
    try:
        cache=audit_cache()
    except Exception as exc:
        cache={'path':'','repos':[],'bytes':0,'warnings':[f'Không thể quét cache: {exc}']}
    try:
        from .model_quarantine import inventory
        quarantined=inventory(cache['path']) if cache['path'] and Path(cache['path']).is_dir() else []
    except Exception as exc:
        quarantined=[]
        cache['warnings'].append(f'Không thể kiểm tra cách ly: {exc}')
    try:
        from .dependency_audit import audit_dependencies
        dependencies = audit_dependencies()
    except Exception as exc:
        dependencies = {'packages': [], 'warnings': [str(exc)], 'policy': 'Không thể phân loại; không gỡ thư viện.'}
    from .resource_inventory import inventory_roots
    resources = inventory_roots()
    return {'cache':cache,'packages':packages,'quarantine':quarantined,'dependencies':dependencies,'resources':resources}


def format_report(result):
    cache=result['cache']
    lines=['KIỂM TRA MODEL & THƯ VIỆN (CHỈ ĐỌC)',f"Cache HF: {cache['path']}",f"Dung lượng HF báo cáo: {cache['bytes']/2**30:.3f} GiB",'Không phải dung lượng chắc chắn thu hồi. Không tự động xóa.','']
    for r in cache['repos']:
        lines.extend([f"{r['name']} ({r['type']}) | {r['bytes']/2**30:.3f} GiB",r['status'],r['path'],''])
    lines.extend('CẢNH BÁO: '+w for w in cache['warnings'])
    lines.append(f"\nThư viện môi trường hiện tại ({len(result['packages'])}):")
    lines.extend(f'{n}=={v}' for n,v in result['packages'])
    deps = result.get('dependencies', {})
    if deps:
        lines.extend(['', 'PHÂN TÍCH PHỤ THUỘC', deps['policy']])
        lines.extend(f"{r['name']}=={r['version']} | {r['status']} | Được dùng bởi: {', '.join(r['required_by']) or '—'}" for r in deps['packages'])
        lines.extend('CẢNH BÁO: '+w for w in deps['warnings'])
    resources = result.get('resources', {})
    if resources:
        lines.extend(['', 'CACHE NGOÀI HF HUB', resources['policy']])
        lines.extend(f"{r['name']} | {r['bytes']/2**30:.3f} GiB | {r['files']} tệp | {r['path']} | {'đầy đủ' if r['complete'] else 'chưa đầy đủ'}" for r in resources['rows'])
        lines.extend('CẢNH BÁO: '+w for w in resources['warnings'])
    return '\n'.join(lines)
