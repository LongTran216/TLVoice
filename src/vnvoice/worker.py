from PySide6.QtCore import QObject, Signal, Slot

class TaskWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)
    cancelled = Signal(str)
    waiting = Signal(str)
    admitted = Signal()
    forecast = Signal(object)

    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn, self.args, self.kwargs = fn, args, kwargs
        self.admission_cancel = None
        self.task_ticket = None

    @Slot()
    def run(self):
        try:
            from .gui_task_runtime import gui_task_scope
            from .config import DATA_DIR
            with gui_task_scope(getattr(self, "task_kind", getattr(self.fn,"__name__","task")), DATA_DIR,
                                cancel=self.admission_cancel, wait_seconds=60.,
                                on_wait=self.waiting.emit, on_forecast=self.forecast.emit, ticket=self.task_ticket) as audit:
                self.admitted.emit()
                result=self.fn(*self.args, **self.kwargs)
                from .task_outcome import story_outcome
                audit['story']=story_outcome(result)
                from .recognition_outcome import recognition_outcome
                audit['recognition']=recognition_outcome(result)
                from .workflow_outcome import workflow_outcome
                audit['workflow']=workflow_outcome(result)
            self.finished.emit(result)
        except Exception as exc:
            from .task_runtime import TaskCancelled
            from .pipeline import Cancelled
            from .gui_task_queue import finish_ticket
            cancelled=isinstance(exc, (TaskCancelled, Cancelled, InterruptedError))
            from .tts_memory import TTSMemoryPause
            finish_ticket(self.task_ticket,'paused' if isinstance(exc,TTSMemoryPause) else 'cancelled' if cancelled else 'failed',type(exc).__name__)
            if cancelled:
                self.cancelled.emit(str(exc))
                return
            import logging
            logging.exception("Worker task failed: %s", getattr(self.fn, "__name__", "task"))
            self.failed.emit(str(exc))
