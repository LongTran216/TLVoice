"""Conservative, offline dependency inventory; never an uninstall allowlist."""
from importlib.metadata import distributions
from pathlib import Path
import tomllib

# Tooling and separately installed optional engines are not always in pyproject.
EXTERNAL = ('pip','setuptools','wheel','uv','packaging','hatchling','torch','torchaudio',
            'demucs','speechbrain','pyannote.audio','wespeaker','transformers',
            'huggingface-hub','llama-cpp-python','whisperx','pyside6-pdf','pyside6-webengine',
            'sacremoses','sentencepiece','safetensors','gradio','rapidocr','modelscope')


def audit_dependencies(project=None, installed=None):
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name as norm
    project = Path(project) if project is not None else Path(__file__).resolve().parents[2]/'pyproject.toml'
    config = tomllib.loads(project.read_text(encoding='utf-8'))['project']
    warnings = []
    records = {}
    for d in distributions() if installed is None else installed:
        name = d.metadata.get('Name')
        if not name:
            warnings.append('Distribution thiếu tên'); continue
        key = norm(name)
        if key in records:
            warnings.append(f'Trùng metadata: {key}')
        records[key] = d
    required = set()
    optional = set()
    edges = {}
    def parse(raw, owner):
        try:
            # Deliberately retain ALL marker branches, even inactive extras/OS.
            return norm(Requirement(raw).name)
        except Exception:
            warnings.append(f'Không đọc được phụ thuộc của {owner}: {raw}')
            return None
    for raw in config.get('dependencies', []):
        name = parse(raw, 'project')
        if name: required.add(name)
    required.add(norm(config['name']))
    for group, entries in config.get('optional-dependencies', {}).items():
        for raw in entries:
            name = parse(raw, group)
            if name: optional.add(name)
    optional.update(map(norm, EXTERNAL))
    for name, d in records.items():
        edges[name] = {n for raw in (d.requires or []) if (n := parse(raw, name))}
    def closure(roots):
        visited = set(); pending = list(roots)
        while pending:
            n = pending.pop()
            if n in visited: continue
            visited.add(n); pending.extend(edges.get(n, ()) - visited if n in edges else ())
        return visited
    core = closure(required)
    protected = closure(required | optional)
    reverse = {n: set() for n in records}
    for owner, deps in edges.items():
        for dep in deps:
            if dep in reverse: reverse[dep].add(owner)
    rows = []
    for n, d in sorted(records.items()):
        status = ('Bắt buộc' if n in required else 'Phụ thuộc chính' if n in core else
                  'Tùy chọn / công cụ' if n in optional else 'Phụ thuộc tùy chọn' if n in protected else
                  'Chưa rõ – có gói phụ thuộc' if reverse[n] else 'Chưa rõ – cần xem xét')
        rows.append({'name':n,'version':d.version,'status':status,'required_by':sorted(reverse[n])})
    return {'packages':rows,'warnings':warnings,'project':str(project),
            'policy':'Chỉ đọc; không xác nhận gói nào an toàn để gỡ. Giữ mọi nhánh marker và extra.'}


def removal_impact(report, selected):
    """Conservative reverse closure, including inactive extras. No uninstall authorization."""
    from packaging.utils import canonicalize_name
    rows = {r['name']: r for r in report['packages']}
    names = {canonicalize_name(n) for n in selected}
    unknown = sorted(names - rows.keys())
    affected = set()
    pending = list(names & rows.keys())
    while pending:
        n = pending.pop()
        for owner in rows[n]['required_by']:
            if owner in rows and owner not in affected and owner not in names:
                affected.add(owner)
                pending.append(owner)
    protected = sorted(n for n in names & rows.keys() if not rows[n]['status'].startswith('Chưa rõ'))
    return {'selected': sorted(names), 'unknown': unknown, 'affected': sorted(affected),
            'protected': protected, 'warnings': list(report.get('warnings', [])),
            'blocked': bool(not names or unknown or affected or protected or report.get('warnings')),
            'policy': 'Chỉ mô phỏng. Không xác nhận an toàn để gỡ, kể cả khi không thấy phụ thuộc.'}
