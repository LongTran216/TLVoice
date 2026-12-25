"""Read-only formatting of inclusive stage timings; never sum nested stages."""
import math


def _number(value):
    return (type(value) is int and 0 <= value <= 2**63-1) or (type(value) is float and math.isfinite(value) and value >= 0)


def stage_rows(metrics):
    if not isinstance(metrics, dict):
        return []
    stages = metrics.get('stages')
    if not isinstance(stages, dict):
        return []
    rows = []
    for name, item in stages.items():
        if not isinstance(name, str) or not isinstance(item, dict):
            continue
        seconds, calls = item.get('seconds'), item.get('calls')
        if not _number(seconds) or type(calls) is not int or not 0 < calls <= 2**63-1:
            continue
        rows.append((name, seconds, calls, seconds / calls))
    return sorted(rows, key=lambda row: (-row[1], row[0]))


def stage_text(metrics):
    rows = stage_rows(metrics)
    if not isinstance(metrics, dict):
        return 'Chưa có số liệu công đoạn.'
    lines = ['Thời gian công đoạn (bao gồm bước con; không cộng các dòng):' if rows else 'Chưa có số liệu thời gian công đoạn.']
    lines.extend(f'{name}: {seconds:.3f}s · {calls} lượt · {mean:.3f}s/lượt' for name, seconds, calls, mean in rows)
    counters = metrics.get('counters', {})
    if isinstance(counters, dict):
        for key in ('shared_region_hits', 'local_region_hits', 'region_misses', 'whisper_calls', 'whisper_model_loads', 'whisper_model_cache_hits', 'fit_cache_hits', 'fit_cache_misses', 'base_cache_hits', 'base_task_reuses', 'shared_audio_hits', 'synthesized_cues'):
            value = counters.get(key)
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                lines.append(f'{key}: {value}')
    return '\n'.join(lines)


def recognition_stages(metrics):
    """Only export measured numeric execution data, not recognition contents."""
    if not isinstance(metrics, dict):
        return {}
    stages, counters = {}, {}
    phases = metrics.get('stage_seconds')
    if isinstance(phases, dict):
        for name in ('prepare', 'speech_map', 'primary', 'recovery', 'postprocess_alignment'):
            if _number(phases.get(name)):
                stages[name] = dict(seconds=phases[name], calls=1)
    for name, duration, count in (
        ('whisper_inference', 'whisper_inference_seconds', 'whisper_calls'),
        ('whisper_model_load', 'whisper_load_seconds', 'whisper_model_loads'),
    ):
        n = metrics.get(count)
        if type(n) is int and n > 0 and _number(metrics.get(duration)):
            stages[name] = dict(seconds=metrics[duration], calls=n)
    for name in ('whisper_calls', 'whisper_model_loads', 'whisper_model_cache_hits'):
        if type(metrics.get(name)) is int and metrics[name] >= 0:
            counters[name] = metrics[name]
    return dict(stages=stages, counters=counters) if stages or counters else {}


def dubbing_stages(timing):
    if not isinstance(timing, dict):
        return {}
    phases = timing.get('stage_seconds')
    stages = {name: dict(seconds=phases[name], calls=1) for name in
              ('prepare', 'synthesis_and_cache', 'timing_and_review', 'fit_mix_publish')
              if isinstance(phases, dict) and _number(phases.get(name))}
    counters = {name: timing[name] for name in ('fit_cache_hits', 'fit_cache_misses',
                'base_cache_hits', 'base_task_reuses', 'shared_audio_hits', 'synthesized_cues')
                if type(timing.get(name)) is int and timing[name] >= 0}
    return dict(stages=stages, counters=counters) if stages or counters else {}
