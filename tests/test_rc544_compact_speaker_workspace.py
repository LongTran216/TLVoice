"""Source contract and executable selection/refresh logic without Qt dependency."""
import ast
from pathlib import Path
from types import SimpleNamespace as NS

SOURCE = Path(__file__).resolve().parents[1] / 'src/vnvoice/main.py'
TEXT = SOURCE.read_text()
PART = TEXT.split('        speaker_group = QFrame()',1)[1].split('        translate_group = QFrame()',1)[0]
TREE = ast.parse(TEXT)


def test_review_routes_unique_and_explicit():
    for callback in ('_video_unified_speaker_review', '_video_auto_acoustic_review',
                     '_video_selected_acoustic_review', '_video_visual_speaker_review', '_video_speaker_context_review'):
        assert PART.count('self.'+callback+')') == 1
    assert 'review_layout.addWidget(_CompactCommandBar(unified_btn, review_methods))' in PART
    assert 'review_methods.setMenu(review_menu)' in PART
    assert "review_toggle = disclosure(" in PART


def test_cast_commands_retained_without_nested_full_width_groups():
    for callback in ('_video_auto_bind_pro', '_video_review_roles', '_video_preview_role_source',
                     '_video_preview_cast_pro', '_video_next_role_cue', '_video_director_pro',
                     '_video_restore_pro', '_video_refresh_speaker_voices'):
        assert PART.count('self.'+callback+')') == 1
    for term in ('Thao tác gán giọng', 'Đồng bộ và thư viện giọng', 'Công cụ nâng cao'):
        assert term not in PART
    assert 'manage_menu.addAction(\'Quét lại thư viện giọng\', lambda: self.refresh_voices())' in PART
    assert 'self._video_character_memory(True)' in PART and 'self._video_character_memory(False)' in PART
    assert 'self._video_edit_speaker_locks(True)' in PART and 'self._video_edit_speaker_locks(False)' in PART
    assert 'bindings_layout.addWidget(_CompactCommandBar(auto_cast_btn, approve_btn, listen_btn, jump_role, manage_btn))' in PART


def test_only_backend_is_hidden_but_worker_contract_retained():
    assert "self.video_speaker_engine.addItem('Sherpa-ONNX · CPU Offline', 'sherpa_onnx')" in PART
    assert 'self.video_speaker_engine.hide()' in PART
    assert '(speaker_count_label, self.video_speaker_count))' in PART
    assert 'setup_layout.addWidget(self.speaker_pair)' in PART
    assert 'self.speaker_pair.setVisible(True)' in PART
    assert 'self.video_speaker_engine.currentData()' in TEXT


def test_selected_role_controls_guard_empty_and_filtered_rows(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, 'shiboken6', NS(isValid=lambda obj: True))
    node = next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name=='sync_role_actions')
    state = NS(row=-1, hidden=False, item=None, count=0)
    enabled={}
    table=NS(rowCount=lambda:state.count, currentRow=lambda:state.row, isRowHidden=lambda r:state.hidden, item=lambda r,c:state.item)
    env=dict(self=NS(video_voice_bindings=table), role_table=table, auto_cast_btn=NS(setEnabled=lambda v:enabled.update(cast=v)), approve_btn=NS(setEnabled=lambda v:enabled.update(approve=v)), listen_btn=NS(setEnabled=lambda v:enabled.update(listen=v)), jump_role=NS(setEnabled=lambda v:enabled.update(jump=v)))
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(SOURCE),'exec'),env)
    for row,hidden,item,expected in [(-1,False,None,False),(0,True,object(),False),(0,False,None,False),(0,False,object(),True)]:
        state.row,state.hidden,state.item=row,hidden,item
        state.count=int(row>=0)
        env['sync_role_actions']()
        assert enabled==dict(listen=expected,jump=expected,cast=bool(state.count),approve=bool(state.count))


def test_refresh_restores_visible_role_by_label():
    node=next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name=='_video_refresh_speaker_voices')
    assert 'selected_label' in ast.unparse(node)
    assert 'table.item(row, 0).text() == selected_label and (not table.isRowHidden(row))' in ast.unparse(node)
    assert 'table.setCurrentCell(row, 0)' in ast.unparse(node)


def test_menu_actions_disabled_by_existing_busy_containers():
    assert 'self.speaker_pair, speaker_settings, speaker_strip, report_strip, review_panel, cast_panel)' in PART
    assert 'self._sync_speaker_controls()' in PART
    assert 'review_toggle.setChecked(selected[\'open_review\'])' in PART
