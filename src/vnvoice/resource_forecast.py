"""Bounded empirical resource forecasts, advisory only, under GUI admission lock.

No source paths, text, keys or task arguments are persisted. Workloads of the
same kind may differ; a forecast never authorizes or rejects native inference.
"""
import json
import math
from pathlib import Path
from .atomic_storage import write_json
from statistics import median

LIMIT = 64
SAMPLES = 7
GIB = 1024**3


def _number(value):
    return type(value) in (int, float) and 0 <= value <= 2**63-1 and math.isfinite(value)


class ResourceHistory:
    def __init__(self, path):
        self.path = Path(path)
        self.data = {}
        try:
            if self.path.stat().st_size <= 256*1024:
                raw = json.loads(self.path.read_text(encoding='utf-8'))
                if isinstance(raw, dict) and type(raw.get('schema')) is int and raw.get('schema') == 1 and isinstance(raw.get('tasks'), dict):
                    for k, rows in list(raw['tasks'].items())[-LIMIT:]:
                        if isinstance(rows, list):
                            self.data[k] = [{'seconds': r['seconds'], 'ram_drop': r['ram_drop']}
                                for r in rows[-SAMPLES:] if isinstance(r, dict) and
                                _number(r.get('seconds')) and _number(r.get('ram_drop'))]
        except (OSError, ValueError, TypeError, RecursionError, UnicodeError):
            pass

    @staticmethod
    def key(kind, plan):
        return json.dumps([str(kind)[:120], plan['profile'], plan['cpu_threads'], plan['memory_tier']], ensure_ascii=False)

    def forecast(self, kind, plan):
        rows = self.data.get(self.key(kind, plan), [])
        if len(rows) < 3:
            return None
        drops = [r['ram_drop'] for r in rows]
        seconds = [r['seconds'] for r in rows]
        # Use maximum observed availability drop, not RSS sum (shared pages).
        demand = max(drops)
        memory = plan.get('memory_at_start') or {}
        available = memory.get('available')
        warning = _number(available) and available < demand + GIB
        return {'samples': len(rows), 'observed_max_ram_drop_bytes': demand,
                'historical_median_seconds': median(seconds), 'historical_min_seconds': min(seconds),
                'historical_max_seconds': max(seconds), 'low_headroom': bool(warning),
                'scope': 'same task kind/profile/thread count/memory tier; not matched workload or guaranteed requirement'}

    def adapt_cpu(self, kind, plan):
        """Lower ceiling only with measured headroom evidence at both settings.

        Never increase threads, change profile, or reject a job from history.
        Prefer the largest safe lower ceiling unless another safe setting has
        consistently faster historical timings (advisory, unmatched workloads).
        """
        current = self.forecast(kind, plan)
        if not current or not current['low_headroom']:
            return plan, current, None
        threads = plan['cpu_threads']
        safe = []
        for ceiling in range(threads - 1, 0, -1):
            candidate = dict(plan, cpu_threads=ceiling)
            estimate = self.forecast(kind, candidate)
            if estimate and not estimate['low_headroom']:
                safe.append((candidate, estimate))
        if safe:
            selected, estimate = safe[0]
            # Only use timing to break the default preference for more threads
            # when every recorded run is at least 20% faster. History is not
            # workload-matched; never apply this to an already safe admission.
            baseline = estimate
            faster = [(p, e) for p, e in safe[1:]
                      if baseline['historical_min_seconds'] > 0
                      and e['historical_max_seconds'] <= .8 * baseline['historical_min_seconds']]
            if faster:
                selected, estimate = min(faster, key=lambda pair: (
                    pair[1]['historical_max_seconds'], -pair[0]['cpu_threads']))
            return selected, estimate, {
                'reason': 'historical_ram_headroom',
                'selection_policy': 'historical_timing_margin' if faster else 'highest_safe_ceiling',
                'original_threads': threads, 'selected_threads': selected['cpu_threads'],
                'original_forecast': current, 'selected_forecast': estimate,
            }
        return plan, current, None

    def record(self, kind, plan, telemetry, seconds):
        available = (plan.get('memory_at_start') or {}).get('available')
        minimum = telemetry.get('sampled_min_available_ram_bytes')
        if not (_number(available) and _number(minimum) and _number(seconds) and
                _number(telemetry.get('ram_sample_count', telemetry.get('sample_count', 0))) and
                telemetry.get('ram_sample_count', telemetry.get('sample_count', 0)) >= 3 and seconds >= 2):
            return False
        key = self.key(kind, plan)
        pending = dict(self.data)
        rows = list(pending.pop(key, []))
        rows.append({'seconds': seconds, 'ram_drop': max(0, available-minimum)})
        pending[key] = rows[-SAMPLES:]
        pending = dict(list(pending.items())[-LIMIT:])
        write_json(self.path, {'schema': 1, 'tasks': pending},
                   create_parent=True, ensure_ascii=True)
        self.data = pending
        return True
