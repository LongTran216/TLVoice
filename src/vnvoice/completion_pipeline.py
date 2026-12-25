"""Bounded, user-reviewed completion orchestration; never auto-export."""
from dataclasses import dataclass, field

MAX_CONTENT_BATCHES = 3

STAGES = ('scan', 'timing', 'recover', 'retiming', 'deep')

@dataclass
class CompletionPipeline:
    completed: list = field(default_factory=list)
    timing_dirty: bool = False
    elapsed: dict = field(default_factory=dict)

    # Session-only: explicit restart gets a fresh bounded allowance.
    content_batches: int = field(default=0, compare=False)
    content_elapsed: float = field(default=0.0, compare=False)

    content_stop_reason: str = field(default="", compare=False)

    recovery_stop_reason: str = field(default="", compare=False)
    recovery_pending: bool = field(default=False, compare=False)

    def finish_recovery(self, reason, gaps, attempted):
        """A bounded pass may advance the workflow without certifying completion.

        Only confirmed scheduling evidence counts; it is not proof of silence.
        Pending recovery is not persisted as a completed stage.
        """
        from .recovery_stop import covers_current_gaps
        self.recovery_stop_reason = reason
        self.recovery_pending = bool(gaps) and not covers_current_gaps(attempted, gaps)
        return not self.recovery_pending

    def continue_content(self, before, after, *, changed=False, elapsed=0.0):
        """Only repeat with strictly fewer eligible cues and unchanged snapshot."""
        self.content_batches += 1
        self.content_elapsed += max(0.0, elapsed)
        if changed:
            self.content_stop_reason = "snapshot_changed"
        elif type(before) is not int or type(after) is not int or before < 0 or after < 0:
            self.content_stop_reason = "invalid_counts"
        elif after == 0:
            self.content_stop_reason = "no_eligible_cues"
        elif after >= before:
            self.content_stop_reason = "no_progress"
        elif self.content_batches >= MAX_CONTENT_BATCHES:
            self.content_stop_reason = "batch_limit"
        else:
            self.content_stop_reason = ""
        return not self.content_stop_reason

    def resume_pending(self, gaps, attempted):
        """Reopen only recovery when an exact-snapshot checkpoint has unfinished gaps.

        Keep completed timing/content work until a subsequent edit invalidates it.
        The caller supplies validated persistent evidence, not planned windows.
        """
        from .recovery_stop import covers_current_gaps
        if not gaps or 'recover' not in self.completed or covers_current_gaps(attempted, gaps):
            return False
        self.completed.remove('recover')
        self.elapsed.pop('recover', None)
        return True

    def reopen_content(self):
        """A new explicit session may review the next bounded content batch.

        Current cue evidence, not a previous batch marker, determines eligibility.
        Do not reopen during the same session: its decode budget stays bounded.
        """
        if 'deep' not in self.completed:
            return False
        self.completed.remove('deep')
        self.elapsed.pop('deep', None)
        return True

    def next_stage(self, status, *, has_cues, edge_only=False, pending_timing=False, needs_content=True):
        done = set(self.completed)
        if status['stage'] == 'scan':
            return 'scan' if 'scan' not in done else 'finish'
        if has_cues and 'timing' not in done and (edge_only or pending_timing):
            return 'timing'
        if status.get('gaps') and 'recover' not in done:
            return 'recover'
        if has_cues and 'timing' not in done:
            return 'timing'
        if has_cues and self.timing_dirty and 'timing' in done and 'retiming' not in done:
            return 'retiming'
        if has_cues and needs_content and 'deep' not in done and self.content_batches < MAX_CONTENT_BATCHES:
            return 'deep'
        return 'finish'

    def mark(self, stage, *, changed=False, elapsed=None):
        if stage not in STAGES or stage in self.completed:
            raise ValueError('Invalid or repeated completion stage')
        self.completed.append(stage)
        if stage == 'recover' and changed:
            # Added cues need new content verification, even on a resumed run.
            for stale in ('deep', 'retiming'):
                if stale in self.completed:
                    self.completed.remove(stale)
                self.elapsed.pop(stale, None)
            if 'timing' in self.completed:
                self.timing_dirty = True
        if stage in ('timing', 'retiming'):
            self.timing_dirty = False
            if changed and 'deep' in self.completed:
                self.completed.remove('deep')
                self.elapsed.pop('deep', None)
        if elapsed is not None:
            self.elapsed[stage] = elapsed


def pipeline_key(scope, cues, spans, duration, sensitivity, locked):
    from .subtitle_evidence_store import digest
    if not scope or not scope[0] or not scope[0][5] or scope[0][6] is None:
        return None
    return digest(['rc701-pipeline-v2', scope, [(c.start_ms,c.end_ms,c.text,c.speaker,c.karaoke) for c in cues], spans, duration, sensitivity, sorted(locked)])


def save_pipeline(root, key, run):
    from .completion_checkpoint import _write
    completed = [stage for stage in run.completed if not (stage == 'recover' and run.recovery_pending)]
    elapsed = {stage: value for stage, value in run.elapsed.items() if stage in completed}
    return _write(root, 'pipeline', key, {'completed':completed,'timing_dirty':run.timing_dirty,'elapsed':elapsed})


def restore_pipeline(root, key):
    from .completion_checkpoint import _read
    data = _read(root, 'pipeline', key)
    stages = (data or {}).get('completed')
    if not isinstance(stages,list) or not all(isinstance(s,str) and s in STAGES for s in stages) or len(set(stages)) != len(stages):
        return CompletionPipeline()
    import math
    dirty = data.get('timing_dirty', False)
    elapsed = data.get('elapsed', {})
    if type(dirty) is not bool or not isinstance(elapsed, dict) or any(k not in stages or type(v) not in (int,float) or not math.isfinite(v) or v < 0 for k,v in elapsed.items()):
        return CompletionPipeline()
    if dirty and ('timing' not in stages or 'retiming' in stages):
        return CompletionPipeline()
    return CompletionPipeline(list(stages),dirty,elapsed)



def reset_pipeline(root, key):
    """Explicit fresh run resets scheduling evidence, not ASR decode caches."""
    from .auto_recovery_ledger import reset_history
    run = CompletionPipeline()
    if key is not None:
        if not reset_history(root, key) or not save_pipeline(root, key, run):
            raise OSError('Không thể đặt lại checkpoint phục hồi. Kiểm tra quyền ghi dữ liệu.')
    return run
