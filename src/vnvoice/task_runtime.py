"""Cooperative restart-safe execution for explicitly registered handlers."""
from threading import Event, Thread, RLock
from .job_manager import JobStore

class TaskCancelled(RuntimeError): pass

class TaskContext:
    def __init__(self, store, job_id, token, owner=None):
        self.store, self.job_id, self.token, self.owner = store, job_id, token, owner
    def checkpoint(self, data, done, total):
        self.check_cancelled()
        if total <= 0 or not 0 <= done <= total: raise ValueError('Invalid progress')
        self.store.checkpoint(self.job_id, data, min(done/total, .999), owner=self.owner)
    def check_cancelled(self):
        row = self.store.get(self.job_id)
        if self.token.is_set() or row["state"] in ("cancelling", "cancelled") or (self.owner is not None and row["owner_token"] != self.owner):
            raise TaskCancelled()

class TaskRunner:
    def __init__(self, db_path):
        self.store = JobStore(db_path)
        self.handlers = {}
        self.tokens = {}
        self.lock = RLock()
    def register(self, kind, handler):
        if not kind or not callable(handler): raise ValueError('Invalid handler')
        self.handlers[kind] = handler
    def submit(self, kind, payload):
        if kind not in self.handlers: raise KeyError(kind)
        return self.store.create(kind, payload)
    def cancel(self, job_id):
        with self.lock:
            state = self.store.get(job_id)["state"]
            if state in ("completed", "cancelled", "finalizing"): return
            row = self.store.request_cancel(job_id)
            if row['state'] in ('cancelling', 'cancelled') and job_id in self.tokens: self.tokens[job_id].set()
    def run(self, job_id):
        job = self.store.get(job_id)
        if job['kind'] not in self.handlers: raise KeyError(job['kind'])
        with self.lock:
            if self.store.get(job_id)["state"] == "cancelled": return
            try:
                owner = self.store.claim(job_id, start=True)
            except ValueError:
                if self.store.get(job_id)['state'] == 'cancelled':
                    return
                raise
            job = self.store.get(job_id)
            token = Event()
            self.tokens[job_id] = token
        stop = Event()
        def beat():
            while not stop.wait(5):
                try:
                    if not self.store.heartbeat(job_id, owner):
                        break
                except Exception:
                    import logging
                    logging.getLogger(__name__).exception('Task heartbeat failed')
        thread = Thread(target=beat, daemon=True)
        thread.start()
        try:
            ctx = TaskContext(self.store, job_id, token, owner)
            ctx.check_cancelled()
            result = self.handlers[job['kind']](ctx, job['payload'], job['checkpoint'])
            with self.lock:
                ctx.check_cancelled()
                try:
                    self.store.transition(job_id, 'finalizing', owner=owner)
                except ValueError:
                    ctx.check_cancelled()
                    raise
                self.store.transition(job_id, 'completed', owner=owner)
            return result
        except (TaskCancelled, InterruptedError):
            with self.lock:
                row = self.store.get(job_id)
                if row['owner_token'] != owner:
                    return
                if row['state'] == 'running':
                    self.store.transition(job_id, 'cancelling', owner=owner)
                if self.store.get(job_id)['state'] == 'cancelling':
                    self.store.transition(job_id, 'cancelled', owner=owner)
        except Exception as exc:
            row = self.store.get(job_id)
            if row['owner_token'] == owner and row['state'] in ('running', 'finalizing', 'cancelling'):
                self.store.transition(job_id, 'failed', error=str(exc), owner=owner)
            raise
        finally:
            stop.set()
            thread.join()
            with self.lock:
                if self.tokens.get(job_id) is token:
                    self.tokens.pop(job_id, None)
