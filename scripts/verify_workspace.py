"""Opt-in Qt geometry smoke test; isolated settings/data, no model inference."""
import os, sys, tempfile, json
from pathlib import Path

def main():
    report = {'status':'UNVERIFIED','platform':sys.platform,'checks':[], 'note':'Geometry and screenshot smoke test only; manual DPI, playback and model acceptance still required.'}
    output=Path(os.environ.get('VNVOICE_WORKSPACE_REPORT') or Path(__file__).resolve().parents[1]/'reports'/'workspace_smoke.json')
    report['qt_scale_factor']=os.environ.get('QT_SCALE_FACTOR','default')
    output.parent.mkdir(parents=True,exist_ok=True)
    exceptions=[]
    previous_hook=sys.excepthook
    sys.excepthook=lambda kind,value,tb: exceptions.append(f"{kind.__name__}: {value}")
    try:
        with tempfile.TemporaryDirectory(prefix='vnvoice-workspace-qa-') as folder:
            os.environ.update(LOCALAPPDATA=folder, APPDATA=folder, USERPROFILE=folder, HOME=folder, VNVOICE_DATA_DIR=str(Path(folder)/"data"))
            from PySide6.QtCore import QSettings, Qt, QEvent, QCoreApplication
            from PySide6.QtWidgets import QApplication, QScrollArea, QTabWidget, QFrame
            from PySide6.QtGui import QPixmap, QColor
            QSettings.setDefaultFormat(QSettings.IniFormat)
            QSettings.setPath(QSettings.IniFormat,QSettings.UserScope,folder)
            QSettings.setPath(QSettings.IniFormat,QSettings.SystemScope,folder)
            from vnvoice.main import MainWindow, STUDIO_STYLE, CLEAN_PANEL_STYLE, _checkbox_visibility_style
            from vnvoice.db import init_db
            init_db()
            app=QApplication([]); app.setStyle('Fusion')
            app.setStyleSheet(STUDIO_STYLE+'\n'+CLEAN_PANEL_STYLE+'\n'+_checkbox_visibility_style())
            window=MainWindow(); window.show(); app.processEvents()
            def resize_test(w,h):
                from vnvoice.workspace_core import fit_client_to_screen
                frame,client=window.frameGeometry(),window.geometry()
                a=window.screen().availableGeometry()
                margins=(client.left()-frame.left(),client.top()-frame.top(),frame.right()-client.right(),frame.bottom()-client.bottom())
                target=fit_client_to_screen((client.x(),client.y(),w,h),(a.x(),a.y(),a.width(),a.height()),margins,(window.minimumWidth(),window.minimumHeight()))
                window.setGeometry(*target)
            try:
                for w,h in ((1024,600),(1280,720),(1600,900),(1920,1080)):
                    resize_test(w,h); app.processEvents()
                    for row in sorted(window._nav_page_map):
                        window.nav.setCurrentRow(row); app.processEvents()
                        page=window.pages.currentWidget()
                        fits = window.width() <= w and window.height() <= h
                        ok=bool(fits and page is not None and page.width()>0 and page.height()>0 and not window.grab().isNull())
                        report['checks'].append({'requested':[w,h], 'actual':[window.width(),window.height()], 'page':int(row), 'fits_requested_size':fits, 'ok':ok})
                # RC35: measure actual shell edges, not only the top-level size.
                from PySide6.QtCore import QPoint
                for w,h in ((1024,600),(1280,720),(1600,900),(1920,1080)):
                    resize_test(w,h)
                    for _ in range(4): app.processEvents()
                    shell=window.centralWidget()
                    expected=shell.rect().adjusted(8,8,-8,-8)
                    regions=[shell.findChild(QFrame,'hero'),window.workspace_splitter,window.player_dock]
                    rects=[v.rect().translated(v.mapTo(shell,QPoint(0,0))) for v in regions]
                    margins_ok=all(abs(r.left()-expected.left())<=1 and abs(r.right()-expected.right())<=1 and expected.contains(r) for r in rects)
                    gaps=[rects[i+1].top()-rects[i].bottom()-1 for i in range(2)]
                    report['checks'].append({'shell_edges':True,'requested':[w,h],'gaps':gaps,'rects':[[r.x(),r.y(),r.width(),r.height()] for r in rects],'ok':bool(margins_ok and all(abs(g-8)<=1 for g in gaps) and abs(rects[0].top()-expected.top())<=1 and abs(rects[-1].bottom()-expected.bottom())<=1)})
                # Player is persistent across tabs; verify both states at every viewport.
                # Check direct geometry, not merely a successful screenshot.
                from PySide6.QtWidgets import QPushButton
                from PySide6.QtCore import QPoint
                for w,h in ((1024,600),(1280,720),(1600,900),(1920,1080)):
                    resize_test(w,h)
                    for opened in (False, True):
                        window.player_toggle.setChecked(opened)
                        window.player_panel.caption.setText('Tên mẫu giọng rất dài ' * 20)
                        for _ in range(4): app.processEvents()
                        dock=window.player_dock
                        controls=[window.player_toggle,window.stop_task,window.preview_result,window.progress_bar]
                        if opened:
                            controls += [window.player_panel.play_button,window.player_panel.stop_button,
                                         window.player_panel.position,window.player_panel.clock]
                            if window.height() >= 720: controls.append(window.player_panel.wave)
                        failures=[]
                        for control in controls:
                            rect=control.rect().translated(control.mapTo(dock,QPoint(0,0)))
                            if (not control.isVisible() or not dock.rect().contains(rect)
                                or control.height()<max(1,control.minimumSizeHint().height())):
                                failures.append(control.objectName() or type(control).__name__)
                        overlap=False
                        for i, first in enumerate(controls):
                            a=first.rect().translated(first.mapTo(dock,QPoint(0,0)))
                            for second in controls[i+1:]:
                                b=second.rect().translated(second.mapTo(dock,QPoint(0,0)))
                                overlap |= a.intersects(b)
                        report['checks'].append({'audio_dock':True,'requested':[w,h],'open':opened,
                            'clipped':failures,'overlap':bool(overlap),'ok':not failures and not overlap
                            and window.width()<=w and window.height()<=h})
                window.player_toggle.setChecked(False)
                # Exercise the actual Clone subtab and responsive direction.
                from PySide6.QtWidgets import QBoxLayout
                clone_row=next(row for row, section in window._nav_section_index.items() if section==1)
                window.nav.setCurrentRow(clone_row)
                clone_tabs=window.pages.currentWidget().widget()
                clone_tabs.setCurrentIndex(0)
                clone=clone_tabs.currentWidget()
                for w,h in ((1920,1080),(1024,600),(1600,900)):
                    resize_test(w,h)
                    for _ in range(4): app.processEvents()
                    direction=clone.columns.direction()
                    widths=[clone.columns.itemAt(i).widget().minimumSizeHint().width() for i in range(clone.columns.count())]
                    expected=QBoxLayout.LeftToRight if clone.width()>=max(900,sum(widths)+28) else QBoxLayout.TopToBottom
                    ok=bool(direction==expected and clone.width()>0 and window.clone_register_btn.isVisible() and not window.clone_register_btn.isEnabled() and not window.clone_test_btn.isEnabled())
                    report['checks'].append({'clone_workspace':True,'requested':[w,h],'width':clone.width(),'direction':str(direction),'ok':ok})
                # Recognition sections are mutually exclusive, preserving values.
                ai_row=next(row for row, section in window._nav_section_index.items() if section==6)
                window.nav.setCurrentRow(ai_row)
                ai_scroll=window.pages.currentWidget()
                report["checks"].append({"asr_only_workspace":True,"ok":set(window.ai_sections)=={"asr","speaker","translation"} and not hasattr(window,"visual_engine")})
                for w,h in ((1024,600),(1280,720),(1920,1080)):
                    resize_test(w,h)
                    for toggle,body in window.ai_sections.values(): toggle.setChecked(False)
                    app.processEvents()
                    for name,(toggle,body) in window.ai_sections.items():
                        toggle.setChecked(True); app.processEvents()
                        open_ok=body.isVisible() and toggle.arrowType()==Qt.DownArrow
                        overflow=ai_scroll.horizontalScrollBar().maximum()
                        toggle.setChecked(False); app.processEvents()
                        closed_ok=body.isHidden() and toggle.arrowType()==Qt.RightArrow
                        report['checks'].append({'recognition_section':name,'requested':[w,h], 'horizontal_overflow':overflow,'ok':bool(open_ok and closed_ok and overflow==0)})
                window.ai_sections['asr'][0].setChecked(True)
                window.video_asr_glossary.setText('exclusive QA')
                window.ai_sections['translation'][0].setChecked(True)
                app.processEvents()
                report['checks'].append({'exclusive_recognition':True,'ok':bool(
                    window.ai_sections['asr'][1].isHidden() and
                    window.ai_sections['translation'][1].isVisible() and
                    sum(t.isChecked() for t,b in window.ai_sections.values())==1 and
                    window.video_asr_glossary.text()=='exclusive QA')})
                window.ai_sections['asr'][0].setChecked(True)
                toggle, panel = window.asr_advanced_toggle, window.asr_advanced_panel
                window.video_asr_glossary.setText('QA glossary')
                for w,h in ((1024,600),(1280,720),(1920,1080)):
                    resize_test(w,h)
                    for model in ('small','paraformer-zh','sensevoice'):
                        window.video_asr_model.setCurrentIndex(window.video_asr_model.findData(model))
                        toggle.setChecked(False)
                        for _ in range(3):
                            toggle.click(); app.processEvents()
                            opened = panel.isVisible() and toggle.arrowType()==Qt.DownArrow
                            intact = panel.isAncestorOf(window.video_asr_glossary) and window.video_asr_glossary.text()=='QA glossary'
                            toggle.click(); app.processEvents()
                            closed = panel.isHidden() and toggle.arrowType()==Qt.RightArrow
                            report['checks'].append({'asr_advanced':model,'requested':[w,h],'ok':bool(opened and closed and intact and ai_scroll.horizontalScrollBar().maximum()==0)})
                # Make ONNX available in the UI without downloading or running a model.
                from unittest.mock import patch
                window.video_asr_model.setCurrentIndex(window.video_asr_model.findData('large-v3-turbo'))
                window.video_source_lang.setText('vi')
                window.video_asr_gap.setChecked(False)
                window.video_asr_gap_rescan.setChecked(False)
                window.video_asr_resume.setChecked(False)
                window.video_asr_mode.setCurrentIndex(window.video_asr_mode.findData('manual'))
                window.video_asr_enhancement.setCurrentIndex(window.video_asr_enhancement.findData('off'))
                window.video_asr_alignment.setCurrentIndex(window.video_asr_alignment.findData('fast'))
                window.asr_profile.setCurrentIndex(window.asr_profile.findData('smart'))
                window.asr_profile.activated.emit(window.asr_profile.currentIndex())
                app.processEvents()
                report['checks'].append({'asr_smart_profile': True, 'ok': all((
                    window.asr_profile.currentData() == 'smart',
                    window.video_asr_model.currentData() == 'large-v3-turbo',
                    window.video_source_lang.text() == 'vi',
                    window.video_asr_glossary.text() == 'QA glossary',
                    window.video_asr_mode.currentData() == 'adaptive',
                    window.video_asr_enhancement.currentData() == 'recall_auto',
                    window.video_asr_alignment.currentData() == 'precise',
                    window.video_asr_gap_verifier.currentData() == 'none',
                    window.video_asr_gap.isChecked(), window.video_asr_gap_rescan.isChecked(),
                    window.video_asr_resume.isChecked(), not window.video_asr_consensus.isChecked(),
                    not window.video_asr_independent.isChecked(), not window.queue,
                ))})
                window.video_asr_gap.setChecked(False)
                report['checks'].append({'asr_profile_manual': True, 'ok': window.asr_profile.currentData() == ''})
                window.video_asr_gap.setChecked(True)
                report['checks'].append({'asr_profile_revert': True, 'ok': window.asr_profile.currentData() == 'smart'})
                with patch('vnvoice.model_manager.inspect_model', side_effect=lambda name: {'ready': name in ('medium', 'large-v3')}):
                    for key, model, language, mode, alignment in (
                        ('cpu', 'medium', 'vi', 'adaptive', 'balanced'),
                        ('precision', 'large-v3', 'zh', 'speech_first', 'precise'),
                    ):
                        window.asr_profile.setCurrentIndex(window.asr_profile.findData(key))
                        window.asr_profile.activated.emit(window.asr_profile.currentIndex())
                        app.processEvents()
                        report['checks'].append({'asr_profile': key, 'ok': all((
                            window.asr_profile.currentData() == key,
                            window.video_asr_model.currentData() == model,
                            window.video_source_lang.text() == language,
                            window.video_asr_mode.currentData() == mode,
                            window.video_asr_alignment.currentData() == alignment,
                            not window.queue, not window.video_asr_consensus.isChecked(),
                        ))})
                with patch('vnvoice.chinese_asr.inspect_asr', return_value={'ready':True,'path':'qa-model'}):
                    window.video_source_lang.setText('zh')
                    for model in ('small','paraformer-zh','sensevoice'):
                        window.video_asr_model.setCurrentIndex(window.video_asr_model.findData(model))
                        window.asr_advanced_toggle.setChecked(True)
                        app.processEvents()
                        whisper = model == 'small'
                        ok = (window.video_asr_model.currentData()==model and
                              window.video_asr_glossary.isVisible()==whisper and
                              window.asr_profile.model().item(window.asr_profile.findData('smart')).isEnabled()==whisper and
                              window.video_asr_resume.isVisible() and not window.asr_model_panel.isVisible())
                        report['checks'].append({'recognition_mode_specific':model,'ok':bool(ok)})
                        window.asr_advanced_toggle.setChecked(False)
                    window.video_asr_model.setCurrentIndex(window.video_asr_model.findData('small'))
                window._refresh_asr_verifiers()
                window._open_model_center(); app.processEvents()
                report['checks'].append({'central_model_controls':True,'ok':bool(window.asr_model_panel.isVisible() and window.music_model_panel.isVisible())})
                window._navigate_to_page(6); app.processEvents()
                window.ai_sections['translation'][0].setChecked(True)
                for w,h in ((1024,600),(1280,720),(1920,1080)):
                    resize_test(w,h)
                    for mode in ('gemini',):
                        window.video_translate_mode.setCurrentIndex(window.video_translate_mode.findData(mode))
                        app.processEvents()
                        ok = (window.video_translate_mode.count()==1 and
                              window.video_gemini_model.isVisible()==(mode=='gemini') and
                              ai_scroll.horizontalScrollBar().maximum()==0)
                        report['checks'].append({'translation_mode_specific':mode,'requested':[w,h],'ok':bool(ok)})
                # RC32: verify width cap, paired controls, stable ownership and theme changes.
                from PySide6.QtWidgets import QBoxLayout
                window.video_translate_mode.setCurrentIndex(window.video_translate_mode.findData('gemini'))
                source_parent = window.video_translation_source.parentWidget()
                target_parent = window.video_target_lang.parentWidget()
                for w,h in ((1024,600),(1280,720),(1920,1080)):
                    resize_test(w,h)
                    for _ in range(4): app.processEvents()
                    pair=window.translation_language_pair
                    widths=[max(200,pair.columns.itemAt(i).widget().minimumSizeHint().width()) for i in range(pair.columns.count())]
                    required=sum(widths)+max(0,len(widths)-1)*pair.columns.spacing()
                    expected=QBoxLayout.LeftToRight if pair.width()>=required else QBoxLayout.TopToBottom
                    ok=(abs(window.recognition_content.width()-ai_scroll.viewport().width())<=1 and pair.columns.direction()==expected and
                        source_parent is window.video_translation_source.parentWidget() and target_parent is window.video_target_lang.parentWidget() and
                        ai_scroll.horizontalScrollBar().maximum()==0)
                    report['checks'].append({'recognition_compact_pair':True,'requested':[w,h], 'content_width':window.recognition_content.width(),'ok':bool(ok)})
                # RC33: switch themes on the live shell and verify the shared accent.
                from vnvoice.studio_palette import studio_palette, PALETTES, accent_text
                from PySide6.QtGui import QPalette
                original_theme = window.preferences['theme']
                for theme in PALETTES:
                    window.preferences['theme'] = theme
                    window._apply_preferences(); app.processEvents()
                    accent = studio_palette(theme).accent
                    ok = (app.palette().color(QPalette.Highlight).name()==accent and
                          app.palette().color(QPalette.HighlightedText).name()==accent_text(accent) and
                          accent in window.recognition_workspace.styleSheet() and
                          accent in app.styleSheet() and not window.player_dock.styleSheet())
                    report['checks'].append({'shared_theme':theme,'ok':bool(ok)})
                # RC44: real disclosure behavior, preservation of controls and single page scroll.
                window._navigate_to_page(4); app.processEvents()
                from PySide6.QtWidgets import QTabWidget
                sections = window.audio_studio_sections
                ok = set(sections)=={'create','edit','mix','library'}
                for key,(toggle,page,frame) in sections.items():
                    toggle.setChecked(True); app.processEvents()
                    ok = ok and page.isVisible() and not isinstance(page,QTabWidget)
                    toggle.setChecked(False); app.processEvents()
                    ok = ok and page.isHidden()
                window._open_audio_studio_section('edit'); app.processEvents()
                ok = ok and sections['edit'][1].isVisible()
                sections['edit'][0].setChecked(False); sections['create'][0].setChecked(True)
                report['checks'].append({'audio_studio_disclosure':True,'ok':bool(ok)})
                window._navigate_to_page(6); app.processEvents()
                # RC37: verify live finish changes without changing shell perimeter.
                from vnvoice.premium_visual import FINISHES
                previous_finish = window.preferences['button_finish']
                for finish in FINISHES:
                    window.preferences['button_finish'] = finish
                    window._apply_preferences(); app.processEvents()
                    shell_rect = window.centralWidget().rect().adjusted(8,8,-8,-8)
                    splitter = window.workspace_splitter
                    rect = splitter.rect().translated(splitter.mapTo(window.centralWidget(),QPoint(0,0)))
                    ok = ('qlineargradient' in app.styleSheet() and 'qlineargradient' in window.recognition_workspace.styleSheet() and shell_rect.contains(rect) and abs(rect.left()-shell_rect.left())<=1 and abs(rect.right()-shell_rect.right())<=1 and not window.grab().isNull())
                    report['checks'].append({'button_finish':finish,'ok':bool(ok)})
                window.preferences['button_finish'] = previous_finish
                window.preferences['theme'] = original_theme
                window._apply_preferences(); app.processEvents()
                window.ai_sections['translation'][0].setChecked(False)
                window.video_asr_glossary.clear()
                window.video_asr_model.setCurrentIndex(window.video_asr_model.findData('small'))
                for key, columns in (('asr', window.asr_advanced_panel), ('speaker', window.speaker_columns)):
                    window.ai_sections[key][0].setChecked(True)
                    if key == 'asr':
                        window.asr_advanced_toggle.setChecked(True)
                    for w,h in ((760,600),(1024,600),(1280,720),(1920,1080)):
                        resize_test(w,h)
                        for _ in range(4): app.processEvents()
                        horizontal = columns.width() >= columns.minimum_width_for_columns()
                        expected = QBoxLayout.LeftToRight if horizontal else QBoxLayout.TopToBottom
                        first, second = (group.geometry() for group in columns.groups)
                        aligned = first.right() < second.left() if horizontal else first.bottom() < second.top()
                        report['checks'].append({'reflow':key,'requested':[w,h],'layout':str(expected),'ok':bool(
                            columns.isVisible() and columns.columns.direction() == expected and aligned
                            and all(columns.rect().contains(group.geometry()) for group in columns.groups)
                            and ai_scroll.horizontalScrollBar().maximum() == 0)})
                for mode in ('gender','speaker','combined'):
                    window.video_speaker_mode.setCurrentIndex(window.video_speaker_mode.findData(mode))
                    app.processEvents()
                    report['checks'].append({'speaker_mode':mode,'ok':bool(
                        window.video_speaker_count.isVisible() and not window.video_speaker_engine.isVisible()
                        and window.video_voice_classify.isHidden() == (mode != 'speaker')
                        and window.video_auto_cast.isHidden() == (mode != 'speaker')
                        and ai_scroll.horizontalScrollBar().maximum()==0)})
                window.video_speaker_count.setValue(2)
                window.speaker_profile.setCurrentIndex(window.speaker_profile.findData('fast'))
                window.speaker_profile.activated.emit(window.speaker_profile.currentIndex())
                report['checks'].append({'speaker_profile': 'fast', 'ok': all((
                    window.speaker_profile.currentData() == 'fast',
                    window.video_speaker_count.value() == 2,
                    window.video_speaker_mode.currentData() == 'speaker',
                    not window.video_auto_cast.isChecked(), not window.video_voice_classify.isChecked(),
                    not window.video_cast_review.isChecked(), not window.queue,
                ))})
                window.video_speaker_count.setValue(3)
                report['checks'].append({'speaker_profile_manual': True, 'ok': window.speaker_profile.currentData() == ''})
                window.video_speaker_count.setValue(2)
                report['checks'].append({'speaker_profile_revert': True, 'ok': window.speaker_profile.currentData() == 'fast'})
                window.ai_sections['speaker'][0].setChecked(False)
                window.ai_sections['asr'][0].setChecked(True)
                # Exercise the removal subtab, not just the outer navigation.
                video_row=next(row for row, section in window._nav_section_index.items() if section==5)
                window.nav.setCurrentRow(video_row)
                tabs=window.pages.currentWidget()
                assert isinstance(tabs,QTabWidget), 'Video workspace must not be wrapped in shared scroll area'
                tabs.setCurrentIndex(1)
                for w,h in ((1280,720),(1600,900),(1920,1080)):
                    resize_test(w,h)
                    for mode in (0,3):
                        window.remove_mode.setCurrentIndex(mode)
                        for iw,ih in ((1920,1080),(2560,1080),(1080,1920)):
                            frame=QPixmap(iw,ih);frame.fill(QColor('#345678'))
                            canvas=window.remove_preview;canvas.setFrame(frame)
                            for _ in range(3):
                                app.processEvents();canvas.parentWidget().adjust_preview()
                            app.processEvents()
                            image=canvas._image_rect()
                            transport=window.remove_seek
                            gap=transport.y()-(canvas.y()+canvas.height())
                            # The canvas should not have tall empty letterbox bands.
                            vertical_blank=canvas.height()-image.height()
                            ancestor=canvas.parentWidget();scroll=False
                            while ancestor is not None:
                                if isinstance(ancestor,QScrollArea):scroll=True
                                ancestor=ancestor.parentWidget()
                            ok=bool(canvas.height()>20 and vertical_blank<=2 and 0<=gap<=40 and not scroll and transport.isVisible())
                            report['checks'].append({'removal_mode':mode,'requested':[w,h],'media':[iw,ih],'canvas':[canvas.width(),canvas.height()],'vertical_blank':vertical_blank,'timeline_gap':gap,'shared_scroll':scroll,'ok':ok})
                task_row = next(row for row, section in window._nav_section_index.items() if section == 8)
                window.nav.setCurrentRow(task_row)
                app.processEvents()
                try:
                    window._queue_active = True
                    window.progress_bar.setRange(0, 0)
                    window._refresh_tasks()
                    indeterminate = window.task_progress.maximum() == 0
                    window._update_progress(2, 4, 'Kiểm tra tiến độ')
                    window._refresh_tasks()
                    determinate = window.task_progress.value() == 50
                    cancellable = window.stop_task.isVisible() and window.stop_task.isEnabled()
                    window.stop_task.click()
                    window._refresh_tasks()
                    cancelling = window.cancel_event.is_set() and not window.stop_task.isEnabled()
                    report['checks'].append({'task_monitor': True, 'ok': bool(indeterminate and determinate and cancellable and cancelling)})
                finally:
                    window.cancel_event.clear()
                    window._queue_active = False
                report['status']='SMOKE_PASS' if report['checks'] and all(c['ok'] for c in report['checks']) else 'FAILED'
            finally:
                window.close(); app.processEvents()
                window.deleteLater(); QCoreApplication.sendPostedEvents(None,QEvent.DeferredDelete); app.processEvents()
                report["checks"].append({"qt_shutdown":True,"ok":not exceptions})
                if exceptions: report["status"]="FAILED"; report["qt_exceptions"]=exceptions
    except Exception as exc:
        report['status']='FAILED'; report['error']=repr(exc)
    finally:
        sys.excepthook=previous_hook
        if exceptions: report["status"]="FAILED"; report["qt_exceptions"]=exceptions
        output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(output, report['status'])
    return 0 if report['status']=='SMOKE_PASS' else 1

if __name__=='__main__':
    sys.exit(main())
