"""Conservative dependency-aware invalidation for the existing production manifest."""
from time import monotonic
from stat import S_ISREG


def dependencies(config, translating):
    source = ('Chuẩn hóa nguồn',) if config.normalize_source_audio else (('Kiểm tra audio nguồn',) if config.auto_check_source_audio else ())
    graph = {name: () for name in source}
    graph['Nhận dạng và dịch'] = source
    graph['Phân vai'] = ('Nhận dạng và dịch',)
    content = 'Phân vai'
    if translating:
        graph['Dịch Gemini'] = (content,)
        content = 'Dịch Gemini'
    if config.remove:
        graph['Xóa phụ đề'] = source
    if config.dub:
        graph['Lồng tiếng'] = (content, *source)
    graph['Chuẩn bị phụ đề'] = (content,)
    graph['Xuất video'] = ('Chuẩn bị phụ đề', *source, *(( 'Xóa phụ đề',) if config.remove else ()), *(( 'Lồng tiếng',) if config.dub else ()))
    return graph


def invalidate(completed, graph, name):
    affected = {name}
    while True:
        more = {stage for stage, parents in graph.items() if affected.intersection(parents)}
        if more <= affected:
            break
        affected.update(more)
    removed = [stage for stage in graph if stage in affected and stage in completed]
    for stage in removed:
        completed.pop(stage, None)
    return removed


def validate_graph(graph):
    """Reject unknown parents and cycles before any expensive work."""
    pending = set(graph)
    resolved = set()
    while pending:
        ready = {name for name in pending if set(graph[name]) <= resolved}
        if not ready:
            raise ValueError('Invalid production dependencies: ' + ', '.join(sorted(pending)))
        resolved.update(ready)
        pending.difference_update(ready)


class StageDirector:
    def __init__(self, state, graph):
        validate_graph(graph)
        self.state = state
        self.graph = {name: tuple(parents) for name, parents in graph.items()}
        self.ancestors = {}
        for name in self.graph:
            ancestors = set(self.graph[name])
            pending = list(ancestors)
            while pending:
                for parent in self.graph[pending.pop()]:
                    if parent not in ancestors:
                        ancestors.add(parent)
                        pending.append(parent)
            self.ancestors[name] = tuple(p for p in self.graph if p in ancestors)
        self.verified = set()
        self.outputs = {}
        self.state['performance'] = {'stages': {}, 'reused': 0, 'executed': 0, 'retries': 0}

    def plan(self, paths, *, check, signature):
        """Predict work without executing validators or modifying checkpoints.

        A reuse candidate still needs the normal semantic validator in run().
        """
        if set(paths) != set(self.graph):
            raise ValueError('Production plan paths do not match dependencies')
        decisions = {}
        pending = list(self.graph)
        while pending:
            for name in tuple(pending):
                parents = self.graph[name]
                if not all(parent in decisions for parent in parents):
                    continue
                check()
                path = paths[name]
                scheduled = [p for p in parents if decisions[p]['action'] != 'verify_reuse']
                roots = {r for p in parents for r in decisions[p]['root_causes']}
                # Inspect even a downstream output or one without a checkpoint:
                # an inaccessible destination must not trigger expensive upstream work.
                local_reason = None
                try:
                    try:
                        mode = path.stat().st_mode
                    except FileNotFoundError:
                        mode = None
                    if mode is not None and not S_ISREG(mode):
                        local_reason = 'output_not_regular_file'
                    else:
                        stamp = signature(path) if mode is not None else None
                except OSError:
                    local_reason = 'output_unreadable'
                if local_reason:
                    action, reason = 'blocked', local_reason
                    roots.add(name)
                elif roots:
                    action, reason = 'deferred', 'dependency_blocked'
                elif scheduled:
                    action, reason = 'execute', 'dependency_scheduled'
                elif name not in self.state['completed']:
                    action, reason = 'execute', 'no_checkpoint'
                elif stamp is None:
                    action, reason = 'execute', 'missing_output'
                elif stamp != self.state['completed'][name]:
                    action, reason = 'execute', 'checkpoint_mismatch'
                else:
                    action, reason = 'verify_reuse', 'matching_checkpoint'
                decisions[name] = {'action': action, 'reason': reason, 'dependencies_scheduled': scheduled,
                                   'root_causes': [r for r in self.graph if r in roots]}
                pending.remove(name)
        plan = {'stages': decisions, 'execute': sum(d['action'] == 'execute' for d in decisions.values()),
                'verify_reuse': sum(d['action'] == 'verify_reuse' for d in decisions.values()),
                'blocked': sum(d['action'] == 'blocked' for d in decisions.values()),
                'deferred': sum(d['action'] == 'deferred' for d in decisions.values()),
                'blockers': [{'stage': n, 'reason': d['reason'],
                              'affected_stages': [k for k, v in decisions.items() if n in v['root_causes']]}
                             for n, d in decisions.items() if d['action'] == 'blocked'],
                'scope': 'forecast_not_validation'}
        self.state['task_plan'] = plan
        return plan

    def require_executable_plan(self, plan):
        """Stop before inference on observed destination errors; preserve checkpoints for resume."""
        blockers = plan['blockers']
        if blockers:
            details = '; '.join(f"{b['stage']}: {b['reason']}" for b in blockers)
            raise RuntimeError('Không thể tiếp tục sản xuất; kiểm tra tệp đầu ra: ' + details)

    def run(self, name, output, action, validator, *, check, signature, persist, report, retry_validation=False, on_commit=None):
        if name not in self.graph or name in self.verified:
            raise ValueError('Unknown or repeated production stage: ' + name)
        missing = set(self.graph[name]) - self.verified
        if missing:
            raise RuntimeError('Unverified production dependencies: ' + ', '.join(sorted(missing)))
        def verify_dependencies():
            invalid = []
            for parent in self.ancestors[name]:
                path, expected = self.outputs[parent]
                try:
                    valid = path.is_file() and signature(path) == expected
                except OSError:
                    valid = False
                if not valid:
                    invalid.append(parent)
            if invalid:
                for parent in invalid:
                    invalidate(self.state['completed'], self.graph, parent)
                persist()
                raise RuntimeError('Verified dependency changed: ' + ', '.join(invalid))
        started = monotonic()
        stats = self.state['performance']
        record = stats['stages'][name] = {'status': 'checking', 'invalidated': [], 'attempts': 0, 'validation_errors': []}
        # Exclusive timing of top-level operations; nested engine metrics are separate.
        timings = record['operation_metrics'] = {}
        def measured(label, fn):
            def invoke(*args, **kwargs):
                row = timings.setdefault(label, {'calls': 0, 'seconds': 0.0, 'errors': 0})
                row['calls'] += 1
                begin = monotonic()
                try:
                    return fn(*args, **kwargs)
                except BaseException:
                    row['errors'] += 1
                    raise
                finally:
                    row['seconds'] += monotonic() - begin
            return invoke
        check = measured('input_check', check)
        signature = measured('signature', signature)
        persist = measured('persist', persist)
        action = measured('execute', action)
        validator = measured('validate', validator)
        report = measured('report', report)
        planned = self.state.get('task_plan', {}).get('stages', {}).get(name)
        if planned is not None:
            record['planned_action'] = planned['action']
            record['planned_reason'] = planned['reason']
        try:
            check()
            verify_dependencies()
            report(name)
            try:
                stamp = signature(output) if output.is_file() else None
            except OSError:
                record['reason'] = 'output_unreadable'
                record['invalidated'] = invalidate(self.state['completed'], self.graph, name)
                persist()
                raise
            record['reason'] = 'missing_output' if stamp is None else 'checkpoint_mismatch'
            if stamp is not None and self.state['completed'].get(name) == stamp:
                try:
                    validator(output)
                    if signature(output) != stamp:
                        raise ValueError('Output changed during validation')
                except InterruptedError:
                    raise
                except Exception:
                    record['reason'] = 'validation_failed'
                    check()
                else:
                    check()
                    record['status'] = 'reused'
                    record['reason'] = 'validated_checkpoint'
                    verify_dependencies()
                    self.outputs[name] = (output, stamp)
                    self.verified.add(name)
                    stats['reused'] += 1
                    return
            record['invalidated'] = invalidate(self.state['completed'], self.graph, name)
            record['status'] = 'running'
            persist()
            for attempt in range(2 if retry_validation else 1):
                check()
                verify_dependencies()
                record['attempts'] += 1
                before = signature(output) if output.is_file() else None
                action(output)
                check()
                verify_dependencies()
                try:
                    if not output.is_file():
                        raise ValueError('Missing production output')
                    stamp = signature(output)
                    if stamp == before:
                        raise ValueError('Production action left stale output unchanged')
                    validator(output)
                    if signature(output) != stamp:
                        raise ValueError('Output changed during validation')
                except ValueError as exc:
                    record['validation_errors'].append(str(exc))
                    check()
                    verify_dependencies()
                    if not retry_validation or attempt:
                        raise
                    stats['retries'] += 1
                    persist()
                    continue
                break
            check()
            verify_dependencies()
            self.state['completed'][name] = stamp
            record['status'] = 'executed'
            stats['executed'] += 1
        except BaseException:
            record['status'] = 'failed_or_interrupted'
            raise
        finally:
            record['elapsed_seconds'] = round(monotonic() - started, 6)
        # Commit only successfully validated outputs, including derived metadata.
        try:
            if on_commit is not None:
                on_commit(name, record)
            check()
            verify_dependencies()
            if signature(output) != stamp:
                raise ValueError('Production output changed during commit')
            persist()
        except BaseException:
            invalidate(self.state['completed'], self.graph, name)
            record['status'] = 'failed_or_interrupted'
            stats['executed'] -= 1
            raise
        check()
        self.outputs[name] = (output, stamp)
        self.verified.add(name)

    def finalize(self, *, check, signature, persist):
        """Verify the complete workflow, including independent branches."""
        check()
        missing = set(self.graph) - self.verified
        if missing:
            raise RuntimeError('Incomplete production workflow: ' + ', '.join(sorted(missing)))
        invalid = []
        for name in self.graph:
            check()
            path, expected = self.outputs[name]
            try:
                valid = path.is_file() and signature(path) == expected
            except OSError:
                valid = False
            if not valid:
                invalid.append(name)
        if invalid:
            for name in invalid:
                invalidate(self.state['completed'], self.graph, name)
            persist()
            raise RuntimeError('Production output changed before completion: ' + ', '.join(invalid))
        check()
        return {'verified_stages': list(self.graph), 'stage_count': len(self.graph),
                'status': 'verified', 'scope': 'artifact_integrity_not_semantic_accuracy'}
