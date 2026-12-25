"""Coverage guidance; no claim of lexical accuracy from interval evidence."""
from .speech_workspace import coverage_rows, coverage_snapshot


def completion_status(spans, cues):
    if spans is None:
        return dict(stage='scan', gaps=None, message='Chưa có bản đồ âm thanh hợp lệ. Quét trước khi kết luận độ bao phủ.')
    snapshot=coverage_snapshot(spans,coverage_rows(cues),minimum=100)
    gaps,total,missing=snapshot["gaps"],snapshot["total_ms"],snapshot["missing_ms"]
    if gaps:
        message=f'{len(gaps)} vùng nghi thiếu · {missing/1000:.2f} giây. Phục hồi hoặc nghe đối chiếu; không tự lặp nếu không có câu mới.'
    elif not total:
        message='Không có vùng âm thanh ứng viên trong bản đồ hiện tại. Chưa thể xác nhận đủ lời thoại.'
    else:
        message='Không còn vùng nghi thiếu từ 100 ms theo bản đồ hiện tại. Kiểm chứng nội dung, timecode và cấu trúc.'
    if snapshot['short_missing_ms']:
        message+=f' Còn {snapshot["short_missing_ms"]} ms vùng dưới ngưỡng 100 ms, cần kiểm tra biên.'
    return dict(snapshot,stage='recover' if gaps else 'verify',message=message)


def selection_indices(results, repeats, uncertain, mode):
    if mode=='none': return set()
    if mode=='all': return set(range(len(results)))
    if mode!='safe': raise ValueError('Invalid selection mode')
    return {i for i,c in enumerate(results) if i not in repeats and (c.start_ms,c.end_ms,c.text) not in uncertain}


class CompletionRun:
    """A bounded, opt-in dialogue recovery session. No automatic text edits.

    Attempted windows are scheduling evidence, not proof they contain no speech.
    A batch can stop early inside the decoder, so remaining gaps stay visible.
    """
    def __init__(self, max_batches=2, max_target_ms=45000):
        self.max_batches=max_batches
        self.max_target_ms=max_target_ms
        self.attempted=[]
        self.batches=0
        self.before=None
        self.last_windows=()
        self.confirmed_attempted=[]
        self.incomplete_batches=0
        self.prior_attempted=[]

    def renew(self):
        """Fresh budget, retaining only confirmed scheduling evidence."""
        from .speech_first import union
        fresh=CompletionRun(self.max_batches,self.max_target_ms)
        fresh.prior_attempted=union(self.prior_attempted+self.confirmed_attempted)
        return fresh

    def record_result(self, result, *, unresolved=()):
        """Confirm only completed windows without outstanding review proposals.

        Unresolved proposals remain eligible in a later session, but the
        current run still excludes every dispatched window to prevent loops.
        """
        from .recovery_attempt_evidence import reviewed_attempt_windows
        from .speech_first import union
        confirmed=reviewed_attempt_windows(result,self.last_windows,unresolved)
        self.confirmed_attempted=union(self.confirmed_attempted+confirmed)
        if len(confirmed)!=len(self.last_windows):
            self.incomplete_batches+=1

    def plan(self, spans, cues, duration, *, prior_empty=()):
        from .speech_first import union
        status=completion_status(spans,cues)
        if status['stage']!='recover': return (),status['stage']
        if self.batches>=self.max_batches: return (), 'budget'
        # Subtract attempted target windows, including rejected or deferred results.
        # They can be revisited manually, but never automatically in this run.
        self.prior_attempted=union(self.prior_attempted+list(prior_empty))
        attempted=union(self.prior_attempted+self.attempted)
        from .adaptive_recovery_plan import select_targets,pending_targets
        windows=pending_targets(status['gaps'],cues,duration,attempted)
        chosen=select_targets(windows,cues,self.max_target_ms)
        if not chosen:
            if self.incomplete_batches:
                return (), 'incomplete'
            return (), 'no_progress' if self.before is not None and status['missing_ms']>=self.before else 'attempted'
        chosen=tuple(sorted(chosen))
        self.last_windows=chosen
        self.attempted=union(self.attempted+list(chosen))
        self.batches+=1
        self.before=status['missing_ms']
        return chosen,'recover'


def completion_groups(actions):
    """Stable task groups and compact labels; never lose an available action."""
    definitions = (
        ('Duyệt tập trung', (('mixed_auto','Thu thập tự động'), ('mixed_continue','Tiếp tục thu thập'), ('mixed_start','Thu thập đề xuất'), ('mixed_review','Duyệt tập trung'), ('mixed_cancel','Hủy thu thập'))),
        ('01 · Phục hồi lời thoại', (('scan_full','Quét lời nói toàn nguồn'), ('recover','Quét / phục hồi'), ('auto','Tự động có duyệt'))),
        ('02 · Kiểm chứng nội dung', (('deep','Kiểm chứng ưu tiên'), ('full','Kiểm chứng toàn bộ'))),
        ('03 · Thời gian & cấu trúc', (('timing','Căn chỉnh timecode'), ('audit','Kiểm tra cấu trúc'))),
        ('04 · Kết quả', (('export','Xuất lại phụ đề'),)),
        ('Tác vụ nâng cao', (('pipeline','Hoàn thiện từng bước'),)),
    )
    remaining = {key:(key,label,desc) for key,label,desc in actions}
    groups = []
    for heading, specs in definitions:
        items=[]
        for key,label in specs:
            if key in remaining:
                _,original_label,desc=remaining.pop(key); items.append((key,original_label if key in ("mixed_review","mixed_cancel") else label,desc))
        if items: groups.append((heading,items))
    if remaining: groups.append(('Tác vụ khác',list(remaining.values())))
    return groups


def completion_dashboard(status, groups, plan, audit, evidence, timing, actions):
    """Recommend a task using structured evidence, never report-text parsing.

    Edge hints are advisory. Mixed/isolated gaps remain eligible for recovery;
    only edge-only gaps can put timing first when no current timing evidence.
    """
    keys={key for key,_,_ in actions}
    stage=status['stage']
    gaps=status.get('gaps')
    if stage=='scan':
        key,reason='recover','Chưa có bản đồ lời nói'
        compact='Chưa quét bản đồ âm thanh'
    elif gaps:
        compact=f'{len(gaps)} vùng nghi thiếu · {status.get("missing_ms",0)/1000:.2f} giây'
        from .boundary_sync import valid_boundary
        boundary=(timing or {}).get('boundary')
        if ('timing' in keys and valid_boundary(boundary) and boundary['total']==len(gaps)
                and boundary['total_ms']==status.get('missing_ms') and boundary['full']>0
                and 2*boundary['covered_ms']>=boundary['total_ms']):
            key,reason='timing','Có bằng chứng khớp chữ tại biên; duyệt timecode trước, giữ các vùng còn thiếu'
        elif groups and groups.get('edge')==len(gaps) and not timing and 'timing' in keys:
            key,reason='timing','Các vùng thiếu đều sát biên; kiểm tra timecode trước'
        else:
            key,reason='recover','Còn vùng cần phục hồi hoặc nghe đối chiếu'
    else:
        compact='Không phát hiện vùng nghi thiếu từ 100 ms' if status.get('total_ms') else 'Chưa có bằng chứng lời nói'
        if status.get('short_missing_ms'):
            compact+=f' · còn {status["short_missing_ms"]} ms dưới ngưỡng'
        if not status.get('total_ms') or audit.get('error_count'):
            key,reason='audit','Kiểm tra nguồn và cấu trúc phụ đề'
        elif plan.get('timing') or status.get('short_missing_ms') or (not timing and 'timing' in keys) or (timing and timing.get('proposed')):
            key,reason='timing','Cần kiểm tra hoặc duyệt timecode'
        elif plan.get('regions'):
            key,reason='deep','Còn câu cần kiểm chứng nội dung'
        elif any(v!='match' for v in evidence.values()) or plan.get('protected') or audit.get('warning_count') or (timing and any(timing.get(k) for k in ('ambiguous','conflict','no_evidence','protected'))):
            key,reason='audit','Còn cảnh báo hoặc câu cần nghe đối chiếu'
        else:
            key,reason='audit','Nghe đối chiếu cuối trước khi xuất'
    if key not in keys:
        if key=='deep' and 'full' in keys: key='full'
        else:
            key='audit' if 'audit' in keys else None
            reason='Nghe đối chiếu trước' if key else 'Chưa có tác vụ phù hợp; kiểm tra cấu hình'
    triage=''
    if groups:
        if groups.get('audio_only'): triage=f'{groups["audio_only"]} vùng âm thanh chưa phân biệt lời hát / nhạc / nhiễu.'
        else: triage=f'{groups["edge"]} sát biên · {groups["isolated"]} vùng còn lại · chỉ là gợi ý phân nhóm.'
    return dict(status,compact_message=compact,triage_message=triage,recommended_action=key,recommendation_reason=reason)


def completion_commands(actions, recommended):
    """One prominent next step, one export, remaining commands grouped once."""
    by_key = {a[0]: a for a in actions}
    primary = by_key.get(recommended) if recommended != 'export' else None
    export = by_key.get('export')
    remaining = [a for k, a in by_key.items()
                 if k != 'export' and (primary is None or k != primary[0])]
    return primary, export, completion_groups(remaining)


def workspace_actions(actions, content_type, model, language, *, translated=False):
    """Hide commands whose existing handler preconditions are known to fail.

    No inference, configuration changes or automatic export. Manual recovery
    and session review/cancel remain available, even with a local ASR model.
    """
    from .chinese_asr import MODELS
    local = model in MODELS
    explicit = bool((language or '').strip()) and (language or '').strip().lower() != 'auto'
    blocked = {}
    def block(keys, reason):
        for key in keys:
            blocked.setdefault(key, reason)
    if local:
        block(('mixed_auto','mixed_continue','pipeline','auto','deep','full','timing'), 'Chọn Whisper để sử dụng các tác vụ kiểm chứng nâng cao.')
    if not explicit:
        block(('mixed_auto','mixed_continue','pipeline','deep','full'), 'Chọn ngôn ngữ nguyên ngữ cụ thể để kiểm chứng nội dung.')
    if content_type != 'dialogue':
        block(('mixed_auto','mixed_continue','pipeline','auto','deep'), 'Tác vụ tự động này chỉ hỗ trợ hội thoại.')
    if translated:
        block(('full','deep','pipeline','mixed_auto','mixed_continue'), 'Kiểm chứng nội dung tự động cần phụ đề nguyên ngữ, không phải bản dịch đã liên kết.')
    available = [a for a in actions if a[0] not in blocked]
    reasons = list(dict.fromkeys(blocked[a[0]] for a in actions if a[0] in blocked))
    return available, reasons
