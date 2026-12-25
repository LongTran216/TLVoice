"""Local, append-only quality evidence; no transcript, keys or model certification."""
from pathlib import Path
from .atomic_storage import write_json
from datetime import datetime, timezone
import json, hashlib, uuid, os


def source_id(source):
    if not source: return ''
    p = Path(source).expanduser().resolve()
    try:
        st = p.stat(); stamp = (st.st_size, st.st_mtime_ns)
    except OSError: stamp = None
    return hashlib.sha256(repr((os.path.normcase(str(p)), stamp)).encode()).hexdigest()


def record(root, task, source, issues=(), metrics=None, *, scope='rule-based', outcome=None):
    from . import __version__
    root = Path(root); root.mkdir(parents=True, exist_ok=True)
    rows = [{'row': int(r), 'severity': str(s), 'message': str(m)} for r,s,m in issues]
    if outcome not in (None, 'completed', 'failed', 'cancelled', 'blocked', 'paused', 'incomplete', 'needs_review'):
        raise ValueError('Invalid outcome')
    status = outcome or ('review' if rows else 'no_flags')
    report = dict(schema=1, version=__version__, task=task, source_id=source_id(source),
                  source_name=Path(source).name if source else '', created=datetime.now(timezone.utc).isoformat(),
                  scope=scope, status=status, metrics=metrics or {}, issues=rows)
    name = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'_'+uuid.uuid4().hex+'.json'
    return write_json(root/name, report, durable=True)


def recent(root, source=None, limit=100, *, status=None, scope_prefix=None):
    if not 1 <= limit <= 1000: raise ValueError('Invalid limit')
    wanted = source_id(source) if source is not None else None
    reports=[]
    for path in sorted(Path(root).glob('*.json'), reverse=True):
        try:
            if path.stat().st_size > 16*1024*1024: continue
            r=json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(r,dict) or r.get('schema')!=1 or not isinstance(r.get('issues'),list): continue
            if not all(k in r for k in ('task','created','scope','status','source_name','metrics','source_id')): continue
            if wanted is not None and r['source_id']!=wanted: continue
            if status and r['status'] != status: continue
            if scope_prefix is not None and not str(r['scope']).startswith(scope_prefix): continue
            reports.append(r)
            if len(reports)>=limit: break
        except (OSError, ValueError, TypeError, RecursionError, OverflowError): continue
    return reports


def execution_report(root, task, outcome, *, elapsed=None, error_type=None, telemetry=None):
    """Execution evidence only. Never save exception messages, arguments or secrets."""
    metrics = dict(telemetry or {})
    if elapsed is not None:
        metrics['elapsed_seconds'] = round(max(0., elapsed), 3)
    if error_type is not None:
        metrics['error_type'] = error_type
    return record(root, task, None, metrics=metrics, scope='execution only; not output quality', outcome=outcome)

def audio_output_evidence(path):
    """Read header only; no expensive decoding on the GUI thread."""
    import soundfile as sf
    info = sf.info(str(path))
    metrics = dict(frames=info.frames, sample_rate=info.samplerate, channels=info.channels, duration=info.duration)
    issues = [] if info.frames > 0 and info.samplerate > 0 and info.channels > 0 else [(0,'warning','Metadata âm thanh không hợp lệ')]
    return issues, metrics
