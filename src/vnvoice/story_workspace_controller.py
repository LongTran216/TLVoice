"""Story workspace controller mixin.

MainWindow retains page construction and shared queue/player ownership. This
module owns story event handling without importing MainWindow or creating a
second queue. Widget attributes retain their existing names.
"""
import logging
from contextlib import closing
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (QAbstractItemView,QComboBox,QDialog,QFileDialog,
    QInputDialog,QLabel,QListWidget,QListWidgetItem,QMessageBox,QPushButton,
    QSizePolicy,QTableWidgetItem,QVBoxLayout)
from .db import list_voices
from .character_director import (story_evidence,confirmed_assignments,story_review_indices,
    read_story_source,restore_story_project,infer_delivery,project_db,save_chapter,
    load_bindings,to_turns,add_character,list_characters,rename_character,delete_character,
    save_alias,apply_aliases)
from .studio_sessions import render_session
from .story_workspace_state import validate_partition, review_counts


class StoryWorkspaceMixin:
    def _director_source_changed(self, *_):
        self._director_gate.invalidate()
        if self._director_source is not None:
            self._director_dirty=True
            self.director_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
            self.director_review_summary.setText('Nguồn hoặc mã chương đã thay đổi. Hãy phân tích lại trước khi lưu/xuất.')

    def _director_context(self):
        return self.director_project.text().strip(), self.director_chapter.text().strip() or 'Chuong_001'

    def _director_submit(self, fn, *args, status, success, **kwargs):
        # The shared queue owns execution; the ticket owns result admission.
        gate=self._director_gate
        if self._queue_active or self.queue or gate.active is not None:
            QMessageBox.information(self,'Đang bận','Hãy hoàn tất tác vụ đang chạy trước.');return
        ticket=gate.begin(self._director_context())
        self._director_panel.setEnabled(False)
        self.director_status.setText(status)
        def done(result):
            try:
                gate.require(ticket,self._director_context())
                success(result)
            except Exception as exc:
                self.director_status.setText('Tác vụ chưa hoàn thành: '+str(exc))
                raise
            finally:
                if gate.release(ticket):self._director_panel.setEnabled(True)
        def failed(message):
            if gate.release(ticket):
                self._director_panel.setEnabled(True)
                self.director_status.setText('Tác vụ chưa hoàn thành: '+str(message))
        try:
            self.enqueue(fn,*args,cancel=self.cancel_event,success=done,on_error=failed,**kwargs)
        except Exception as exc:
            failed(exc)
            QMessageBox.warning(self,'Không thể khởi động tác vụ',str(exc))

    def _director_publish(self,source,context,segments,*,replace_text=False,reset_page=True):
        validate_partition(source,segments)
        if context!=self._director_context():raise ValueError('Mã chương hoặc dự án không khớp kết quả')
        if replace_text:self.director_text.setPlainText(source)
        elif source!=self.director_text.toPlainText():raise ValueError('Nguồn không khớp kết quả')
        self._director_segments=segments
        self._director_source=source;self._director_context_key=context;self._director_dirty=False
        if reset_page:
            previous=self.director_page.blockSignals(True)
            try:self.director_page.setValue(1)
            finally:self.director_page.blockSignals(previous)
        self._director_refresh()

    def _director_open(self):
        path,_=QFileDialog.getOpenFileName(self,'Mở chương truyện','','Truyện (*.txt *.md *.docx *.epub)')
        if not path:return
        def done(content):
            self.director_file.setText(path)
            self.director_text.setPlainText(content)
            self.director_status.setText(f'Đã đọc {len(content):,} ký tự. Hãy phân tích một chương hoặc chia chương ở tab Tài liệu.')
        self._director_submit(read_story_source,path,status='Đang đọc tài liệu trong nền…',success=done)

    def _director_analyze(self):
        text=self.director_text.toPlainText()
        if not text.strip():QMessageBox.warning(self,'Thiếu nội dung','Nhập một chương truyện trước.');return
        project,chapter=self._director_context()
        if not project:QMessageBox.warning(self,'Thiếu dự án','Chọn đường dẫn dự án SQLite.');return
        confirmed=confirmed_assignments(self._director_segments) if self._director_source==text and self._director_context_key==(project,chapter) else []
        from .story_narrative_v2 import analyze_offline_project
        def done(result):
            segments,stats=result
            self._director_publish(text,(project,chapter),segments)
            self.director_status.setText(f"Offline · {stats['outcome_label']} · {stats['needs_review_targets']} câu cần duyệt · {stats['unresolved_targets']} câu chưa rõ vai.")
        self._director_submit(analyze_offline_project,text,project,chapter_id=chapter,confirmed=confirmed,
            status='Đang phân tích offline · có thể dừng bằng nút Dừng tác vụ.',
            progress=lambda a,b,c:self.progress_signal.emit(a,b,c),success=done)

    def _director_understand(self):
        from .story_narrative_v2 import analyze_project
        from .story_ai_checkpoint import checkpoint_path
        from .story_ai_presets import review_summary
        text=self.director_text.toPlainText()
        if not text.strip():QMessageBox.warning(self,'Thiếu nội dung','Nhập một chương truyện trước.');return
        project,chapter=self._director_context()
        if not project:QMessageBox.warning(self,'Thiếu dự án','Chọn đường dẫn dự án SQLite.');return
        confirmed=confirmed_assignments(self._director_segments) if self._director_source==text and self._director_context_key==(project,chapter) else []
        def done(result):
            segments,stats=result
            self._director_publish(text,(project,chapter),segments)
            message='Engine 2.13 · '+review_summary(stats)
            if stats.get('disputed_prior_roles'):message+=f" · {stats['disputed_prior_roles']} vai cũ có hai kết luận AI mâu thuẫn, cần duyệt lại."
            if stats.get('failed'):message+=' · Giữ kết quả offline/đã xử lý. '+stats.get('message','')
            if stats.get('budget_exhausted'):message+=' · Hết ngân sách; chạy lại để dùng checkpoint.'
            if stats.get('cancelled'):message+=' · Đã dừng.'
            if stats.get('report_path'):message+=' · Báo cáo: '+stats['report_path']
            if stats.get('report_error'):message+=' · Không ghi được báo cáo.'
            self.director_status.setText(message);self.director_ai_status.setText(message)
        self._director_submit(analyze_project,text,project,chapter_id=chapter,confirmed=confirmed,
            memory_mode=self.director_memory_mode.currentData()[0],context=self.director_memory_mode.currentData()[1],kv='q8_0' if self.director_kv_q8.isChecked() else 'f16',
            checkpoint=checkpoint_path(project,chapter).with_suffix('.narrative-v2.sqlite3') if self.director_resume_ai.isChecked() else None,
            chronological=self.director_chronological.isChecked(),
            budget=self.director_semantic_budget.value(),batch_size=self.director_semantic_batch.value(),
            adaptive_budget=self.director_ai_mode.currentData()=='balanced',
            progress=lambda a,b,c:self.progress_signal.emit(a,b,c),status='Đọc hiểu & phân vai AI · có thể dừng tác vụ.',success=done)

    def _director_import_roles(self):
        from .story_structure import import_role_project
        text=self.director_text.toPlainText()
        if not text.strip():QMessageBox.warning(self,'Thiếu nguồn','Mở truyện gốc trước.');return
        project,chapter=self._director_context()
        if not project:return
        path,_=QFileDialog.getOpenFileName(self,'Nhập bảng phân vai Word','','Word (*.docx)')
        if not path:return
        if self._director_segments and self._director_source==text and any(s.kind=='dialogue' and s.review=='confirmed' for s in self._director_segments):
            QMessageBox.warning(self,'Bảo vệ vai đã xác nhận','Hãy nhập vào chương mới để không ghi đè vai đã xác nhận.');return
        def done(segments):
            self._director_publish(text,(project,chapter),segments)
            self.director_status.setText('Đã nhập bảng Word khớp nội dung; các vai bên ngoài chưa được xác nhận.')
        self._director_submit(import_role_project,text,path,project,chapter,status='Đang đối chiếu bảng Word với truyện gốc…',success=done)

    def _director_probe_models(self):
        from .story_semantic import service_status
        def done(status):
            self._director_verified_models=status['models']
            self.director_semantic_model.clear();self.director_semantic_model.addItems(status['models'])
            self.director_review_ai.setEnabled(status['ready'] and self.director_semantic_model.currentText() in status['models'])
            self.director_ai_status.setText(status['message'])
            self.director_status.setText(status['message'])
        self._director_submit(service_status,self.director_semantic_endpoint.text().strip(),status='Đang kiểm tra dịch vụ AI…',success=done)

    def _director_managed_review(self):
        from .local_ai_runtime import managed_review
        from .story_ai_checkpoint import checkpoint_path
        if not self._director_segments or not self._director_require_current():return
        self._director_collect()
        from time import monotonic
        started=monotonic()
        def done(result):
            segments,stats=result
            self._director_publish(self._director_source,self._director_context_key,segments,reset_page=False)
            from .story_ai_presets import review_summary
            message=review_summary(stats)+f" · {monotonic()-started:.1f} giây."
            if stats.get('memory_groups'):message+=f" Bộ nhớ: {stats['memory_groups']} nhóm."
            if stats.get('disk_memory_groups'):message+=f" Bộ nhớ sự kiện: {stats['disk_memory_groups']} nhóm."
            if stats.get('disk_memory_error'):message+=' Không đọc được kho bằng chứng.'
            if stats.get('context_error'):message+=' '+stats['context_error']
            if stats.get('local_ai_resource',{}).get('memory_guard_triggered'):message+=' RAM thấp; đã dừng trước lượt tiếp theo.'
            rss=stats.get('local_ai_resource',{}).get('sampled_peak_child_rss_bytes')
            if rss is not None:message+=f' Qwen RSS mẫu: {rss/1024**3:.2f} GiB.'
            if stats.get('memory_error'):message+=' Không đọc được bộ nhớ dự án.'
            if stats.get('cancelled'):message+=' Đã dừng.'
            if stats.get('budget_exhausted'):message+=' Hết ngân sách; có thể tiếp tục từ checkpoint.'
            if stats.get('checkpoint_error'):message+=' Lỗi checkpoint; không bảo đảm khôi phục.'
            if stats.get('skipped_targets'):message+=f" {stats['skipped_targets']} câu quá dài cần kiểm tra thủ công."
            if stats.get('checkpoint_unverified_service'):message+=' Máy chủ bên ngoài: không dùng checkpoint.'
            if stats.get('overflow_replanned_groups'):message+=f" Đã chia lại {stats['overflow_replanned_groups']} nhóm."
            if stats['failed']:message+=' Còn phần chưa xử lý; giữ kết quả đã có.'
            self.director_status.setText(message);self.director_ai_status.setText(message)
        self._director_submit(managed_review,self._director_source,self._director_segments,
            memory_mode=self.director_memory_mode.currentData()[0],context=self.director_memory_mode.currentData()[1],kv='q8_0' if self.director_kv_q8.isChecked() else 'f16',
            chronological=self.director_chronological.isChecked(),
            evidence_path=checkpoint_path(*self._director_context()).with_suffix('.evidence.sqlite3') if self.director_chronological.isChecked() else None,
            memory_project=self._director_context() if self.director_project_memory.isChecked() else None,
            checkpoint=checkpoint_path(*self._director_context()) if self.director_resume_ai.isChecked() else None,
            budget=self.director_semantic_budget.value(),batch_size=self.director_semantic_batch.value(),
            progress=lambda a,b,c:self.progress_signal.emit(a,b,c),status='Đang đọc hiểu AI CPU…',success=done)

    def _director_semantic_review(self):
        from .story_scene_ai import scene_review
        if not self._director_segments or not self._director_require_current():return
        self._director_collect()
        model=self.director_semantic_model.currentText().strip()
        if model not in self._director_verified_models:
            self.director_ai_status.setText('Hãy kiểm tra model trước khi đối chứng.');return
        def done(result):
            segments,stats=result
            self._director_publish(self._director_source,self._director_context_key,segments,reset_page=False)
            from .story_ai_presets import review_summary
            message=review_summary(stats) if stats.get('outcome_schema') else stats.get('message') or (f"AI cục bộ: {stats['accepted']}/{stats['submitted']} câu được đề xuất / {stats['calls']} lượt gọi. " + ('Dịch vụ lỗi; giữ kết quả còn lại.' if stats['failed'] else f"Còn {stats.get('remaining_groups',0)} nhóm chưa xử lý. Kiểm tra đề xuất trước khi lưu."))
            if stats.get('skipped_targets'):message+=f" {stats['skipped_targets']} câu quá dài cần kiểm tra thủ công."
            self.director_status.setText(message);self.director_ai_status.setText(message)
            if stats.get('memory_groups'):self.director_ai_status.setText(message+f" Bộ nhớ: {stats['memory_groups']} nhóm.")
            if stats.get('memory_error'):self.director_ai_status.setText(message+' Không đọc được bộ nhớ dự án.')
            if stats['failed'] and not stats.get('overflow_unprocessed_targets'):
                self._director_verified_models=[];self.director_review_ai.setEnabled(False)
        self._director_submit(scene_review,self._director_source,self._director_segments,
            memory_project=self._director_context() if self.director_project_memory.isChecked() else None,
            endpoint=self.director_semantic_endpoint.text().strip(),model=model,budget=self.director_semantic_budget.value(),batch_size=self.director_semantic_batch.value(),
            progress=lambda a,b,c:self.progress_signal.emit(a,b,c),status='Đang đối chứng AI cục bộ…',success=done)

    def _director_speaker_changed(self,item):
        """Only user edits to speaker cells update the in-memory segment immediately."""
        if getattr(self,'_director_refreshing',False) or item.column()!=2:return
        if self._director_dirty or not (0<=item.row()<len(self._director_visible_rows)):return
        row=self._director_visible_rows[item.row()]
        if not (0<=row<len(self._director_segments)):return
        seg=self._director_segments[row]
        if seg.kind!='dialogue':return
        speaker=item.text().strip() or 'Chưa xác định'
        if speaker==seg.speaker and seg.review=='confirmed':return
        seg.speaker=speaker
        seg.method='manual'
        seg.review='confirmed' if speaker!='Chưa xác định' else 'pending'
        from .character_director import refresh_quote_runs
        updated=refresh_quote_runs(self._director_segments, aliases=self._director_quote_aliases, known_names=self._director_quote_names)
        # Defer rebuilding the view until Qt has finished committing the editor.
        QTimer.singleShot(0,self._director_refresh)
        self.director_status.setText(f'Đã đồng bộ thủ công dòng {row+1}: {speaker}. Cập nhật {updated} đề xuất tiếp lời. Nhấn Lưu dự án để ghi SQLite.')

    def _director_collect(self):
        """Edits are synchronized by itemChanged; do not convert AI suggestions to confirmed."""
        return

    def _director_filter_changed(self, *_):
        self._director_review_indices=story_review_indices(self._director_segments,self.director_filter.currentData())
        self.director_page.blockSignals(True)
        self.director_page.setMaximum(max(1,(len(self._director_review_indices)+self._director_page_size-1)//self._director_page_size))
        self.director_page.setValue(1)
        self.director_page.blockSignals(False)
        self._director_refresh_page()

    def _director_refresh_page(self, *_):
        from .story_structure import content_type, LABELS
        table=self.director_table
        offset=(self.director_page.value()-1)*self._director_page_size
        self._director_visible_rows=list(self._director_review_indices[offset:offset+self._director_page_size])
        segments=[self._director_segments[i] for i in self._director_visible_rows]
        source=self._director_source or ''
        self._director_refreshing=True;table.blockSignals(True);table.setUpdatesEnabled(False)
        try:
            table.setRowCount(len(segments))
            for i,s in enumerate(segments):
                review={'confirmed':'Đã xác nhận','pending':'Chưa xác định','suggested':'Luật đề xuất'}.get(s.review,s.review)
                if s.method in ('conflict','semantic-narrative-conflict'):review='Mâu thuẫn · kiểm tra'
                elif s.method=='context-action':review='Hành động · kiểm tra'
                elif s.method=='context-pronoun':review='Đại từ · kiểm tra'
                elif s.method.startswith('context-perspective-'):review='Góc nhìn cảnh · kiểm tra'
                elif s.method=='context-scene-chain':review='Chuỗi hành động · kiểm tra'
                elif s.method=='context-continuation':review='Nối lời · kiểm tra'
                elif s.method=='context-addressed-reply':review='Hỏi đáp · kiểm tra'
                elif s.method=='context-reply-marker':review='Đối chiếu lời đáp · kiểm tra'
                elif s.method=='external-conflict':review='Word · xung đột'
                elif s.method=='external-import':review='Word · kiểm tra'
                elif s.method in ('semantic-local','semantic-scene','semantic-narrative-v2'):review='AI cục bộ · kiểm tra'
                elif s.method in ('context-subject-tag','context-subject-thought','context-scene-focus'):review='Chủ thể cảnh · kiểm tra'
                elif s.method.startswith('context-global-'):review='Đối chiếu toàn truyện · kiểm tra'
                elif s.method.startswith('context-memory-'):review='Bộ nhớ hội thoại · kiểm tra'
                elif s.method=='context-thought':review='Nội tâm · kiểm tra'
                elif s.method=='context-compound':review='Cụm hành động · kiểm tra'
                for col,val in enumerate([LABELS.get(content_type(s),s.kind),s.text.strip()[:190],s.speaker,review,infer_delivery(s,source)]):
                    item=QTableWidgetItem(val)
                    if col==1:item.setToolTip(s.text.strip())
                    if col in (2,3):
                        level, reason = story_evidence(s)
                        item.setToolTip(f'{level}: {reason}')
                    if col!=2 or s.kind!='dialogue':item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                    table.setItem(i,col,item)
        finally:
            table.setUpdatesEnabled(True);table.blockSignals(False);self._director_refreshing=False
        self.director_page_label.setText(f'{offset+1 if segments else 0}–{offset+len(segments)} / {len(self._director_review_indices)} kết quả')

    def _director_refresh(self):
        project=self._director_context_key[0] if self._director_dirty and self._director_context_key else self._director_context()[0]
        existing={}
        if self._director_voice_project==project:
            for i in range(self.director_voices.rowCount()):
                item=self.director_voices.item(i,0);combo=self.director_voices.cellWidget(i,1)
                if item and combo:existing[item.text()]=combo.currentData()
        stored={};manual_names=set()
        self._director_quote_aliases={}
        self._director_quote_names=()
        try:
            from contextlib import closing
            with closing(project_db(project)) as db:
                stored=load_bindings(db)
                manual_names={name for name,_ in list_characters(db)}
                aliases=dict(db.execute('SELECT alias,canonical FROM aliases'))
            if not self._director_dirty:
                self._director_quote_aliases=aliases
                self._director_quote_names=tuple(manual_names)
                apply_aliases(self._director_segments,aliases)
        except Exception:
            logging.exception('Không đọc được hồ sơ phân vai')
        self._director_review_indices=story_review_indices(self._director_segments,self.director_filter.currentData())
        self.director_page.blockSignals(True)
        self.director_page.setMaximum(max(1,(len(self._director_review_indices)+self._director_page_size-1)//self._director_page_size))
        self.director_page.blockSignals(False)
        self.director_table.setEditTriggers(QAbstractItemView.NoEditTriggers if self._director_dirty else self._director_edit_triggers)
        self._director_refresh_page()
        names=['Người kể chuyện']+sorted((manual_names | {s.speaker for s in self._director_segments if s.kind=='dialogue'})-{'Người kể chuyện','Chưa xác định'})
        voices=list_voices()
        signature=(project,tuple(names),tuple(v['name'] for v in voices))
        if signature!=self._director_voice_signature:
            # All character selectors share one read-only voice list model.
            old_model=getattr(self,'_director_voice_model',None)
            model=QStandardItemModel(self.director_voices)
            for label,value in [('Giọng mặc định VieNeu','__default__')]+[(v['name'],v['name']) for v in voices]:
                voice_item=QStandardItem(label);voice_item.setData(value,Qt.UserRole);voice_item.setEditable(False);model.appendRow(voice_item)
            self.director_voices.setUpdatesEnabled(False)
            try:
                self.director_voices.setRowCount(0)
                self.director_voices.setRowCount(len(names))
                for i,name in enumerate(names):
                    item=QTableWidgetItem(name);item.setFlags(item.flags() & ~Qt.ItemIsEditable);self.director_voices.setItem(i,0,item)
                    combo=QComboBox();combo.setModel(model)
                    combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                    combo.setMinimumContentsLength(12)
                    combo.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
                    combo.setMinimumWidth(0)
                    combo.view().setTextElideMode(Qt.ElideRight)
                    desired=existing.get(name,stored.get(name,'__default__'));idx=combo.findData(desired)
                    if idx>=0:combo.setCurrentIndex(idx)
                    self.director_voices.setCellWidget(i,1,combo)
                    self.director_voices.setRowHeight(i,38)
                self._director_voice_model=model
                self._director_voice_signature=signature
                self._director_voice_project=project
            finally:self.director_voices.setUpdatesEnabled(True)
            if old_model is not None:old_model.deleteLater()
        if hasattr(self,'director_manual_speaker'):
            previous=self.director_manual_speaker.currentText()
            self.director_manual_speaker.clear()
            self.director_manual_speaker.addItems(names)
            idx=self.director_manual_speaker.findText(previous)
            if idx>=0:self.director_manual_speaker.setCurrentIndex(idx)
        counts=review_counts(self._director_segments)
        pending=counts['pending'];unknown=counts['unknown'];suggested=counts['suggested']
        self.director_status.setText(f'{sum(bool(s.text.strip()) for s in self._director_segments)} phân đoạn · {len(names)} vai · {pending} lời thoại cần kiểm duyệt.')
        provisional=counts['provisional']
        self.director_review_summary.setText('Nguồn hoặc mã chương đã thay đổi. Hãy phân tích lại trước khi lưu/xuất.' if self._director_dirty else f'{unknown} chưa xác định · {provisional} chưa rõ tên · {suggested} đề xuất cần xác nhận.')

    def _director_require_current(self):
        if self._director_source is None or self._director_dirty or self._director_context()!=self._director_context_key:
            QMessageBox.warning(self,'Cần phân tích lại','Nguồn hoặc mã chương đã thay đổi. Hãy phân tích lại trước khi sửa phân vai.');return False
        return True

    def _director_assign_selected(self):
        if not self._director_segments or not self._director_require_current():return
        self._director_collect()
        speaker=self.director_manual_speaker.currentText().strip()
        if not speaker:return
        rows=sorted({self._director_visible_rows[item.row()] for item in self.director_table.selectedItems() if 0<=item.row()<len(self._director_visible_rows)})
        count=0
        for row in rows:
            if row<len(self._director_segments) and self._director_segments[row].kind=='dialogue':
                seg=self._director_segments[row];seg.speaker=speaker;seg.review='confirmed' if speaker!='Chưa xác định' else 'pending';seg.method='manual';count+=1
        if not count:
            QMessageBox.information(self,'Chọn lời thoại','Hãy chọn một hoặc nhiều dòng lời thoại trong bảng phân vai.')
            return
        from .character_director import refresh_quote_runs
        updated=refresh_quote_runs(self._director_segments, aliases=self._director_quote_aliases, known_names=self._director_quote_names)
        self._director_refresh()
        self.director_status.setText(f'Đã gán thủ công {count} lời thoại cho {speaker}. Cập nhật {updated} đề xuất tiếp lời.')

    def _director_assign_unknown(self):
        if not self._director_require_current():return
        self._director_collect()
        speaker=self.director_manual_speaker.currentText().strip()
        if not speaker:return
        total_unknown=sum(seg.kind=='dialogue' and seg.speaker=='Chưa xác định' for seg in self._director_segments)
        if not total_unknown:return
        if QMessageBox.question(self,'Gán hàng loạt',f'Gán cả {total_unknown} lời thoại chưa xác định cho {speaker}? Chỉ dùng khi đã kiểm tra chúng thuộc cùng người nói.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        count=0
        for seg in self._director_segments:
            if seg.kind=='dialogue' and seg.speaker=='Chưa xác định':
                seg.speaker=speaker;seg.review='confirmed';seg.method='manual';count+=1
        self._director_refresh()
        self.director_status.setText(f'Đã gán {count} lời thoại chưa xác định cho {speaker}.')

    def _director_save(self):
        self._director_collect()
        if self._director_source is None or self._director_dirty or self._director_context()!=self._director_context_key:
            QMessageBox.warning(self,'Cần phân tích lại','Nguồn hoặc dự án chưa khớp kết quả phân vai. Hãy phân tích lại trước khi lưu.');return False
        try:
            from contextlib import closing
            project,chapter=self._director_context()
            with closing(project_db(project)) as db:
                save_chapter(db,chapter,self._director_source,self._director_segments)
                with db:
                    db.executemany('INSERT OR REPLACE INTO voice_bindings VALUES (?,?)',[
                        (self.director_voices.item(i,0).text(),self.director_voices.cellWidget(i,1).currentData())
                        for i in range(self.director_voices.rowCount())])
            self.director_status.setText('Đã lưu chương và phân vai vào SQLite.')
            return True
        except Exception as exc:
            QMessageBox.warning(self,'Không lưu được',str(exc));return False

    def _director_export_feedback(self):
        from .story_feedback import export_feedback
        path,_=QFileDialog.getSaveFileName(self,'Xuất đối chiếu phân vai (gồm nguyên văn truyện)','','ZIP (*.zip)')
        if not path:return
        if not path.lower().endswith('.zip'):path+='.zip'
        if not self._director_save():return
        project,chapter=self._director_context()
        self._director_submit(export_feedback,project,chapter,path,status='Đang xuất dữ liệu đối chiếu…',success=lambda result:self.director_status.setText('Đã xuất đối chiếu: '+result))

    def _director_restore(self):
        project,chapter=self._director_context()
        if not project:QMessageBox.warning(self,'Thiếu dự án','Chọn đường dẫn dự án SQLite.');return
        def done(result):
            source,segments=result
            self._director_publish(source,(project,chapter),segments,replace_text=True)
        self._director_submit(restore_story_project,project,chapter,status='Đang mở chương đã lưu trong nền…',success=done)

    def _director_selected_character(self):
        row=self.director_voices.currentRow()
        return self.director_voices.item(row,0).text() if row>=0 and self.director_voices.item(row,0) else None

    def _director_add_character(self):
        if not self._director_require_current():return
        name,ok=QInputDialog.getText(self,'Thêm nhân vật','Tên nhân vật:')
        if not ok or not name.strip():return
        try:
            with closing(project_db(self._director_context()[0])) as db:add_character(db,name)
            self._director_refresh()
        except Exception as exc:QMessageBox.warning(self,'Nhân vật',str(exc))

    def _director_rename_character(self):
        if not self._director_require_current():return
        old=self._director_selected_character()
        if not old or old=='Người kể chuyện':return
        new,ok=QInputDialog.getText(self,'Đổi tên nhân vật','Tên mới:',text=old)
        if not ok or not new.strip():return
        new=new.strip()
        try:
            self._director_collect()
            with closing(project_db(self._director_context()[0])) as db:rename_character(db,old,new)
            for seg in self._director_segments:
                if seg.speaker==old:seg.speaker=new
            self._director_refresh()
        except Exception as exc:QMessageBox.warning(self,'Đổi tên',str(exc))

    def _director_delete_character(self):
        if not self._director_require_current():return
        name=self._director_selected_character()
        if not name or name=='Người kể chuyện':return
        if QMessageBox.question(self,'Xóa nhân vật',f'Xóa {name}? Lời thoại sẽ trở về Chưa xác định.',QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
        with closing(project_db(self._director_context()[0])) as db:delete_character(db,name)
        for seg in self._director_segments:
            if seg.speaker==name:seg.speaker='Chưa xác định';seg.review='pending';seg.method='manual'
        self._director_refresh()

    def _director_add_alias(self):
        if not self._director_require_current():return
        name=self._director_selected_character()
        if not name or name=='Người kể chuyện':return
        alias,ok=QInputDialog.getText(self,'Thêm biệt danh',f'Biệt danh của {name}:')
        if not ok or not alias.strip():return
        with closing(project_db(self._director_context()[0])) as db:save_alias(db,alias,name)
        self._director_refresh()

    def _director_render(self):
        if self._queue_active or self.queue or self._director_gate.active is not None:
            QMessageBox.information(self,'Đang bận','Hãy hoàn tất tác vụ đang chạy trước.');return
        self._director_collect()
        if not self._director_segments:QMessageBox.warning(self,'Chưa phân tích','Phân tích truyện trước.');return
        if self._director_dirty or self._director_context()!=self._director_context_key:
            QMessageBox.warning(self,'Cần phân tích lại','Nguồn hoặc dự án chưa khớp kết quả phân vai.');return
        mapping={}
        for i in range(self.director_voices.rowCount()):
            mapping[self.director_voices.item(i,0).text()]=self.director_voices.cellWidget(i,1).currentData()
        try:
            if self.director_unresolved.currentData()=='error':
                from .story_reader_author import require_confirmed
                require_confirmed(self._director_source,self._director_segments)
            turns=to_turns(self._director_segments,mapping,unresolved=self.director_unresolved.currentData())
        except ValueError as exc:QMessageBox.warning(self,'Cần kiểm duyệt',str(exc));return
        if not turns:
            QMessageBox.warning(self,'Không có nội dung','Không còn phân đoạn nào để tạo audio.');return
        pending=sum(s.kind=='dialogue' and s.speaker=='Chưa xác định' and bool(s.text.strip()) for s in self._director_segments)
        if pending:
            action='bỏ qua' if self.director_unresolved.currentData()=='skip' else 'đọc bằng giọng người kể chuyện'
            if QMessageBox.question(self,'Vai chưa xác định',f'Có {pending} câu chưa xác định người nói. Tiếp tục {action} các câu này?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        if not self._director_save():return
        def progress(done,total,path):self.progress_signal.emit(done,total,path)
        self._director_submit(render_session,turns,self.director_folder.text().strip(),
            name='Director_'+(self.director_chapter.text().strip() or 'Chuong_001'),
            export_mp3=self.director_mp3.isChecked(),create_srt=True,verify_transcript=self.director_check_audio.isChecked(),
            chunk_size=self.preferences.get('chunk_size',800),progress=progress,
            status='Đang tạo audiobook…',success=self._director_render_done)

    def _director_render_done(self,result):
        self.director_status.setText('Hoàn thành: '+result['folder'])
        self.player_panel.load(result['mp3'] or result['wav']);self.player_toggle.setChecked(True)
        summary=f"{len(result['segments'])} câu · dùng lại {result['reused']} · tạo {result['synthesized']} · {result['duration']:.2f} giây"
        self.director_status.setText(summary)
        issues=set(result['review_rows'])
        for a,b in result['repeated_pcm']: issues.update((a,b))
        if not issues:
            QMessageBox.information(self,'Audiobook đã tạo',summary+'\n'+result['folder'])
            return
        dialog=QDialog(self);dialog.setWindowTitle('Nghe lại audiobook')
        dialog.resize(640,400);layout=QVBoxLayout(dialog)
        label=QLabel(summary+f"\n{len(result['review_rows'])} câu khác kết quả Whisper · {len(result['repeated_pcm'])} cặp trùng âm thanh khác lời. Chọn một dòng để nghe.")
        label.setWordWrap(True);layout.addWidget(label)
        listing=QListWidget();layout.addWidget(listing)
        checks=set(result['review_rows'])
        for i in sorted(issues):
            reason='Whisper cần đối chiếu' if i in checks else 'Trùng âm thanh'
            item=QListWidgetItem(f'Câu {i} · {reason} · line_{i:05d}.wav')
            item.setData(Qt.UserRole,i); listing.addItem(item)
        def listen():
            item=listing.currentItem()
            if item is not None:
                self.player_panel.load(result['segments'][item.data(Qt.UserRole)-1])
                self.player_toggle.setChecked(True)
        button=QPushButton('Nạp câu vào trình phát');button.clicked.connect(listen);layout.addWidget(button)
        listing.itemDoubleClicked.connect(lambda *_:listen())
        listing.setCurrentRow(0)
        dialog.show()
        dialog.setAttribute(Qt.WA_DeleteOnClose)
