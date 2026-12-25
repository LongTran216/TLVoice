"""Video recovery controller. Layout, queue and authoritative table stay in MainWindow."""
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QDialog,QDialogButtonBox,QDoubleSpinBox,QFormLayout,QLabel,
                               QMessageBox,QPushButton,QVBoxLayout)
from .config import PROJECT_DIR
from .editor_history import committed_edit
from .video_tools import Cue

class VideoRecoveryMixin:
    def _video_recovery_context(self):
        from .media_integrity import source_signature
        source = str(Path(self.video_source.text().strip()).resolve())
        if not Path(source).is_file() or source != getattr(self,'_video_loaded_path',None): raise ValueError('Mở đúng video nguồn trước.')
        if self._queue_active or self.queue or self.pro_timeline.canvas.locked:
            raise ValueError('Mở khóa Timeline và chờ hàng đợi hoàn tất.')
        if getattr(self, '_alignment_translation_link', None) is not None:
            raise ValueError('Chỉ bổ sung lời thoại trên phụ đề nguyên ngữ trước khi dịch.')
        return source, source_signature(source), self._subtitle_table_state(), self._video_collect_cues()

    def _video_recovery_current(self, source, identity, state):
        return (source==getattr(self,'_video_loaded_path',None) and not self.pro_timeline.canvas.locked and self._video_result_source_matches(source,identity)
                and self._subtitle_table_state()==state and getattr(self,'_alignment_translation_link',None) is None)

    def _video_recognize_at_point(self, position):
        from .dialogue_recovery import point_window, free_ranges
        try:
            source,identity,state,cues=self._video_recovery_context()
            duration=self._video_project_duration()
            if self._recognition_content()=='dialogue':
                from .review_session import occupied_row
                row=occupied_row(cues,position,duration)
                if row is not None:
                    return self._video_recognize_region(point_row=row)
            a,b=point_window(cues,position,duration)
            bounds=next((lo,hi) for lo,hi in free_ranges(cues,duration,200) if lo<=position<hi)
            dialog=QDialog(self); dialog.setWindowTitle('Nhận dạng lời thoại tại điểm Timeline')
            layout=QVBoxLayout(dialog)
            layout.addWidget(QLabel('Nhận dạng âm thanh gốc quanh vị trí đã chọn. Có thể điều chỉnh vùng nghe.'))
            form=QFormLayout(); start=QDoubleSpinBox(); end=QDoubleSpinBox()
            for field,value in ((start,a),(end,b)):
                field.setDecimals(3); field.setRange(bounds[0]/1000,bounds[1]/1000); field.setValue(value/1000); field.setSuffix(' s')
            form.addRow('Bắt đầu',start); form.addRow('Kết thúc',end); layout.addLayout(form)
            listen=QPushButton('Nghe vùng gốc'); listen.clicked.connect(lambda: self._video_listen_interval(source,round(start.value()*1000),round(end.value()*1000)) if end.value()>start.value() else None); layout.addWidget(listen)
            buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
            if dialog.exec()!=QDialog.Accepted: return
            a,b=round(start.value()*1000),round(end.value()*1000)
            if not 200<=b-a<=25000: raise ValueError('Chọn vùng từ 0,2 đến 25 giây.')
            if self._video_recovery_current(source,identity,state):
                if self._recognition_content() != 'dialogue':
                    self._video_run_missing_regions([(a,b)],source,identity,state,cues)
                else:
                    from .point_asr import recognize_point
                    from .chinese_asr import MODELS
                    model=self.video_asr_model.currentData()
                    if model in MODELS: raise ValueError('Chọn model Whisper đã cài ở tác vụ Nhận dạng.')
                    lang=self.video_source_lang.text().strip() or 'auto'
                    def point_scope():
                        return (self._recognition_content(),self.video_asr_model.currentData(),
                                self.video_source_lang.text().strip() or 'auto',self.video_asr_beam.value(),
                                self.video_asr_resume.isChecked())
                    scope=point_scope()
                    self.enqueue(recognize_point,source,a,b,lang,model,self.video_asr_beam.value(),PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None,success=lambda result:self._video_review_missing_regions(result,source,identity,state,cues,request_current=lambda:point_scope()==scope))
        except Exception as exc: QMessageBox.warning(self,'Nhận dạng tại điểm',str(exc))

    def _video_scan_missing_dialogue(self, _checked=False, *, recover=False, completion_run=None, after_scan=None, full=False):
        from .dialogue_recovery import scan_uncovered_audio
        from .speech_workspace import build_speech_map, validated_spans, coverage_rows, speech_map_scope, validated_speech_spans
        from .speech_first import union
        try:
            source,identity,state,cues=self._video_recovery_context()
            self.video_status.setText('Đang quét lời nói toàn nguồn…' if full else 'Đang quét âm thanh chưa có phụ đề…')
            content_type=self._recognition_content()
            music=content_type!='dialogue'
            mixed=getattr(self,'_mixed_subtitle_review',None)
            initial_mixed=(mixed is not None and after_scan is not None and getattr(mixed,'automatic',False) and mixed.recovery_basis is None and not mixed.recovery_batches)
            if full and (music or (mixed is not None and not initial_mixed)):
                raise ValueError('Quét toàn nguồn chỉ hỗ trợ hội thoại ngoài phiên duyệt tập trung.')
            def done(coverage):
                if not self._video_recovery_current(source,identity,state):
                    self.video_status.setText('Nguồn hoặc phụ đề đã đổi; bỏ bản đồ quét cũ.'); return
                if self._recognition_content()!=content_type:
                    self.video_status.setText('Loại nội dung đã đổi; quét lại vùng nghi thiếu.'); return
                stamp=build_speech_map(coverage,source,identity)
                duration=self._video_project_duration()
                if stamp is None or (duration>0 and abs(stamp['duration_ms']-duration)>1000) or (stamp['mode']=='music_gap_scan')!=music:
                    raise ValueError('Bản đồ vùng lời nói không hợp lệ hoặc lệch thời lượng.')
                previous=getattr(self,'_speech_map_stamp',None) or {}
                old=validated_spans(previous,source,self._video_project_duration()) if not full and (previous.get('mode')=='music_gap_scan')==music else ()
                stamp['spans_ms']=union((a,min(b,stamp['duration_ms'])) for a,b in list(old)+stamp['spans_ms'])
                if (not full and not music and speech_map_scope(previous)=='full' and previous.get('duration_ms')==stamp['duration_ms']
                    and validated_speech_spans(previous,source,duration) is not None):
                    stamp['evidence_scope']='full'
                # A regular scan with no excluded cue/evidence already covers
                # the full source; avoid a redundant second scan.
                scanned_all=full or (not music and not cues and not known)
                if scanned_all:
                    from .speech_workspace import full_scan_scope
                    evaluated_scope=full_scan_scope(coverage)
                    if full or stamp['evidence_scope']!='full':stamp['evidence_scope']=evaluated_scope
                    stamp['full_scan_attempted']=True
                elif previous.get('full_scan_attempted') is True and previous.get('duration_ms')==stamp['duration_ms'] and validated_speech_spans(previous,source,duration) is not None:
                    stamp['full_scan_attempted']=True
                self._speech_map_stamp=stamp; self.pro_timeline.set_track_visible(5,True); self._timeline_refresh(); self._video_autosave_session()
                from .speech_workspace import uncovered_ms
                rows=coverage_rows(cues)
                gaps=uncovered_ms(stamp['spans_ms'],rows,minimum=100)
                self.video_status.setText(f'Quét xong · {len(gaps)} vùng nghi thiếu · chọn vùng lời nói hoặc Biên tập → Phục hồi lời thoại → Nhận dạng vùng nghi thiếu.')
                if full:
                    self.video_status.setText('Quét toàn nguồn xong · '+('đủ phạm vi VAD' if stamp['evidence_scope']=='full' else 'còn phần chứng cứ chưa đủ')+f' · {len(gaps)} vùng nghi thiếu')
                    if after_scan is None and completion_run is None and not recover:
                        self._video_offer_completion(source,identity,state)
                        return
                if after_scan is not None:
                    self._subtitle_completion_pending=after_scan
                    return
                if completion_run is not None:
                    self._subtitle_completion_pending=lambda: self._video_auto_completion(completion_run,source,identity,state)
                    return
                if recover:
                    # Leave the worker finalization callback before opening a modal
                    # dialog; a nested Qt event loop can stop the previous thread.
                    self._subtitle_completion_pending=lambda: self._video_prompt_missing_regions(source,identity,state,cues,gaps,content_type)
                    return
                evidence='âm thanh khác 0 (có thể chỉ là nhạc nền)' if music else 'bằng chứng VAD'
                QMessageBox.information(self,'Quét vùng thiếu',f'Phát hiện {len(gaps)} vùng có {evidence} chưa có phụ đề. Đây là ứng viên, không phải lời đã xác minh.')
            previous=getattr(self,'_speech_map_stamp',None) or {}
            known=validated_spans(previous,source,self._video_project_duration()) if not full and (previous.get('mode')=='music_gap_scan')==music else ()
            self.enqueue(scan_uncovered_audio,source,[] if full else cues,PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None,known,identity,content_type=content_type,success=done)
        except Exception as exc: QMessageBox.warning(self,'Quét lời thoại',str(exc))

    def _video_offer_completion(self, source, identity, state):
        content_type=self._recognition_content()
        def offer():
            if not self._queue_active and not self.queue and self._video_recovery_current(source,identity,state) and self._recognition_content()==content_type:
                self._video_subtitle_completion()
        if self._queue_active:
            self._subtitle_completion_pending=offer
        elif not self.queue:
            QTimer.singleShot(0,offer)

    def _video_pipeline_context(self, source, identity, cues):
        from .speech_workspace import validated_speech_spans
        from .completion_pipeline import pipeline_key
        stamp=getattr(self,'_speech_map_stamp',None) or {}
        duration=self._video_project_duration()
        spans=validated_speech_spans(stamp,source,duration) if stamp.get('mode')!='music_gap_scan' else None
        scope=self._video_completion_run_scope(source,identity)
        sensitivity=self.video_asr_sensitivity.currentData()
        locked=self._video_locked_speaker_rows(cues,source) if cues else set()
        return spans,(scope,sensitivity),pipeline_key(scope,cues,spans,duration,sensitivity,locked)

    def _video_start_completion_pipeline(self):
        if getattr(self,'_mixed_subtitle_review',None) is not None:
            self.video_status.setText('Hãy duyệt hoặc hủy phiên thu thập trước khi chạy tự động.'); return
        from .completion_pipeline import CompletionPipeline, restore_pipeline
        from .chinese_asr import MODELS
        try:
            source,identity,state,cues=self._video_recovery_context()
            if self._recognition_content()!='dialogue' or self.video_asr_model.currentData() in MODELS or not self.video_source_lang.text().strip() or self.video_source_lang.text().strip()=='auto':
                raise ValueError('Chọn hội thoại, Whisper và ngôn ngữ nguyên ngữ cụ thể.')
            spans,scope,key=self._video_pipeline_context(source,identity,cues)
            run=restore_pipeline(PROJECT_DIR,key) if self.video_asr_resume.isChecked() else CompletionPipeline()
            from .auto_recovery_ledger import restore_history
            from .recovery_stop import restore_stop
            from .subtitle_completion import completion_status
            gaps=completion_status(spans,cues).get('gaps')
            prior=restore_history(PROJECT_DIR,key,self._video_project_duration()) if self.video_asr_resume.isChecked() else []
            stop=restore_stop(PROJECT_DIR,key) if self.video_asr_resume.isChecked() else None
            has_history=bool(run.completed or prior or stop)
            run.resume_pending(gaps,prior)
            run.reopen_content()
            if has_history and QMessageBox.question(self,'Hoàn thiện tự động','Tiếp tục các công đoạn đã kiểm tra? No: bắt đầu phiên mới và thử lại các vùng đã thử.')!=QMessageBox.Yes:
                from .completion_pipeline import reset_pipeline
                run=reset_pipeline(PROJECT_DIR,key)
            self._video_pipeline_step(run,source,identity,state,scope)
        except Exception as exc: QMessageBox.warning(self,'Hoàn thiện tự động',str(exc))

    def _video_pipeline_step(self, run, source, identity, state, scope):
        from .completion_pipeline import save_pipeline, MAX_CONTENT_BATCHES
        from time import monotonic
        from .subtitle_completion import CompletionRun, completion_status
        from .acoustic_acceptance import gap_triage, timing_snapshot
        from .timing_review_cache import restore_review
        from .subtitle_deep_review import plan_evidence_review as plan_review
        from .subtitle_acceptance import current_evidence
        from .subtitle_evidence_store import restore_evidence
        try:
            if self._queue_active or self.queue or not self._video_recovery_current(source,identity,state) or self._recognition_content()!='dialogue': return
            cues=self._video_collect_cues()
            spans,current_scope,key=self._video_pipeline_context(source,identity,cues)
            if current_scope!=scope: return
            status=completion_status(spans,cues)
            groups=gap_triage(status['gaps'],cues,music=False)
            evidence_key=scope[0][0]
            locked=self._video_locked_speaker_rows(cues,source) if cues else set()
            from .speech_workspace import speech_map_scope
            timing_spans=spans if speech_map_scope(getattr(self,'_speech_map_stamp',None))=='full' else None
            timing_key=timing_snapshot(evidence_key,cues,locked,timing_spans,scope[1],None)
            cached=restore_review(PROJECT_DIR,timing_key,cues,locked,self._video_project_duration()) if self.video_asr_resume.isChecked() else None
            pending=bool(cached and cached[0])
            ledger=restore_evidence(PROJECT_DIR,evidence_key,cues,getattr(self,'_deep_review_ledger',None))
            plan=plan_review(cues,spans,self._video_project_duration(),locked,current_evidence(ledger,evidence_key,cues),getattr(self,'_speech_map_stamp',None) or {},self.video_source_lang.text().strip() or 'auto')
            from .multi_evidence_recognition import full_scan_needed
            if cues and full_scan_needed(getattr(self,'_speech_map_stamp',None),spans) and 'scan' not in run.completed:
                status=dict(status,stage='scan')
            stage=run.next_stage(status,has_cues=bool(cues),edge_only=bool(status['gaps'] and groups and groups.get('edge')==len(status['gaps'])),pending_timing=pending,needs_content=bool(plan['regions']))
            from .recovery_stop import covers_current_gaps
            from .auto_recovery_ledger import restore_history
            history=restore_history(PROJECT_DIR,key,self._video_project_duration()) if self.video_asr_resume.isChecked() else []
            if stage=='recover' and covers_current_gaps(history,status['gaps']):
                run.finish_recovery('previous_attempt', status['gaps'], history)
                run.mark('recover',changed=False)
                stage=run.next_stage(status,has_cues=bool(cues),pending_timing=pending,needs_content=bool(plan['regions']))
                self.video_status.setText('Bỏ lượt phục hồi đã thử; vùng nghi thiếu vẫn cần nghe đối chiếu.')
            if stage=='finish':
                reason={"snapshot_changed":"Dữ liệu đã thay đổi", "invalid_counts":"Số liệu kiểm chứng không hợp lệ", "no_eligible_cues":"Không còn câu đủ điều kiện", "no_progress":"Không có tiến bộ qua lượt kiểm chứng", "batch_limit":"Đã đạt giới hạn nhóm"}.get(getattr(run,"content_stop_reason",""), "")
                if run.recovery_pending: reason = (reason+'. ' if reason else '')+'Còn vùng chưa hoàn tất lượt phục hồi; phiên sau tiếp tục kiểm tra'
                self.video_status.setText(f'Kết thúc phiên có giới hạn · {sum(run.elapsed.values()):.1f} giây gồm thời gian duyệt · {plan["eligible"]} câu chưa tới lượt kiểm chứng. '+(reason+". " if reason else "")+status['message'])
                self._video_offer_completion(source,identity,state); return
            started=monotonic()
            advanced=False
            def advance():
                nonlocal advanced
                # Run only after the worker and modal review have finished.
                if advanced or self._queue_active or self.queue or stage in run.completed: return
                updated=self._subtitle_table_state()
                if not self._video_recovery_current(source,identity,updated): return
                latest=self._video_collect_cues()
                now_spans,now_scope,new_key=self._video_pipeline_context(source,identity,latest)
                if now_scope!=scope: return
                advanced=True
                changed=(updated!=state or new_key!=key)
                elapsed=max(0.0,monotonic()-started)
                if stage=='deep':
                    latest_ledger=restore_evidence(PROJECT_DIR,evidence_key,latest,getattr(self,'_deep_review_ledger',None))
                    latest_locked=self._video_locked_speaker_rows(latest,source)
                    remaining=plan_review(latest,now_spans,self._video_project_duration(),latest_locked,current_evidence(latest_ledger,evidence_key,latest),getattr(self,'_speech_map_stamp',None) or {},self.video_source_lang.text().strip() or 'auto')['eligible']
                    if run.continue_content(plan['eligible'],remaining,changed=changed or now_spans!=spans or latest_locked!=locked,elapsed=elapsed):
                        QTimer.singleShot(0,lambda:self._video_pipeline_step(run,source,identity,updated,scope))
                        return
                    elapsed=run.content_elapsed
                run.mark(stage,changed=changed,elapsed=elapsed)
                if changed and stage in ('timing','retiming','deep') and 'recover' in run.completed:
                    new_history=restore_history(PROJECT_DIR,new_key,self._video_project_duration()) if self.video_asr_resume.isChecked() else []
                    run.finish_recovery('snapshot_changed',completion_status(now_spans,latest).get('gaps'),new_history)
                if self.video_asr_resume.isChecked() and new_key is not None and not save_pipeline(PROJECT_DIR,new_key,run):
                    self.video_status.setText('Không lưu được checkpoint hoàn thiện; dừng để tránh chạy lặp.')
                    return
                QTimer.singleShot(0,lambda:self._video_pipeline_step(run,source,identity,updated,scope))
            self.video_status.setText(f'Hoàn thiện tự động · {stage} · {len(run.completed)} công đoạn đã xử lý')
            if stage in ('scan','recover'):
                recovery=CompletionRun(); recovery.settings=self._video_auto_completion_settings(); recovery.scope=scope[0]
                if stage=='scan':
                    self._video_scan_missing_dialogue(completion_run=recovery,after_scan=lambda: advance() if self._video_recovery_current(source,identity,state) else None,**({'full':True} if cues else {}))
                else:
                    def recovery_finished(reason, gaps, attempted):
                        run.finish_recovery(reason, gaps, attempted)
                        advance()
                    recovery.on_finish=recovery_finished
                    self._video_auto_completion(recovery,source,identity,state)
            elif stage in ('timing','retiming'): self._video_align_existing(on_complete=advance)
            elif stage=='deep':
                self.video_status.setText(f'Kiểm chứng nhóm {run.content_batches+1}/{MAX_CONTENT_BATCHES} · {len(plan["regions"])} câu lượt này · {plan["eligible"]} câu chưa tới lượt.')
                self._video_deep_content_review(on_complete=advance,auto_continue=bool(run.content_batches))
        except Exception as exc: QMessageBox.warning(self,'Hoàn thiện tự động',str(exc))

    def _video_start_auto_completion(self):
        if getattr(self,'_mixed_subtitle_review',None) is not None:
            self.video_status.setText('Hãy duyệt hoặc hủy phiên thu thập trước khi chạy tự động.'); return
        from .subtitle_completion import CompletionRun
        try:
            source,identity,state,cues=self._video_recovery_context()
            if self._recognition_content()!='dialogue': return
            from .chinese_asr import MODELS
            if self.video_asr_model.currentData() in MODELS: raise ValueError('Chọn model Whisper đã cài.')
            from .completion_checkpoint import restore_run
            key=self._video_completion_checkpoint_key(source,identity,cues)
            run=restore_run(PROJECT_DIR,key,self._video_project_duration()) if self.video_asr_resume.isChecked() else None
            if run is not None and run.batches >= run.max_batches:
                # Renew the budget without repeating confirmed windows.
                run=run.renew()
            elif run is not None:
                if QMessageBox.question(self,'Tiếp tục phục hồi',f'Đã duyệt {run.batches} lượt trước. Tiếp tục ngân sách cũ? Chọn No để cấp ngân sách mới, giữ vùng đã thử.')!=QMessageBox.Yes:
                    run=run.renew()
            from .auto_recovery_ledger import restore_history, reset_history
            from .recovery_stop import covers_current_gaps
            from .subtitle_completion import completion_status
            spans,_,ledger_key=self._video_pipeline_context(source,identity,cues)
            prior=restore_history(PROJECT_DIR,ledger_key,self._video_project_duration()) if self.video_asr_resume.isChecked() else []
            if covers_current_gaps(prior+(run.prior_attempted+run.confirmed_attempted if run is not None else []),completion_status(spans,cues).get('gaps')):
                if QMessageBox.question(self,'Các vùng đã thử','Các vùng nghi thiếu đã được thử nhưng chưa xác minh nội dung. Thử lại toàn bộ?')!=QMessageBox.Yes:
                    return
                if not reset_history(PROJECT_DIR,ledger_key):
                    raise OSError('Không thể đặt lại bằng chứng phục hồi. Kiểm tra quyền ghi dữ liệu.')
                run=None
            run=run or CompletionRun()
            run.settings=self._video_auto_completion_settings()
            run.scope=self._video_completion_run_scope(source,identity)
            self._video_auto_completion(run,source,identity,state)
        except Exception as exc: QMessageBox.warning(self,'Phục hồi tự động',str(exc))

    def _video_completion_run_scope(self,source,identity):
        return (self._video_deep_review_key(source,identity,None),self.video_asr_gap_verifier.currentData())

    def _video_completion_checkpoint_key(self,source,identity,cues):
        # One strict key for reviewed, empty and pipeline checkpoints.
        return self._video_pipeline_context(source,identity,cues)[2]

    def _video_auto_completion_settings(self):
        return (self.video_asr_model.currentData(),self.video_source_lang.text().strip(),self.video_asr_beam.value(),self.video_asr_resume.isChecked())

    def _video_auto_completion(self, run, source, identity, state):
        from .speech_workspace import validated_speech_spans
        from .subtitle_completion import completion_status
        try:
            if self._queue_active or self.queue or not self._video_recovery_current(source,identity,state) or self._recognition_content()!='dialogue' or run.settings!=self._video_auto_completion_settings() or (hasattr(run,"scope") and run.scope!=self._video_completion_run_scope(source,identity)):
                self.video_status.setText('Dừng phiên tự động: nguồn, phụ đề, chế độ hoặc hàng đợi đã đổi.'); return
            cues=self._video_collect_cues()
            stamp=getattr(self,'_speech_map_stamp',None) or {}
            spans=validated_speech_spans(stamp,source,self._video_project_duration()) if stamp.get('mode')!='music_gap_scan' else None
            if spans is None:
                if run.batches or getattr(run,'scan_requested',False):
                    self.video_status.setText('Dừng phiên tự động: chưa có bản đồ lời nói hợp lệ.'); return
                run.scan_requested=True
                self._video_scan_missing_dialogue(completion_run=run,**({'full':True} if cues else {}))
                return
            from .auto_recovery_ledger import restore_history
            duration=self._video_project_duration()
            _,_,ledger_key=self._video_pipeline_context(source,identity,cues)
            prior_empty=restore_history(PROJECT_DIR,ledger_key,duration) if self.video_asr_resume.isChecked() else []
            windows,reason=run.plan(spans,cues,duration,prior_empty=prior_empty)
            if not windows:
                status=completion_status(spans,cues)
                reasons={'verify':'Chuyển sang kiểm chứng nội dung/timecode', 'no_progress':'Không giảm vùng thiếu', 'budget':'Đã hết ngân sách phiên', 'attempted':'Không còn vùng chưa thử', 'incomplete':'Có lượt chưa xử lý hết; tiếp tục ở phiên mới hoặc nghe đối chiếu'}
                if getattr(run,'on_finish',None):
                    run.on_finish(reason,status.get('gaps'),run.prior_attempted+run.confirmed_attempted+list(prior_empty)); return
                QMessageBox.information(self,'Kết thúc phiên phục hồi',reasons.get(reason,reason)+' · '+status['message'])
                self._video_offer_completion(source,identity,state)
                return
            self.video_status.setText(f'Phục hồi tự động · lượt {run.batches}/{run.max_batches} · {len(windows)} vùng · {sum(b-a for a,b in windows)/1000:.2f}/{run.max_target_ms/1000:.0f}s đích')
            self._video_run_missing_regions(windows,source,identity,state,cues,packed=True,recovery_mode='balanced',completion_run=run)
        except Exception as exc: QMessageBox.warning(self,'Phục hồi tự động',str(exc))

    def _video_recognize_all_missing(self):
        from .speech_workspace import validated_speech_spans,uncovered_ms,coverage_rows
        try:
            source,identity,state,cues=self._video_recovery_context()
            stamp=getattr(self,'_speech_map_stamp',None) or {}
            content_type=self._recognition_content()
            spans=validated_speech_spans(stamp,source,self._video_project_duration())
            if spans is None or (stamp.get('mode')=='music_gap_scan') != (content_type!='dialogue'):
                # One entry point: discover candidates if evidence is absent or stale.
                self._video_scan_missing_dialogue(recover=True)
                return
            gaps=uncovered_ms(spans,coverage_rows(cues),minimum=100)
            self._video_prompt_missing_regions(source,identity,state,cues,gaps,content_type)
        except Exception as exc: QMessageBox.warning(self,'Nhận dạng vùng thiếu',str(exc))

    def _video_prompt_missing_regions(self, source, identity, state, cues, gaps, content_type):
        try:
            if not self._video_recovery_current(source,identity,state) or self._recognition_content()!=content_type:
                self.video_status.setText('Nguồn, phụ đề hoặc loại nội dung đã đổi; không nhận dạng tiếp.'); return
            if not gaps:
                self._video_offer_completion(source,identity,state); return
            from .recovery_workspace import recovery_rows
            from .recovery_workspace_dialog import RecoveryWorkspaceDialog
            rows=recovery_rows(cues,gaps,self._video_project_duration(),music=content_type!='dialogue')
            if not rows:
                self._video_offer_completion(source,identity,state); return
            dialog=RecoveryWorkspaceDialog(self,rows,lambda a,b:self._video_listen_interval(source,a,b),music=content_type!='dialogue')
            try:
                if dialog.exec()!=QDialog.Accepted: return
                windows,mode=dialog.selection()
                all_selected=dialog.exhaustive() if hasattr(dialog,"exhaustive") else False
            finally:
                dialog.deleteLater()
            if not self._video_recovery_current(source,identity,state) or self._recognition_content()!=content_type:
                self.video_status.setText('Nguồn, phụ đề hoặc loại nội dung đã đổi; không nhận dạng tiếp.'); return
            if windows:
                self._video_run_missing_regions(windows,source,identity,state,cues,packed=True,recovery_mode=mode,**({"all_selected":True} if all_selected else {}))
        except Exception as exc: QMessageBox.warning(self,'Nhận dạng vùng thiếu',str(exc))

    def _video_recognize_speech_gap(self):
        try:
            source,identity,state,cues=self._video_recovery_context()
            stamp=getattr(self,'_speech_map_stamp',None) or {}
            if (stamp.get('mode')=='music_gap_scan') != (self._recognition_content()!='dialogue'):
                raise ValueError('Loại nội dung đã đổi. Quét lại vùng nghi thiếu trước.')
            interval=self._video_context_interval
            if not interval or interval not in self.pro_timeline.canvas.speech_gaps: raise ValueError('Chọn vùng nghi thiếu trên Timeline.')
            from .dialogue_recovery import candidate_windows
            windows=candidate_windows(cues,[interval],self._video_project_duration(),minimum=100)
            self._video_run_missing_regions(windows,source,identity,state,cues,packed=any(b-a<200 for a,b in windows))
        except Exception as exc: QMessageBox.warning(self,'Nhận dạng vùng lời nói',str(exc))

    def _video_run_missing_regions(self, regions, source, identity, state, cues, *, packed=False,recovery_mode=None,completion_run=None,mixed_batch=None,all_selected=False):
        from .dialogue_recovery import recognize_timeline_regions,split_ranges
        from .chinese_asr import MODELS
        model=self.video_asr_model.currentData(); lang=self.video_source_lang.text().strip() or 'auto'
        if model in MODELS: raise ValueError('Chọn model Whisper đã cài ở tác vụ Nhận dạng.')
        content_type=self._recognition_content()
        beam=self.video_asr_beam.value()
        if content_type!='dialogue':
            from .adaptive_asr import policy
            packed=True
            mode=self.video_asr_mode.currentData()
            beam=policy('precise' if mode in ('speech_first','speech_first_speaker','precise') else 'adaptive' if mode=='batch' else mode,model,beam)['beam_size']
        regions=list(split_ranges(regions,minimum=100 if packed else 200))
        if not regions: raise ValueError('Không có vùng đủ thời lượng nhận dạng.')
        def request_scope():
            return (self._recognition_content(), self.video_asr_model.currentData(),
                    self.video_source_lang.text().strip() or 'auto', self.video_asr_beam.value(),
                    self.video_asr_resume.isChecked(),
                    self.video_asr_gap_verifier.currentData() if packed and content_type=='dialogue' else None,
                    self.video_asr_mode.currentData() if content_type!='dialogue' else None,
                    self.video_music_enhance.isChecked() if content_type!='dialogue' else None)
        scope=request_scope()
        from .speech_workspace import validated_speech_spans
        def map_scope():
            stamp=getattr(self,"_speech_map_stamp",None) or {}
            return (stamp.get("mode"),stamp.get("evidence_scope"),validated_speech_spans(stamp,source,self._video_project_duration()))
        speech_scope=map_scope()
        def still_current(): return request_scope()==scope and map_scope()==speech_scope
        def done(result):
            def review():
                if not still_current():
                    self.video_status.setText('Cấu hình nhận dạng đã đổi; bỏ kết quả phục hồi.'); return
                if completion_run is not None and (self._queue_active or self.queue or completion_run.settings!=self._video_auto_completion_settings() or (hasattr(completion_run,"scope") and completion_run.scope!=self._video_completion_run_scope(source,identity))):
                    self.video_status.setText('Dừng phiên tự động: hàng đợi hoặc cấu hình đã đổi.'); return
                self._video_review_missing_regions(result,source,identity,state,cues,completion_run=completion_run,request_current=still_current,mixed_batch=mixed_batch)
            if completion_run is not None or all_selected:
                self._subtitle_completion_pending=review
            else: review()
        resume_key=None
        if (recovery_mode=='balanced' and content_type=='dialogue' and lang!='auto'
            and self.video_asr_resume.isChecked() and (completion_run is not None or mixed_batch is not None)):
            # The complete project/model/cue/map scope is required; manual
            # retry never consumes this stage-scheduling receipt.
            _,_,resume_key=self._video_pipeline_context(source,identity,cues)
        self.enqueue(recognize_timeline_regions,source,regions,lang,model,beam,PROJECT_DIR/'asr_checkpoints' if self.video_asr_resume.isChecked() else None,
                     packed=packed, deep=packed and recovery_mode is None, recovery_mode=recovery_mode, verifier=self.video_asr_gap_verifier.currentData() if packed and content_type=="dialogue" else "none", content_type=content_type,music_enhance=self.video_music_enhance.isChecked() if content_type!="dialogue" else False, success=done,**({"resume_key":resume_key} if resume_key is not None else {}),**({"all_selected":True} if all_selected else {}))

    def _video_review_missing_regions(self, results, source, identity, state, cues, *, completion_run=None, request_current=None,mixed_batch=None):
        if mixed_batch is not None and (getattr(self,'_mixed_subtitle_review',None) is not mixed_batch[0] or mixed_batch[0].recovery_active!=mixed_batch[1]): return
        if not self._video_recovery_current(source,identity,state):
            self.video_status.setText('Nguồn hoặc phụ đề đã đổi; không áp dụng kết quả.'); return
        if request_current is not None and not request_current():
            self.video_status.setText('Cấu hình nhận dạng đã đổi; không áp dụng kết quả phục hồi.'); return
        report=getattr(results,'independent_report',{})
        extra=(f'\n{report.get("engine","")}: {report.get("checked",0)} vùng kiểm tra mới · {report.get("reused",0)} vùng dùng lại · {report.get("deferred",0)} vùng hoãn. {report.get("warning","")}' if report else '')
        if report and "remaining" in report: extra+=f' Còn {report["remaining"]} vùng sau đối chứng · {report.get("short_remaining",0)} vùng dưới 200 ms.'
        point_report=getattr(results,'point_report',{})
        if point_report:
            route='Trích đúng vùng' if point_report['decode']=='seek' else 'Giải mã dự phòng toàn nguồn'
            extra+=f"\n{route} · {point_report['pcm_seconds']:.2f}s PCM · {point_report['calls']} lượt ASR · {point_report['elapsed_seconds']:.2f}s."
            if point_report.get('cache_hits'): extra+=f" {point_report['cache_hits']} lượt ASR dùng lại từ checkpoint."
            if point_report.get('recovered'): extra+=f" {point_report['recovered']} câu từ lượt thử bổ sung, cần nghe đối chiếu."
            if point_report.get('vad_warning'): extra+=' Không kiểm tra được vùng lời nói còn thiếu.'
        total_budget=getattr(results,"recovery_budget_report",{})
        memo=getattr(results,'model_inference_report',{})
        if total_budget:
            extra+=f'\nTổng ngân sách: {total_budget["calls"]}/{total_budget["call_limit"]} lượt tính ngân sách · {total_budget["audio_seconds"]:.1f}/{total_budget["audio_limit"]:.0f}s âm thanh.'
        if memo:
            extra+=f'\nWhisper thực: {memo["actual_calls"]} lượt · {memo["actual_audio_seconds"]:.1f}s âm thanh. Dùng lại {memo["exact_replays"]} lượt đầu vào giống hệt ({memo["avoided_audio_seconds"]:.1f}s). Không tính là bằng chứng độc lập.'
        resume_report=getattr(results,'context_resume_report',{})
        if resume_report.get('resumed'):
            extra+=f'\nTiếp tục ngữ cảnh thật: bỏ lặp lượt cụm đã thực hiện trên {resume_report["resumed"]} vùng / {resume_report["resumed_ms"]/1000:.2f}s đích.'
        if resume_report.get('deferred'):
            extra+=f' Còn {resume_report["deferred"]} vùng chờ ngữ cảnh thật.'
        if resume_report and not resume_report.get('saved'):
            extra+=' Không lưu được lịch tiếp tục ngữ cảnh; có thể phải chạy lại lượt cụm.'
        packed_report=getattr(results,"packed_report",{})
        if packed_report:
            extra+=f'\nTheo cụm: {packed_report["calls"]} lượt suy luận mới · {packed_report["elapsed_seconds"]:.1f}s · {packed_report["remaining"]} vùng còn nghi thiếu.'
        if packed_report.get("ranked_packs"):
            extra+=f' Ưu tiên âm học: {packed_report["ranked_packs"]} cụm.'
        if packed_report.get("alternate_preparation_skipped"):
            extra+=f' Bỏ tiền xử lý {packed_report["alternate_preparation_skipped"]} lượt thử vượt ngân sách.'
        if packed_report.get("budget_split_packs"):
            extra+=f' Chia {packed_report["budget_split_packs"]} cụm để tận dụng ngân sách còn lại.'
        if packed_report.get("deferred"):
            extra+=f' Hoãn {packed_report["deferred"]} vùng theo ngân sách lượt cụm; không kết luận là khoảng lặng.'
        deep_report=getattr(results,"deep_report",{})
        if deep_report:
            extra+=f'\nPhục hồi bổ sung: {deep_report.get("checked",0)} vùng mới · {deep_report.get("reused",0)} vùng dùng lại · {deep_report.get("deferred",0)} vùng hoãn lượt chính.'
            if "calls" in deep_report: extra+=f' · {deep_report["calls"]} lượt suy luận mới · {deep_report.get("elapsed_seconds",0):.1f}s.'
            if deep_report.get("single_context_hits"):
                extra+=f' Dùng lại {deep_report["single_context_hits"]} vùng đơn khi nhóm thay đổi ({deep_report.get("single_context_saved_ms",0)/1000:.1f}s vùng đích).'
            if deep_report.get("budget_split_groups"):
                extra+=f' Chia {deep_report["budget_split_groups"]} nhóm ngữ cảnh theo ngân sách.'
            if deep_report.get("raw_retry_calls") or deep_report.get("raw_retry_hits"):
                extra+=f' Đối chứng PCM gốc: {deep_report.get("raw_retry_calls",0)} lượt mới · {deep_report.get("raw_retry_hits",0)} cache · {deep_report.get("raw_retry_recovered",0)} vùng có đề xuất.'
            if deep_report.get("raw_cache_fallback_hits"):
                extra+=f' Dùng bằng chứng PCM gốc đã lưu khi lượt chính bị hoãn: {deep_report["raw_cache_fallback_hits"]} ngữ cảnh · {deep_report.get("raw_cache_fallback_recovered",0)} vùng có đề xuất; không suy luận mới.'
            if "coverage_gain_ms" in deep_report:
                extra+=f'\nĐộ phủ đề xuất: +{deep_report["primary_coverage_gain_ms"]/1000:.2f}s lượt chính, +{deep_report["raw_coverage_gain_ms"]/1000:.2f}s lượt gốc; còn {deep_report["final_uncovered_ms"]/1000:.2f}s trong vùng đích. Chưa xác nhận nội dung đúng.'
            content_audit=deep_report.get("content_overlap_audit") or {}
            if content_audit.get("count"):
                extra+=f'\nCảnh báo {content_audit["count"]} xung đột nội dung chồng lấn trong chứng cứ; cần nghe đối chiếu, kể cả khi đủ vùng phủ.'
            verification=deep_report.get("conflict_verification") or {}
            if verification.get("calls") or verification.get("deferred") or verification.get("cache_hits"):
                extra+=f'\nĐối chứng xung đột: {verification.get("calls",0)} lượt mới · {verification.get("cache_hits",0)} lượt tái sử dụng · {verification.get("deferred",0)} vùng hoãn. Chỉ hỗ trợ duyệt, không tự thay phụ đề.'
                actions_review=verification.get("review_actions") or {}
                if actions_review:
                    review_labels={"review_alternative_exact":"duyệt câu thay thế cùng mốc", "review_alternative_shifted":"duyệt câu thay thế lệch mốc", "review_kept_supported":"duyệt câu đang giữ có hỗ trợ", "listen_compare":"nghe đối chiếu"}
                    extra+='\nƯu tiên duyệt: '+ '; '.join(f'{review_labels.get(k,k)}: {v}' for k,v in sorted(actions_review.items()))+'.'
                proposals=verification.get("replacement_proposals") or []
                if proposals:
                    extra+=f'\nCó {len(proposals)} đề xuất thay nội dung cùng timecode (cần duyệt):'
                    for proposal in proposals[:3]:
                        extra+=f'\n{proposal["start_ms"]/1000:.3f}–{proposal["end_ms"]/1000:.3f}s: {proposal["expected_text"][:120]} → {proposal["replacement_text"][:120]}'
                for item in verification.get("examples",[])[:1]:
                    label={"supports_kept":"ủng hộ câu đang giữ", "supports_alternative":"ủng hộ giả thuyết khác", "inconclusive":"chưa đủ căn cứ", "decode_error":"đối chứng lỗi"}.get(item.get("status"),"chưa xác định")
                    extra+=f'\n{item["start_ms"]/1000:.3f}–{item["end_ms"]/1000:.3f}s: {label}.'
            residual_state=deep_report.get("residual_state") or {}
            totals=residual_state.get("duration_by_reason_set_ms",{})
            if totals:
                labels_state={"pcm_zero":"PCM bằng 0", "decode_observed":"đã suy luận", "cache_observed":"đã tra cứu cache", "primary_budget_deferred":"hoãn lượt chính", "raw_budget_deferred":"hoãn đối chứng", "raw_equivalent":"đầu vào tương đương", "raw_below_minimum":"dưới ngưỡng đối chứng", "unclassified":"chưa phân loại"}
                extra+='\nTrạng thái phần còn thiếu: '+ '; '.join(' + '.join(labels_state.get(x,x) for x in k.split(' + '))+f': {v/1000:.3f}s' for k,v in sorted(totals.items()))+'. Không xác nhận im lặng hay nội dung đúng.'
            if deep_report.get("residual_execution_cached_gain_ms"):
                extra+=f'\nTận dụng chứng cứ khi thiếu ngân sách: {deep_report["residual_execution_cached_gain_ms"]/1000:.3f}s vùng phủ · {deep_report.get("residual_execution_replans",0)} lần lập lịch lại; không tăng ngân sách.'
            plan=deep_report.get("residual_plan") or {}
            actions=plan.get("duration_by_action_ms",{})
            if actions:
                action_labels={"inspect_source":"kiểm tra nguồn PCM", "review_boundary":"duyệt biên ngắn", "resume_primary":"tiếp tục lượt chính khi cấp ngân sách", "different_strategy":"đổi phương pháp, không lặp đầu vào", "resume_raw":"tiếp tục đối chứng khi cấp ngân sách", "review_alternative":"duyệt hoặc thử phương pháp khác", "inspect_unclassified":"kiểm tra vùng chưa phân loại"}
                extra+='\nĐề xuất bước tiếp theo: '+ '; '.join(f'{action_labels.get(k,k)}: {v/1000:.3f}s' for k,v in sorted(actions.items()))+'. Chưa tự cấp thêm ngân sách.'
            outcomes=deep_report.get("strategy_outcomes") or {}
            if outcomes:
                labels={"primary_cache":"cache chính","raw_cache":"cache gốc","singleton_cache":"cache đơn","legacy_cache":"cache cũ","raw_decode":"PCM gốc"}
                extra+='\nHiệu quả phương pháp (độ phủ đề xuất, không phải độ chính xác): '+ '; '.join(f'{labels.get(k,k)}: +{v["coverage_gain_ms"]/1000:.2f}s, {v["decode_calls"]} lượt mới, {v["no_gain_groups"]}/{v["groups"]} nhóm không tăng độ phủ' for k,v in sorted(outcomes.items()))+'.'
            if deep_report.get("raw_short_after_cache"):
                extra+=f' {deep_report["raw_short_after_cache"]} khoảng còn dưới 200ms sau đối chứng; không cấp lượt ASR mới.'
            if deep_report.get("raw_ranked"):
                extra+=f' Xếp hạng âm học {deep_report["raw_ranked_groups"]} nhóm đối chứng gốc.'
            if deep_report.get("adaptive_raw_reorders"):
                extra+=f' Điều phối thích ứng: đổi ưu tiên {deep_report["adaptive_raw_reorders"]} lượt đối chứng theo độ phủ quan sát và lịch sử đã duyệt cùng nguồn.'
            if deep_report.get("raw_retry_partial"):
                extra+=f' {deep_report["raw_retry_partial"]} khoảng thiếu một phần được xét đối chứng biên (từ 200ms).'
            if deep_report.get("raw_retry_resolved_before_decode"):
                extra+=f' Bỏ qua {deep_report["raw_retry_resolved_before_decode"]} khoảng đã được lấp trước khi suy luận.'
            if deep_report.get("raw_retry_silent"):
                extra+=f' Không chạy lại {deep_report["raw_retry_silent"]} vùng PCM bằng 0 ({deep_report.get("raw_retry_silent_ms",0)/1000:.2f}s); vẫn giữ trong thống kê vùng còn lại.'
            if deep_report.get("raw_retry_deferred"):
                extra+=f' {deep_report["raw_retry_deferred"]} vùng đối chứng gốc bị hoãn theo ngân sách.'
            if deep_report.get("alternate_deferred"): extra+=f' {deep_report["alternate_deferred"]} vùng lọc bổ sung bị hoãn.'
            if "remaining" in deep_report: extra+=f' Còn {deep_report["remaining"]} vùng sau lượt Whisper (trước đối chứng độc lập).'
        padding=getattr(results,'timing_padding_report',{}) or {}
        if padding.get('adjusted'):
            extra+=f"\nTimecode: {padding['adjusted']} đề xuất đã bỏ {padding['trimmed_ms']/1000:.3f}s đệm PCM bằng 0 ở mép. Giữ nguyên nội dung và mẫu khác 0."
        rescue=getattr(results,'acoustic_rescue_report',{}) or {}
        if rescue.get('calls') or rescue.get('targets'):
            extra+=f"\nCứu lời âm học: {rescue.get('calls',0)} lượt · {rescue.get('proposals',0)} đề xuất đồng thuận · {rescue.get('deferred',0)} vùng hoãn. Chưa xác nhận lời thoại đúng hoặc vùng không có lời."
        coherent=rescue.get('coherent_views',0)+report.get('coherent_views',0)
        if coherent:extra+=f'\nKhử nền tuần hoàn: {coherent} lượt suy luận trên view đối chứng đã kiểm tra pha hai phía.'
        rejected=sum(r.get('pcm_zero_candidates_rejected',0) for r in (packed_report,deep_report,report))
        if rejected:
            extra+=f'\nLoại {rejected} lần đề xuất nằm hoàn toàn trên PCM bằng 0, giữ vùng để nghe kiểm tra.'
            positions=sorted({tuple(p) for r in (packed_report,deep_report,report) for p in r.get('pcm_zero_candidate_windows',[])})
            if positions: extra+=' Vị trí (giây): '+', '.join(f'{a/1000:.2f}–{b/1000:.2f}' for a,b in positions[:5])+'.'
        loop_count=sum(r.get('loop_candidates_deferred',0) for r in (packed_report,deep_report,report))
        if loop_count:
            extra+=f'\nTạm giữ {loop_count} lần đề xuất có vòng lặp nhận dạng kéo dài; vùng chưa xác nhận, không tự chèn phụ đề.'
        if report.get('untrusted_candidates'):
            extra+=f'\n{report["untrusted_candidates"]} đề xuất engine độc lập thiếu bằng chứng hợp lệ; giữ để kiểm chứng.'
        # Verification alternatives refer to pending recovery cues, not the accepted table.
        # Keep the normal insertion/transaction review as the final commit boundary.
        proposals=(deep_report.get('conflict_verification') or {}).get('replacement_proposals') or []
        inline_alternatives = {}
        if proposals and results:
            from .conflict_review_apply import eligible_proposals
            inline_alternatives={i:new for i,old,new in eligible_proposals(results,proposals)}
        from .dialogue_recovery import adjacent_repeat_candidates
        repeats=adjacent_repeat_candidates(cues,results)
        if repeats: extra+=f'\n{len(repeats)} câu trùng nguyên văn sát phụ đề cũ: có thể lệch mốc hoặc lời lặp thật; nghe trước khi chọn.'
        if report.get("silent"): extra+=f' {report["silent"]} vùng PCM bằng 0, không nhận dạng.'
        approximate=set(report.get('approximate',[]))
        refined=set(report.get('refined',[]))
        bulk=getattr(results,'bulk_review_report',{})
        if bulk:
            extra+=f'\nChuẩn bị PCM: {bulk["decode_seconds"]:.1f}s · Tổng xử lý: {bulk["elapsed_seconds"]:.1f}s.'
            if bulk.get('context_only_retry'): extra+=' Ưu tiên phục hồi bằng ngữ cảnh thật thay vì lặp lượt cụm.'
        selection=getattr(results,'selection_report',{})
        if selection:
            extra+=f'\n{selection["batches"]} nhóm · {selection["scheduled"]}/{selection.get("input_regions",selection["scheduled"])} vùng đưa vào xử lý · còn {selection["remaining"]} khoảng ({selection["remaining_ms"]/1000:.2f}s) chưa có đề xuất. Không xem là im lặng.'
            if selection.get('outside_pcm'): extra+=f' {selection["outside_pcm"]} vùng ngoài PCM.'
        point_uncertain=set(point_report.get('review_keys',[])) | set(bulk.get('review_keys',[]))
        from .recovery_stop import report_incomplete,completed_attempt
        proof=getattr(results,'recovery_attempt_windows',None)
        if proof is not None:
            extra+=f'\nĐã xác nhận thực hiện {len(proof)} vùng / {sum(b-a for a,b in proof)/1000:.2f}s đích; vùng còn hoãn không ghi là đã thử.'
        partial=bool(selection.get("remaining") or selection.get("outside_pcm")) or bool(rejected) or not bool(results) or any(report_incomplete(rep) or bool(rep.get('remaining')) for rep in (report,packed_report,deep_report))
        def remember_stop(reason):
            if completion_run is None or not self.video_asr_resume.isChecked(): return
            if request_current is not None and not request_current(): return
            if not self._video_recovery_current(source,identity,state): return
            from .recovery_stop import save_stop, covers_current_gaps
            from .subtitle_completion import completion_status
            spans,_,stop_key=self._video_pipeline_context(source,identity,cues)
            if covers_current_gaps(completion_run.last_windows, completion_status(spans,cues).get("gaps")):
                save_stop(PROJECT_DIR,stop_key,results,reason)
        if not results:
            if completion_run is not None and (request_current is None or request_current()):
                completion_run.record_result(results)
            if (completion_run is not None and self.video_asr_resume.isChecked()
                    and (request_current is None or request_current())):
                from .auto_recovery_ledger import record_empty
                _,_,ledger_key=self._video_pipeline_context(source,identity,cues)
                saved=record_empty(PROJECT_DIR,ledger_key,self._video_project_duration(),completion_run.last_windows,results)
                from .recovery_attempt_evidence import validated_attempt_windows
                if ledger_key is not None and validated_attempt_windows(results,completion_run.last_windows) and not saved:
                    self.video_status.setText('Không lưu được lượt phục hồi; dừng để tránh chạy lặp.')
                    return
            remember_stop('empty')
            if completion_run is None and getattr(self,'_mixed_subtitle_review',None) is not None:
                if request_current is not None and not request_current(): return
                if self._video_stage_mixed('addition',[],[],source,identity,state,cues,mixed_batch=mixed_batch,partial=partial,complete=completed_attempt(results),**({'attempt_windows':proof} if proof is not None else {})): return
            if completion_run is not None:
                self.video_status.setText('Không có câu mới trong lượt này; xét vùng chưa thử theo ngân sách còn lại.')
                QTimer.singleShot(0,lambda: self._video_auto_completion(completion_run,source,identity,state))
            else:
                QMessageBox.information(self,'Nhận dạng lời thoại','Không tìm được câu hợp lệ. Giữ nguyên phụ đề; thử chọn vùng rộng hơn hoặc model chính xác hơn.'+extra)
            return
        from .recovery_workspace import boundary_review_indices
        from .subtitle_completion import selection_indices
        from .review_workspace import ReviewRow
        from .review_workspace_dialog import SubtitleReviewWorkspace
        boundary=boundary_review_indices(cues,results)
        uncertain=approximate | refined | point_uncertain
        safe=selection_indices(results,repeats|boundary,uncertain,'safe')
        from .recognition_evidence_audit import review_hints, overlap_hints
        overlap=overlap_hints(results)
        lang_field=getattr(self,'video_source_lang',None)
        lang=lang_field.text().strip() if lang_field is not None else 'auto'
        rows=[]
        for i,c in enumerate(results):
            key=(c.start_ms,c.end_ms,c.text)
            tags=[]
            if key in refined: tags.append('Mốc thu hẹp')
            elif key in approximate: tags.append('Mốc vùng')
            if key in point_uncertain: tags.append('[Lượt bổ sung · cần nghe]')
            if i in repeats: tags.append('Nghi trùng sát rìa')
            if i in boundary: tags.append('Sát biên')
            if i not in safe and not tags: tags.append('Cần nghe')
            if i in overlap: tags.append('Chồng timecode với đề xuất khác · cần nghe')
            tags.extend(review_hints(c.text,c.start_ms,c.end_ms,lang))
            if i in inline_alternatives: tags.append('Nhóm xung đột · có câu thay thế cần nghe')
            rows.append(ReviewRow(c.start_ms,c.end_ms,'—',c.text,' · '.join(tags),alternative=inline_alternatives.get(i,'')))
        if getattr(self,'_mixed_subtitle_review',None) is not None and completion_run is None:
            if request_current is not None and not request_current():
                self.video_status.setText('Cấu hình nhận dạng đã đổi; bỏ đề xuất.'); return
            additions=[Cue(c.start_ms,c.end_ms,c.text,self.video_x.value(),self.video_y.value()) for c in results]
            if self._video_stage_mixed('addition',additions,rows,source,identity,state,cues,mixed_batch=mixed_batch,partial=partial,complete=completed_attempt(results),**({'attempt_windows':proof} if proof is not None else {})): return
        self.video_player.pause()
        dialog=SubtitleReviewWorkspace(self,source,rows,title='Duyệt lời thoại phục hồi',apply_label='Bổ sung',report=extra,alternatives=inline_alternatives)
        try:
            if dialog.exec()!=QDialog.Accepted: return
            from .conflict_review_apply import resolve_insertions
            approved=resolve_insertions(results,proposals,dialog.selected(),dialog.selected_alternatives())
        finally: dialog.deleteLater()
        if request_current is not None and not request_current():
            self.video_status.setText('Cấu hình nhận dạng đã đổi; không áp dụng kết quả phục hồi.'); return
        if completion_run is not None and (self._queue_active or self.queue or self._recognition_content()!='dialogue' or completion_run.settings!=self._video_auto_completion_settings() or (hasattr(completion_run,"scope") and completion_run.scope!=self._video_completion_run_scope(source,identity))):
            self.video_status.setText('Dừng phiên tự động: cấu hình hoặc hàng đợi đã đổi.'); return
        # A modal review can run another event loop. Never checkpoint or continue
        # on a document changed while the review was on screen.
        if not self._video_recovery_current(source,identity,state):
            self.video_status.setText('Nguồn hoặc phụ đề đã đổi; không áp dụng kết quả.'); return
        applied=self._video_apply_missing_regions(approved,source,identity,state,cues)
        if approved and applied is not True:
            self.video_status.setText('Chưa áp dụng được đề xuất; giữ vùng để kiểm tra lại.'); return
        updated=self._subtitle_table_state()
        if updated!=state and deep_report.get('verified_strategy_candidates') and self.video_asr_resume.isChecked():
            from .verified_strategy_memory import save_reviewed
            save_reviewed(PROJECT_DIR/'asr_checkpoints',deep_report,approved,self._video_collect_cues())
        if completion_run is not None:
            # Only proposals actually present after the transaction count as
            # resolved. Unselected, locked or failed insertions stay pending.
            present={(c.start_ms,c.end_ms,c.text) for c in self._video_collect_cues()}
            approved_keys={(c.start_ms,c.end_ms,c.text) for c in approved}
            unresolved=[c for c in results if (c.start_ms,c.end_ms,c.text) not in present
                        or (c.start_ms,c.end_ms,c.text) not in approved_keys]
            completion_run.record_result(results,unresolved=unresolved)
            if self.video_asr_resume.isChecked():
                from .auto_recovery_ledger import record_confirmed
                new_key=self._video_completion_checkpoint_key(source,identity,self._video_collect_cues())
                if completion_run.prior_attempted or completion_run.confirmed_attempted:
                    if new_key is not None and not record_confirmed(PROJECT_DIR,new_key,self._video_project_duration(),completion_run):
                        self.video_status.setText('Không lưu được bằng chứng phục hồi; dừng để tránh chạy lặp.')
                        return
        if updated!=state:
            if completion_run is not None:
                from .completion_checkpoint import save_reviewed_batch
                key=self._video_completion_checkpoint_key(source,identity,self._video_collect_cues())
                if self.video_asr_resume.isChecked(): save_reviewed_batch(PROJECT_DIR,key,completion_run)
                QTimer.singleShot(0,lambda: self._video_auto_completion(completion_run,source,identity,updated))
            else: self._video_offer_completion(source,identity,updated)
        elif completion_run is not None:
            # A rejected proposal or failed edit is not negative acoustic evidence.
            QTimer.singleShot(0,lambda: self._video_auto_completion(completion_run,source,identity,state))

    @committed_edit
    def _video_apply_missing_regions(self, approved, source, identity, state, cues):
        from .dialogue_recovery import plan_insertions
        if not approved or not self._video_recovery_current(source,identity,state): return
        locked=self._video_locked_speaker_rows(cues,source)
        remove,insert=plan_insertions(cues,approved,locked,self._video_project_duration())
        if not insert:
            self.video_status.setText('Không thêm câu nào: vùng trùng phụ đề hoặc đã khóa.'); return
        from .subtitle_transaction import subtitle_transaction
        try:
            with subtitle_transaction(self):
                for row in sorted(remove,reverse=True): self.video_cues.removeRow(row)
                for cue in insert: self._video_append_cue(Cue(cue.start_ms,cue.end_ms,cue.text,self.video_x.value(),self.video_y.value()),refresh_voices=False)
                self._video_sort_cues(selected_row=self.video_cues.rowCount()-1)
                self._timeline_refresh(); self._video_autosave_session()
        except Exception as exc:
            QMessageBox.warning(self,'Phục hồi lời thoại',str(exc)); return
        from .speech_workspace import validated_spans, uncovered_ms, coverage_rows
        spans=validated_spans(getattr(self,'_speech_map_stamp',None),source,self._video_project_duration())
        current=self._video_collect_cues()
        remaining=uncovered_ms(spans,coverage_rows(current),minimum=100)
        self.video_status.setText(f'Đã bổ sung {len(insert)} câu · còn {len(remaining)} vùng nghi thiếu · có thể hoàn tác.')
        return True
