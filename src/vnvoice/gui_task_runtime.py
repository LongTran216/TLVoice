"""Persistent execution audit and cross-instance admission for GUI workers.
No arguments are persisted: they may contain API keys or source text. Audit rows
are not executable checkpoints; engine-specific resume remains authoritative.
"""
from contextlib import contextmanager
from threading import Event, Thread
import logging
from time import monotonic
from .quality_center import execution_report
from .job_manager import JobStore
from .process_admission import parent_admission, AdmissionBusy
from .resource_runtime import resource_plan, resource_status

class TaskBusy(RuntimeError):
    """Another process owns the shared execution slot."""

@contextmanager
def gui_task_scope(kind, root, *, cancel=None, wait_seconds=0., on_wait=None, on_forecast=None, ticket=None):
    root.mkdir(parents=True,exist_ok=True)
    started = monotonic()
    monitor = None
    outcome_box = {}
    plan = None
    forecast = None
    history = None
    adaptation = None
    admitted = None
    work_started = None
    work_finished = None
    director_start = None
    from .cache_telemetry import snapshot as cache_snapshot, delta as cache_delta
    cache_start = None
    def audit(outcome, exc=None):
        try:
            telemetry = monitor.finish() if monitor else {}
            end = resource_status()
            now = monotonic()
            if forecast is not None:
                telemetry['resource_forecast'] = forecast
            if adaptation is not None:
                telemetry['resource_adaptation'] = adaptation
            if outcome == 'completed' and history is not None and plan is not None and work_started is not None:
                try:
                    history.record(kind, plan, telemetry, max(0., (work_finished or monotonic())-work_started))
                except Exception:
                    logging.exception('Resource history not saved')
            telemetry['process_cache_delta'] = cache_delta(cache_start, cache_snapshot()) if cache_start is not None else {}
            telemetry['admission_wait_seconds'] = round((admitted if admitted is not None else now)-started, 6)
            telemetry['work_seconds'] = round((work_finished if work_finished is not None else now)-work_started, 6) if work_started is not None else None
            telemetry['process_resource_delta'] = {k: round(end[k]-director_start[k], 6) for k in ('admissions','wait_seconds','active_seconds','pressure_rejections','pressure_recoveries')} if director_start is not None else {}
            if director_start is not None and 'region_model_cache' in end:
                previous = director_start.get('region_model_cache', {})
                current = end['region_model_cache']
                telemetry['region_model_cache_delta'] = {k: round(current[k]-previous.get(k, 0), 6)
                    for k in ('hits','loads','load_seconds','releases')}
            if director_start is not None and 'rapid_model_cache' in end:
                previous = director_start.get('rapid_model_cache', {})
                telemetry['rapid_model_cache_delta'] = {k: round(end['rapid_model_cache'][k]-previous.get(k,0), 6) for k in ('hits','loads','releases','load_seconds')}
            telemetry['model_lease_state'] = {name: {key: end[name][key] for key in ('cached', 'idle_ttl_seconds')}
                for name in ('region_model_cache', 'rapid_model_cache') if name in end}
            execution_report(root/'projects'/'quality_reports', kind, outcome, elapsed=monotonic()-started, error_type=type(exc).__name__ if exc else None, telemetry=telemetry)
        except Exception:
            logging.exception('Execution report not saved')
    lease = parent_admission(root, cancel=cancel, wait_seconds=max(0., min(float(wait_seconds), 120.)), on_wait=on_wait)
    try:
        lease.__enter__()
        admitted = monotonic()
    except InterruptedError as exc:
        audit('cancelled', exc)
        raise
    except AdmissionBusy as exc:
        audit('blocked', exc)
        raise TaskBusy(str(exc)) from exc
    try:
        # Counters start only after exclusive admission: waiting jobs must not
        # attribute another job's activity to themselves.
        director_start = resource_status()
        cache_start = cache_snapshot()
        if cancel is not None and cancel.is_set():
            exc = InterruptedError('Đã hủy trước khi bắt đầu')
            audit('cancelled', exc)
            raise exc
        if ticket is not None:
            ticket.start(kind,root)
            store,job,owner=ticket.store,ticket.job,ticket.owner
        else:
            store=JobStore(root/'gui_tasks.sqlite3')
            job=store.create(kind, {'scope':'GUI execution audit; not replayable'})
            owner=store.claim(job,start=True)
        stop=Event()
        def beat():
            while not stop.wait(5):
                try:
                    if not store.heartbeat(job,owner):break
                except Exception:logging.exception('GUI task heartbeat')
        thread=Thread(target=beat,daemon=True)
        try:
            thread.start()
            from .resource_forecast import ResourceHistory
            from .resource_runtime import task_cpu_ceiling
            plan = resource_plan()
            history = ResourceHistory(root/'resource_history.json')
            forecast = history.forecast(kind, plan)
            memory = plan.get('memory_at_start') or {}
            available = memory.get('available')
            critical = isinstance(available, (int, float)) and available < 2 * 2**30
            if critical or (forecast is not None and forecast['low_headroom']):
                from .resource_runtime import reclaim_for_forecast
                if reclaim_for_forecast():
                    plan = resource_plan()
                    forecast = history.forecast(kind, plan)
            plan, forecast, adaptation = history.adapt_cpu(kind, plan)
            if forecast is not None and on_forecast is not None:
                on_forecast(forecast)
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy trong khi chuẩn bị tác vụ')
            store.checkpoint(job,plan,0.,owner=owner)
            from .performance_monitor import PerformanceMonitor
            monitor = PerformanceMonitor()
            try:
                monitor.start()
            except Exception:
                logging.exception('Optional performance monitor unavailable')
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy trước khi xử lý')
            work_started = monotonic()
            try:
                with task_cpu_ceiling(plan['cpu_threads']):
                    yield outcome_box
            finally:
                work_finished = monotonic()
            outcome=outcome_box.get('story')
            workflow=outcome_box.get('workflow')
            if ticket is not None:
                status=outcome_box.get('recognition')
                if workflow:
                    from .workflow_outcome import workflow_outcome
                    workflow=workflow_outcome(workflow)
                    state=workflow['outcome']
                    fraction=min(.999,workflow['done']/workflow['total']) if workflow['total'] else 0.
                    data=dict(plan,workflow_outcome=workflow)
                elif outcome:
                    state=outcome['outcome']; scope=outcome['scope_targets']
                    fraction=min(.999,outcome['completed_targets']/scope) if scope else 0.
                    data=dict(plan,story_outcome={k:outcome[k] for k in
                        ('outcome','scope_targets','completed_targets','remaining_targets','needs_review_targets')})
                elif status:
                    state=status['outcome']; fraction=.999 if status['cue_count'] else 0.
                    data=dict(plan,recognition_outcome={k:status[k] for k in ('outcome','cue_count','reason_codes')})
                else:
                    state='completed'; fraction=.999; data=plan
                ticket.stage(state,data,fraction)
                audit(state)
            elif workflow:
                from .workflow_outcome import workflow_outcome
                workflow=workflow_outcome(workflow)
                state=workflow['outcome']
                fraction=min(.999,workflow['done']/workflow['total']) if workflow['total'] else 0.
                store.checkpoint(job,dict(plan,workflow_outcome=workflow),fraction,owner=owner)
                if state=='paused':
                    store.transition(job,'pausing',owner=owner);store.transition(job,'paused',owner=owner)
                elif state=='cancelled':
                    store.transition(job,'cancelling',owner=owner);store.transition(job,'cancelled',owner=owner)
                elif state=='failed':
                    store.transition(job,'failed',owner=owner)
                else:
                    store.transition(job,'finalizing',owner=owner);store.transition(job,state,owner=owner)
                audit(state)
            elif outcome:
                state=outcome['outcome']
                scope=outcome['scope_targets']
                fraction=min(.999,outcome['completed_targets']/scope) if scope else 0.
                # Audit only; never persist source text, response, or API configuration.
                store.checkpoint(job,dict(plan,story_outcome={k:outcome[k] for k in
                    ('outcome','scope_targets','completed_targets','remaining_targets','needs_review_targets')}),fraction,owner=owner)
                if state=='paused':
                    store.transition(job,'pausing',owner=owner);store.transition(job,'paused',owner=owner)
                elif state=='cancelled':
                    store.transition(job,'cancelling',owner=owner);store.transition(job,'cancelled',owner=owner)
                elif state=='failed':
                    store.transition(job,'failed',owner=owner)
                else:
                    store.transition(job,'finalizing',owner=owner);store.transition(job,state,owner=owner)
                audit(state)
            elif outcome_box.get('recognition'):
                status=outcome_box['recognition'];state=status['outcome']
                store.checkpoint(job,dict(plan,recognition_outcome={k:status[k] for k in ('outcome','cue_count','reason_codes')}),.999 if status['cue_count'] else 0.,owner=owner)
                if state=='paused':
                    store.transition(job,'pausing',owner=owner);store.transition(job,'paused',owner=owner)
                elif state=='failed':
                    store.transition(job,'failed',owner=owner)
                else:
                    store.transition(job,'finalizing',owner=owner);store.transition(job,state,owner=owner)
                audit(state)
            else:
                store.transition(job,'finalizing',owner=owner);store.transition(job,'completed',owner=owner)
                audit('completed')
        except Exception as exc:
            from .task_runtime import TaskCancelled
            from .pipeline import Cancelled
            from .tts_memory import TTSMemoryPause
            if isinstance(exc,TTSMemoryPause):
                if ticket is not None: ticket.finish('paused',type(exc).__name__)
                else: store.transition(job,'pausing',owner=owner);store.transition(job,'paused',owner=owner)
                audit('paused',exc)
            elif isinstance(exc,(TaskCancelled,Cancelled,InterruptedError)):
                if ticket is not None: ticket.finish('cancelled',type(exc).__name__)
                else: store.transition(job,'cancelling',owner=owner);store.transition(job,'cancelled',owner=owner)
                audit('cancelled', exc)
            else:
                if ticket is not None: ticket.finish('failed',type(exc).__name__)
                else: store.transition(job,'failed',error=type(exc).__name__,owner=owner)
                audit('failed', exc)
            raise
        finally:
            if monitor:
                monitor.stop.set()
                if monitor.thread and monitor.thread.is_alive(): monitor.thread.join()
            stop.set()
            if thread.ident is not None: thread.join()
    finally:
        # Still own the admission slot, but inference has returned or unwound.
        try:
            from .resource_runtime import reclaim_idle_tts
            reclaim_idle_tts()
        except Exception:
            logging.exception('Idle model cleanup failed')
        finally:
            lease.__exit__(None, None, None)
