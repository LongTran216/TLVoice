"""Exact automatic gap-rescan evidence. No negative speech or transcript verdict."""
from pathlib import Path
import hashlib,json,os,math,wave
from .speech_first import RATE,check,union
from .speech_map_cache import runtime_identity,valid_map,_scan_slot
from .speech_pcm_identity import identity as pcm_identity
from .cache_eviction import linked
from .asr_checkpoint import _checksum,prune_cache

LIMIT=4*1024*1024
SPAN_FIELDS=('speech_spans','primary_vad_spans','alternate_vad_spans')
COUNTS=('scanned_samples','gap_samples','vad_calls','local_quiet_rescue_calls','local_quiet_deferred',
        'short_context_alternate_calls','extra_context_samples','covered_core_skips','avoided_pcm_samples',
        'pcm_read_samples','overlap_pcm_reused_samples')

def _valid(report,frames):
    if not isinstance(report,dict) or report.get('schema')!=1 or report.get('sample_rate')!=RATE or report.get('mode')!='gap_scan':return False
    duration=report.get('duration_seconds')
    if type(duration) not in (int,float) or not math.isfinite(duration) or abs(duration-frames/RATE)>1e-8:return False
    if any(not valid_map(report.get(k),frames,frames) for k in SPAN_FIELDS):return False
    if any(type(report.get(k)) is not int or not 0<=report[k]<=2**63-1 for k in COUNTS):return False
    if report['local_quiet_deferred'] or report['gap_samples']>frames:return False
    routes=report.get('acoustic_routes')
    return isinstance(routes,dict) and all(isinstance(k,str) and len(k)<=100 and type(v) is int and 0<=v<=2**63-1 for k,v in routes.items())

def _payload(report):
    return {k:report[k] for k in ('schema','sample_rate','mode','duration_seconds','acoustic_routes',*SPAN_FIELDS,*COUNTS)}

def scan_cached(scan,wav,cues,exclude_spans,*,checkpoint_dir=None,cancel=None,telemetry=None):
    """Reuse only exact complete search over the same PCM and occupied geometry.

    Explicit user scan still calls the original scanner; only ASR automatic
    rescans use this cache. An incomplete quiet-patch pass never publishes.
    """
    from .dialogue_recovery import cue_coverage
    stats=telemetry if telemetry is not None else {}
    stats.update(status='bypass',avoided_vad_calls=0,avoided_pcm_samples=0)
    def run():
        check(cancel)
        result=scan(wav,cues,exclude_spans=exclude_spans,cancel=cancel)
        check(cancel)
        return result
    check(cancel)
    if checkpoint_dir is None or os.environ.get('VNVOICE_DISABLE_VAD_CACHE')=='1':return run()
    runtime=runtime_identity()
    if runtime is None:return run()
    root=Path(checkpoint_dir)/'automatic_gap_vad'
    try:
        if linked(root):return run()
        digest,frames=pcm_identity(wav,cancel)
        # Match the scanner's actual primary occupied geometry and exact excluded spans.
        geometry=union(cue_coverage(cues,frames*1000//RATE))
        key=hashlib.sha256(json.dumps(['rc1078-gap-vad-v1',runtime,digest,frames,geometry,exclude_spans],sort_keys=True).encode()).hexdigest()
    except InterruptedError:raise
    except (OSError,ValueError,TypeError,RuntimeError,EOFError,wave.Error):return run()
    folder=root/key;path=folder/'evidence.json'
    def same():
        return pcm_identity(wav,cancel)==(digest,frames) and runtime_identity()==runtime
    with _scan_slot((str(root.absolute()),key),cancel):
        try:
            if linked(path) or not same():return run()
        except InterruptedError:raise
        except (OSError,ValueError,RuntimeError,EOFError,wave.Error):return run()
        try:
            with path.open('rb') as f:raw=f.read(LIMIT+1)
            if len(raw)<=LIMIT:
                data=json.loads(raw);p=data['payload'];report=p['report']
                if p['key']==key and data['checksum']==_checksum(p) and _valid(report,frames) and same():
                    check(cancel)
                    for k in SPAN_FIELDS:report[k]=[tuple(x) for x in report[k]]
                    stats.update(status='hit',avoided_vad_calls=report['vad_calls'],avoided_pcm_samples=report['pcm_read_samples'])
                    try:path.touch()
                    except OSError:pass
                    return report
        except InterruptedError:raise
        except (OSError,ValueError,TypeError,KeyError,RuntimeError,EOFError,wave.Error,RecursionError):pass
        result=run();stats['status']='miss'
        try:
            if _valid(result,frames) and same() and not linked(path):
                p=dict(key=key,report=_payload(result));data=dict(payload=p,checksum=_checksum(p))
                raw=json.dumps(data,allow_nan=False,ensure_ascii=False).encode()
                if len(raw)<=LIMIT:
                    from .atomic_storage import write_bytes
                    check(cancel);write_bytes(path,raw,create_parent=True,durable=True)
                    stats['stored']=True;prune_cache(root,folder,max_bytes=32*1024**2,max_entries=64)
        except InterruptedError:raise
        except (OSError,ValueError,TypeError,RuntimeError,EOFError,wave.Error):pass
        return result
