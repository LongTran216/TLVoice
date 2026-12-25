"""Snapshot-bound, opt-in collection of independent subtitle proposals."""
from dataclasses import dataclass, replace
from .review_workspace import ReviewRow
from .subtitle_transaction import plan_mixed
from .video_tools import srt_time

@dataclass(frozen=True)
class Proposal:
    kind: str
    value: object
    view: ReviewRow

class MixedReview:
    def __init__(self, key):
        self.key = key
        self.groups = {}
        self.recovery_batches = ()
        self.recovery_cursor = 0
        self.recovery_partial = 0
        self.recovery_outcomes = []
        self.recovery_active = None
        self.recovery_retry_start = None
        self.recovery_basis = None  # None means legacy/manual; () is a frozen empty basis.
        self.recovery_map_key = None
        self.recovery_completed = []
        self.recovery_attempt_windows = []
        self._recovery_plan_signature = None
        self._recovery_plan_primary = None

    def stage(self, key, kind, values, views):
        if key != self.key:
            raise ValueError('Phiên duyệt đã đổi; không lưu đề xuất cũ.')
        if kind not in ('addition','content','timing'):
            raise ValueError('Loại đề xuất không hợp lệ.')
        values, views = list(values), list(views)
        if len(values) != len(views):
            raise ValueError('Dữ liệu đề xuất không đồng nhất.')
        # Replace same-kind results rather than accumulate stale alternatives.
        self.groups[kind] = tuple(Proposal(kind,v,replace(r,kind=kind)) for v,r in zip(values,views))

    def prepare_recovery(self, batches):
        batches = tuple(tuple(tuple(row) for row in batch) for batch in batches)
        if self.recovery_batches and (self.recovery_batches if self.recovery_retry_start is None else self.recovery_batches[:self.recovery_retry_start]) != batches:
            raise ValueError('Bản đồ vùng phục hồi đã đổi; hủy phiên cũ trước.')
        if self.recovery_retry_start is None:
            self.recovery_batches = batches

    def prepare_shared_recovery(self, spans, cues, duration, history):
        """Freeze admission evidence once; subsequent checkpoints may grow."""
        from .auto_recovery_ledger import _valid
        from .subtitle_evidence_store import digest
        from .interval_geometry import subtract
        from .subtitle_completion import completion_status
        from .recovery_workspace import shared_recovery_schedule
        if spans is None:raise ValueError('Chưa có bản đồ lời nói hợp lệ.')
        map_key=digest(['rc1082-mixed-map',spans,duration])
        if self.recovery_basis is None:
            if self.recovery_batches:raise ValueError('Phiên cũ chưa gắn lịch chung.')
            if not _valid(history,duration):raise ValueError('Bằng chứng vùng đã thử không hợp lệ.')
            gaps=completion_status(spans,cues)['gaps']
            self.recovery_basis=tuple(subtract(gaps,subtract(gaps,history,1),1))
            self.recovery_map_key=map_key
        elif self.recovery_map_key!=map_key:
            raise ValueError('Bản đồ vùng phục hồi đã đổi; hủy phiên cũ trước.')
        self.check_recovery_history(history)
        # Validate a loaded plan once, then keep the frozen immutable primary
        # schedule. Rebuilding the entire schedule after each batch is quadratic
        # in long recordings and does not add evidence.
        signature=digest([map_key,self.recovery_basis,[(c.start_ms,c.end_ms,c.text,c.speaker,c.karaoke) for c in cues]])
        primary=self.recovery_batches if self.recovery_retry_start is None else self.recovery_batches[:self.recovery_retry_start]
        if self._recovery_plan_signature is not None:
            if signature!=self._recovery_plan_signature or primary!=self._recovery_plan_primary:
                raise ValueError('Lịch vùng phục hồi đã đổi; hủy phiên cũ trước.')
            return
        gaps=completion_status(spans,cues)['gaps']
        batches=shared_recovery_schedule(cues,gaps,duration,self.recovery_basis)
        self.prepare_recovery(batches)
        self._recovery_plan_signature=signature
        self._recovery_plan_primary=batches

    def check_recovery_history(self,history):
        if history is not None and self.recovery_basis:
            from .recovery_stop import covers_current_gaps
            if not covers_current_gaps(history,self.recovery_basis):
                raise ValueError('Bằng chứng lịch chung đã được đặt lại; hủy phiên cũ trước.')

    def check_recovery_map(self,spans,duration):
        if self.recovery_basis is not None:
            from .subtitle_evidence_store import digest
            if spans is None or self.recovery_map_key!=digest(['rc1082-mixed-map',spans,duration]):
                raise ValueError('Bản đồ vùng phục hồi đã đổi; hủy phiên cũ trước.')

    def confirmed_windows(self, unresolved, *, carry_basis=False):
        """Only successful balanced targets not intersecting unapproved proposals.

        Deep retries never independently certify a balanced attempt.
        """
        from .speech_workspace import SpeechIntervalIndex
        from .speech_first import union
        unresolved=list(unresolved)
        if any(type(c.start_ms) is not int or type(c.end_ms) is not int or not 0<=c.start_ms<c.end_ms for c in unresolved):
            return []
        blocked=SpeechIntervalIndex([(c.start_ms,c.end_ms) for c in unresolved])
        targets=[(a,b) for i,batch in enumerate(self.recovery_batches[:self.recovery_cursor])
                 if i<len(self.recovery_completed) and self.recovery_completed[i] is True
                 for a,b,_ in batch]
        targets.extend(p for batch in self.recovery_attempt_windows for p in batch)
        if carry_basis:targets.extend(self.recovery_basis or ())
        return union((a,b) for a,b in targets if not blocked.visible(a,b))

    def publish_confirmed(self,root,key,duration,unresolved,*,carry_basis=False):
        """Publish after a finished collection or a committed user transaction."""
        if self.recovery_basis is None or key is None:return True
        from .auto_recovery_ledger import record_confirmed_windows
        windows=self.confirmed_windows(unresolved,carry_basis=carry_basis)
        return not windows or record_confirmed_windows(root,key,duration,windows)

    def prepare_retry(self):
        """One extra pass over unresolved geometry, not a claim of missing speech."""
        if self.recovery_retry_start is not None or not self.recovery_batches or self.recovery_cursor != len(self.recovery_batches):
            return False
        from .recovery_workspace import recovery_schedule
        from .recovery_ledger import retry_rows
        batches = recovery_schedule(retry_rows(self.recovery_ledger()))
        self.recovery_retry_start = len(self.recovery_batches)
        self.recovery_batches += batches
        return bool(batches)

    def finish_recovery_batch(self, key, index, values, views, partial=False, *, complete=False, attempt_windows=None):
        if key != self.key or index != self.recovery_cursor or index >= len(self.recovery_batches):
            raise ValueError('Kết quả lượt phục hồi không còn hợp lệ.')
        values, views = list(values), list(views)
        if len(values) != len(views):
            raise ValueError('Dữ liệu đề xuất không đồng nhất.')
        old = self.groups.get('addition', ())
        seen = {(p.value.start_ms,p.value.end_ms,p.value.text) for p in old}
        new = []
        for value,view in zip(values,views):
            k=(value.start_ms,value.end_ms,value.text)
            if k not in seen:
                new.append(Proposal('addition',value,replace(view,kind='addition')))
                seen.add(k)
        self.groups['addition'] = old + tuple(new)
        self.recovery_cursor += 1
        self.recovery_partial += int(bool(partial))
        self.recovery_outcomes.append(bool(partial))
        # A completed balanced worker is scheduling evidence only. Reject foreign
        # or malformed proposals before allowing it to certify any target.
        from .speech_workspace import SpeechIntervalIndex
        targets=SpeechIntervalIndex([(a,b) for a,b,_ in self.recovery_batches[index]])
        valid=all(type(c.start_ms) is int and type(c.end_ms) is int and 0<=c.start_ms<c.end_ms
                  and targets.visible(c.start_ms,c.end_ms) for c in values)
        primary=self.recovery_retry_start is None or index<self.recovery_retry_start
        from .recovery_attempt_evidence import windows
        whole=[(a,b) for a,b,_ in self.recovery_batches[index]]
        proof=windows(attempt_windows) if attempt_windows is not None else []
        if proof is None or len(proof)!=len(set(proof)) or not set(proof)<=set(whole):proof=[]
        confirmed=complete is True and valid and primary and (attempt_windows is None or set(proof)==set(whole))
        self.recovery_completed.append(confirmed)
        self.recovery_attempt_windows.append(tuple(proof) if valid and primary and not confirmed else ())
        self.recovery_active = None

    def recovery_ledger(self):
        """Geometry of unapproved proposals, not proof of speech or accuracy."""
        from .recovery_ledger import region_ledger
        return region_ledger(self.recovery_batches if self.recovery_retry_start is None else self.recovery_batches[:self.recovery_retry_start], self.recovery_cursor,
                             self.recovery_outcomes,
                             [p.value for p in self.groups.get('addition', ())])

    def recovery_progress(self):
        done=self.recovery_batches[:self.recovery_cursor]
        ledger=self.recovery_ledger()
        counts={k:sum(r.status==k for r in ledger) for k in
                ('pending','no_proposal','partial_proposal','covered_proposal')}
        confirmed_ms=sum(b-a for a,b in self.confirmed_windows([]))
        return (f'Đã thử {self.recovery_cursor}/{len(self.recovery_batches)} lượt · '
                f'{sum(len(b) for b in done)} vùng · '
                f'{sum(y-x for b in done for x,y,_ in b)/1000:.1f}s đích. '
                f'{self.recovery_partial} lượt có báo cáo còn thiếu/hoãn. ' + (f'{confirmed_ms/1000:.2f}s có bằng chứng đã thực hiện cân bằng (chưa duyệt). ' if confirmed_ms else '')
                + (f'Thử bổ sung sâu: {max(0,self.recovery_cursor-self.recovery_retry_start)}/{len(self.recovery_batches)-self.recovery_retry_start} lượt. ' if self.recovery_retry_start is not None else '') +
                (f'Dùng lại {sum(b-a for a,b in self.recovery_basis)/1000:.2f}s bằng chứng lịch chung (không xác nhận im lặng). ' if self.recovery_basis else '') +
                f'Chưa thử lượt: {counts["pending"]} vùng; '
                f'chưa có đề xuất: {counts["no_proposal"]}; '
                f'có đề xuất một phần: {counts["partial_proposal"]}; '
                f'đề xuất phủ kín: {counts["covered_proposal"]}. '
                'Đã thử không đồng nghĩa đã nhận dạng hết; đề xuất chưa được xác minh.')

    def recovery_detail(self, limit=40):
        ledger = self.recovery_ledger()
        rows = [r for r in ledger if r.status != 'covered_proposal']
        labels = {'pending':'Chưa thử lượt','no_proposal':'Chưa có đề xuất',
                  'partial_proposal':'Đề xuất phủ một phần'}
        lines = [f'{srt_time(r.start_ms)} → {srt_time(r.end_ms)}: {labels[r.status]}'
                 + (' · lượt báo còn thiếu/hoãn' if r.batch_partial is True else '')
                 + f' · chưa phủ {sum(b-a for a,b in r.uncovered)/1000:.2f}s'
                 for r in rows[:limit]]
        # Previously attempted intervals are still residual review targets.
        basis=self.recovery_basis or ()
        remaining=max(0,limit-len(lines))
        lines.extend(f'{srt_time(a)} → {srt_time(b)}: Đã thử ở phiên khác · vẫn cần nghe đối chiếu'
                     for a,b in basis[:remaining])
        hidden=len(rows)+len(basis)-len(lines)
        if hidden>0:lines.append(f'… còn {hidden} vùng khác trong sổ theo dõi.')
        return '\n'.join(lines)

    def proposals(self):
        return tuple(p for group in self.groups.values() for p in group)

    def alternatives(self):
        return {i:p.view.alternative for i,p in enumerate(self.proposals())
                if p.kind=='addition' and p.view.alternative and not p.value.karaoke
                and p.view.after==p.value.text and (p.view.start_ms,p.view.end_ms)==(p.value.start_ms,p.value.end_ms)
                and p.view.alternative.strip() and p.view.alternative!=p.value.text
                and '\\k' not in p.value.text.lower() and '\\k' not in p.view.alternative.lower()}

    def plan(self, cues, selected, *, locked=(), duration_ms=0, alternatives=()):
        cues=list(cues)
        items=self.proposals(); indices=list(selected)
        if not indices or any(type(i) is not int or not 0<=i<len(items) for i in indices) or len(set(indices))!=len(indices):
            raise ValueError('Chọn ít nhất một đề xuất hợp lệ.')
        choices=list(alternatives); allowed=self.alternatives()
        if any(type(i) is not int for i in choices) or len(set(choices))!=len(choices) or not set(choices)<=set(indices)&allowed.keys():
            raise ValueError('Lựa chọn nội dung thay thế không hợp lệ.')
        groups={k:[] for k in ('addition','content','timing')}
        for i in indices:
            p=items[i]
            # Validate the exact evidence shown to the user, not only row indices.
            if p.kind=='content':
                row,text=p.value
                if (type(row) is not int or not 0<=row<len(cues)
                    or (p.view.start_ms,p.view.end_ms,p.view.before,p.view.after)
                    !=(cues[row].start_ms,cues[row].end_ms,cues[row].text,text)):
                    raise ValueError('Đề xuất nội dung đã lỗi thời hoặc không khớp bảng duyệt.')
            elif p.kind=='timing':
                row=p.value.row
                if (type(row) is not int or not 0<=row<len(cues)
                    or p.view!=replace(timing_views(cues,[p.value])[0],kind='timing')):
                    raise ValueError('Đề xuất timecode đã lỗi thời hoặc không khớp bảng duyệt.')
            elif (p.view.start_ms,p.view.end_ms,p.view.after)!=(p.value.start_ms,p.value.end_ms,p.value.text):
                raise ValueError('Đề xuất bổ sung không khớp bảng duyệt.')
            groups[p.kind].append(replace(p.value,text=allowed[i]) if i in choices else p.value)
        expected=plan_mixed(cues,additions=groups['addition'],content=groups['content'],timing=groups['timing'],locked=locked,duration_ms=duration_ms)
        return groups,expected


def timing_views(cues, proposals):
    return [ReviewRow(min(cues[p.row].start_ms,p.start_ms),max(cues[p.row].end_ms,p.end_ms),
        f'{srt_time(cues[p.row].start_ms)} → {srt_time(cues[p.row].end_ms)}\n{cues[p.row].text}',
        f'{srt_time(p.start_ms)} → {srt_time(p.end_ms)}', 'Kiểm tra timecode') for p in proposals]


def should_recollect(pending, selected, before, after):
    """At most one extra collection, only after full approval and coverage gain.

    No inference from a missing/empty speech map; no retry of declined proposals.
    """
    return (getattr(pending,'auto_recheck_remaining',0)>0
            and pending.recovery_cursor==len(pending.recovery_batches)
            and set(pending.groups)=={'addition','content','timing'}
            and set(selected)==set(range(len(pending.proposals())))
            and bool(selected)
            and before.get('total_ms',0)>0
            and after.get('total_ms')==before.get('total_ms')
            and 0<after.get('missing_ms',0)<before.get('missing_ms',0))
