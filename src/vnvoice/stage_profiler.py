"""Summarize real engine wall timings without double-counting nested inference."""
import math


def _valid(value):
    return type(value) in (int,float) and math.isfinite(value) and value>=0


def summarize(wall_seconds, asr=None, visual=None):
    asr=asr or {}; visual=visual or {}
    def rows(values, denominator):
        return sorted([dict(stage=k,seconds=round(v,3),share=round(v/denominator,4) if denominator>0 else None) for k,v in values.items() if _valid(v)],key=lambda x:x['seconds'],reverse=True)
    stages=asr.get('stage_seconds') or {}
    visuals={k:visual[k] for k in ('coarse_seconds','refinement_seconds','hybrid_seconds') if k in visual}
    asr_total=sum(v for v in stages.values() if _valid(v))
    outer=rows(visuals,wall_seconds) if visuals else rows(stages,wall_seconds)
    return dict(outer_stages=outer,asr_stages=rows(stages,asr_total),nested_whisper=rows({k:asr[k] for k in ('whisper_load_seconds','whisper_inference_seconds','independent_inference_seconds','ctc_inference_seconds') if k in asr},asr_total),unattributed_seconds=round(max(0,wall_seconds-sum(r['seconds'] for r in outer)),3) if outer else None,largest_measured_stage=outer[0]['stage'] if outer else None,scope='Measured stages only; Hybrid ASR is nested in hybrid_seconds. Missing telemetry is unknown, not zero. Nested counters are not additive with outer stages.')
