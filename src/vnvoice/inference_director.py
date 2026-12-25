"""RC150: task-local actual optional inference budget, not a region reservation."""
import math
from contextlib import contextmanager
from time import perf_counter

class BudgetExhausted(Exception):
    """No inference started; never cache this as negative evidence."""

class InferenceDirector:
    def __init__(self, duration, selective=True, cancel=None, clock=perf_counter, *, high_recall=False):
        self.cancel, self.clock = cancel, clock
        minutes = max(1, math.ceil(duration / 60))
        self.report = dict(schema=1, selective=selective, calls=0, audio_seconds=0., elapsed_seconds=0., denied=0, engines={},
                           call_limit=min(160,minutes*6) if selective else None,
                           audio_limit=max(4.,min(240.,duration*.4)) if selective else None,
                           time_limit=max(10.,min(240.,duration*.65)) if selective else None)
        if selective and high_recall:
            self.report['call_limit']=min(240,self.report['call_limit']*2)
            self.report['audio_limit']=min(300.,self.report['audio_limit']*2)
            self.report['time_limit']=min(300.,self.report['time_limit']*2)
    def remaining_audio(self):
        """Remaining admissible new inference audio; zero if calls/time exhausted."""
        r = self.report
        if not r['selective']:
            return math.inf
        if r['calls'] >= r['call_limit'] or r['elapsed_seconds'] >= r['time_limit']:
            return 0.
        return max(0., r['audio_limit'] - r['audio_seconds'])

    @contextmanager
    def attempt(self, engine, seconds, *, explicit=False):
        if self.cancel is not None and self.cancel.is_set():
            raise InterruptedError('Đã hủy nhận dạng')
        if not math.isfinite(seconds) or seconds <= 0:
            raise ValueError('Invalid inference duration')
        r=self.report
        s=r['engines'].setdefault(engine,dict(calls=0,audio_seconds=0.,elapsed_seconds=0.,denied=0,failed=0))
        if r['selective'] and not explicit and (r['calls']>=r['call_limit'] or r['audio_seconds']+seconds>r['audio_limit'] or r['elapsed_seconds']>=r['time_limit']):
            r['denied']+=1; s['denied']+=1
            raise BudgetExhausted(engine)
        r['calls']+=1; s['calls']+=1; r['audio_seconds']+=seconds; s['audio_seconds']+=seconds
        start=self.clock()
        try:
            yield
        except BaseException:
            s['failed']+=1
            raise
        finally:
            elapsed=max(0.,self.clock()-start)
            r['elapsed_seconds']+=elapsed; s['elapsed_seconds']+=elapsed
