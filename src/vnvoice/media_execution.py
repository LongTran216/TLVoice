"""Process-local admission for Timeline FFmpeg; foreground is never queued here."""
from contextlib import contextmanager
from threading import Condition
from .resource_runtime import background_cpu_budget

_condition = Condition()
_active = 0

@contextmanager
def preview_slot(check_cancel):
    global _active
    with _condition:
        while True:
            check_cancel()
            # Zero active jobs always admit one; two always block. Only the
            # one-active case needs a fresh CPU/RAM budget sample.
            if _active == 0 or (_active == 1 and background_cpu_budget(2) >= 2):
                _active += 1
                break
            _condition.wait(.05)
    try:
        check_cancel()
        yield
    finally:
        with _condition:
            _active -= 1
            _condition.notify_all()
