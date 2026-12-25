"""Pre-inference corpus audit and non-additive telemetry summaries for the existing suite."""
from pathlib import Path
from statistics import median
import math


def inspect_jobs(jobs):
    from .recognition_acceptance import sha256
    from .video_tools import read_subtitles, probe_media_duration_ms
    from .runtime_diagnostics import configure_ffmpeg
    configure_ffmpeg()
    rows, issues, seen, identities = [], [], set(), {}
    for job in jobs:
        name = job['id']
        if name in seen:
            continue
        seen.add(name)
        source, ref = Path(job['source']), Path(job['reference'])
        try:
            if source == ref:
                raise ValueError('source equals reference')
            duration = probe_media_duration_ms(str(source))
            cues = read_subtitles(ref)
            if not cues or any(c.start_ms < 0 or c.end_ms <= c.start_ms or c.end_ms > duration + 50 or not c.text.strip() for c in cues):
                raise ValueError('invalid reference cues or duration')
            if any(a.start_ms > b.start_ms for a,b in zip(cues,cues[1:])):
                raise ValueError('reference cues not chronological')
            digest = sha256(source)
            if digest in identities:
                issues.append(f'{name}: same source as {identities[digest]} (not an independent clip)')
            identities[digest] = name
            rows.append(dict(id=name, duration_ms=duration, reference_cues=len(cues), source_sha256=digest, reference_sha256=sha256(ref), flags=job['flags']))
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            issues.append(f'{name}: {exc}')
        except Exception as exc:
            # ffprobe process errors and timeouts are explicit readiness failures.
            issues.append(f'{name}: {type(exc).__name__}: {exc}')
    return dict(status='ready_for_review' if not issues else 'blocked', issues=issues, clips=rows, planned_jobs=len(jobs), distinct_sources=len(identities), production_corpus=len(identities)>=3 and all(sum(j['id']==n for j in jobs)>=3 for n in seen) and not issues, scope='Corpus validation only; model availability, reference accuracy and target runtime require separate verification.')


def telemetry_summary(rows):
    """Per-clip medians; missing counters remain unknown, never estimated as zero."""
    fields=('whisper_calls','whisper_model_loads','whisper_model_cache_hits')
    def metric(values, integer=False):
        valid=[v for v in values if type(v) in (int,float) and math.isfinite(v) and v>=0 and (not integer or type(v) is int)]
        return dict(median=median(valid) if len(valid)==len(values) and valid else None, measured=len(valid), total=len(values))
    result={}
    for name in sorted({k[0] for k in rows}):
        reports=[r for k,r in rows.items() if k[0]==name]
        evidence=[r.get('evidence') or {} for r in reports]
        perf=[e.get('recognition_performance') or {} for e in evidence]
        stages=[p.get('stage_seconds') or {} for p in perf]
        stage_names=sorted({k for s in stages for k in s})
        counters={k:metric([p.get(k) for p in perf],True) for k in fields}
        for key in ('independent_calls','independent_cache_hits','ctc_calls','ctc_cache_hits'):
            counters['recall_'+key]=metric([(e.get('recall_audit') or {}).get(key) for e in evidence],True)
        counters['gap_scan_vad_calls']=metric([(p.get('gap_scan') or {}).get('vad_calls') for p in perf],True)
        counters['optional_inference_calls']=metric([(p.get('optional_inference') or {}).get('calls') for p in perf],True)
        counters['optional_inference_denied']=metric([(p.get('optional_inference') or {}).get('denied') for p in perf],True)
        result[name]=dict(counters=counters,stage_seconds={k:metric([s.get(k) for s in stages]) for k in stage_names},largest_measured_stages=[(e.get('stage_profile') or {}).get('largest_measured_stage') for e in evidence])
    return result
