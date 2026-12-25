"""11.5: cooperative task runner backed by persistent JobStore.

Designed for Python tasks. Cancellation is cooperative; hard-killing an
unresponsive native model requires a separate subprocess worker.
"""
from __future__ import annotations
from dataclasses import dataclass
from threading import Event, Thread, Lock
import traceback

class TaskCancelled(Exception):
    pass

@dataclass
class TaskContext:
    store: object
    job_id: str
    cancel_event: Event
    owner: str | None = None

    def check_cancelled(self):
        if self.cancel_event.is_set():
            raise TaskCancelled()
        if self.owner is not None:
            row = self.store.get(self.job_id)
            if row['owner_token'] != self.owner or row['state'] in ('cancelling', 'cancelled'):
                raise TaskCancelled()

    def checkpoint(self, data, fraction):
        self.check_cancelled()
        # Reserve 100% for successful finalization.
        self.store.checkpoint(self.job_id, data, min(0.99, max(0.0, float(fraction))), owner=self.owner)

class TaskSupervisor:
    def __init__(self, store):
        self.store = store
        self._lock = Lock()
        self._tasks = {}

    def submit(self, kind, payload, operation, verify_output=None):
        """Run operation in a thread; optionally verify output before completion.

        verify_output(context, payload, result) must return True for success.
        Without a verifier, the job may finish but is not marked verified.
        """
        if not callable(operation):
            raise TypeError('operation must be callable')
        if verify_output is not None and not callable(verify_output):
            raise TypeError("verify_output must be callable")
        job_id = self.store.create(kind, payload)
        event = Event()
        def run():
            owner = None
            try:
                owner = self.store.claim(job_id, start=True)
                ctx = TaskContext(self.store, job_id, event, owner)
                ctx.check_cancelled()
                result = operation(ctx, payload)
                ctx.check_cancelled()
                try:
                    self.store.transition(job_id, 'finalizing', owner=owner)
                except ValueError:
                    ctx.check_cancelled()
                    raise
                verified = False
                if verify_output is not None:
                    verified = verify_output(ctx, payload, result) is True
                    if not verified:
                        raise RuntimeError('Output verification failed')
                ctx.check_cancelled()
                self.store.checkpoint(job_id, {**self.store.get(job_id)['checkpoint'], 'output_verified': verified}, 0.99, owner=owner)
                # Serialize local cancellation with the final completion commit.
                with self._lock:
                    ctx.check_cancelled()
                    self.store.transition(job_id, 'completed', owner=owner)
            except TaskCancelled:
                row = self.store.get(job_id)
                if owner is None or row['owner_token'] != owner:
                    return
                state = row['state']
                if state == 'finalizing':
                    self.store.transition(job_id, 'interrupted', owner=owner)
                if state in ('running', 'validating'):
                    self.store.transition(job_id, 'cancelling', owner=owner)
                if self.store.get(job_id)['state'] == 'cancelling':
                    self.store.transition(job_id, 'cancelled', owner=owner)
            except Exception:
                row = self.store.get(job_id)
                if owner is None or row['owner_token'] != owner:
                    return
                state = row['state']
                if state in ('validating', 'running', 'finalizing', 'cancelling'):
                    self.store.transition(job_id, 'failed', error=traceback.format_exc()[-4000:], owner=owner)
            finally:
                with self._lock:
                    self._tasks.pop(job_id, None)
        thread = Thread(target=run, name=f'vnvoice-{kind}-{job_id[:6]}', daemon=True)
        with self._lock:
            self._tasks[job_id] = (thread, event)
        thread.start()
        return job_id

    def cancel(self, job_id):
        with self._lock:
            item = self._tasks.get(job_id)
            if item is None:
                return False
            if self.store.get(job_id)['state'] in ('completed', 'failed', 'cancelled', 'interrupted'):
                return False
            item[1].set()
            return True

    def wait(self, job_id, timeout=None):
        with self._lock:
            item = self._tasks.get(job_id)
        if item:
            item[0].join(timeout)
        return self.store.get(job_id)
