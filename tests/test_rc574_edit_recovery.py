import ast
import sys
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock
import pytest
from vnvoice.media_integrity import source_signature
from vnvoice.speech_workspace import build_speech_map, validated_spans, validated_speech_spans
from vnvoice.speech_first import RATE
from vnvoice.video_tools import Cue
from vnvoice.studio_palette import shell_colors, PALETTES

SOURCE=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE+"\n"+(Path(__file__).resolve().parents[1]/"src/vnvoice/video_recovery_controller.py").read_text(encoding="utf-8"))

def method(name, **globals_):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    env=dict(__name__="vnvoice.main", __package__="vnvoice", **globals_)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<main method>','exec'),env)
    return env[name]

@pytest.fixture
def recovery_dialog(monkeypatch):
    dialog=Mock()
    dialog.exec.return_value=1
    dialog.selection.return_value=([(800,2200)],'balanced')
    dialog.exhaustive.return_value=True
    factory=Mock(return_value=dialog)
    monkeypatch.setitem(sys.modules,'vnvoice.recovery_workspace_dialog',S(RecoveryWorkspaceDialog=factory))
    return dialog,factory

@pytest.fixture
def project(tmp_path):
    path=tmp_path/'video.mp4'; path.write_bytes(b'video')
    sig=source_signature(path)
    def stamp(spans=(),mode='gap_scan'):
        return build_speech_map(dict(schema=1,sample_rate=RATE,mode=mode,duration_seconds=4,speech_spans=list(spans)),path,sig)
    self=S(_video_recovery_context=Mock(return_value=(str(path),sig,'state',[])),
           _video_project_duration=Mock(return_value=4000),_recognition_content=Mock(return_value='dialogue'),
           _video_scan_missing_dialogue=Mock(),_video_prompt_missing_regions=Mock())
    return path,sig,stamp,self

def test_menu_unique_and_contextual():
    block=SOURCE.split('timeline_tools = self.pro_timeline.command_bar',1)[1].split('canvas = self.pro_timeline.canvas',1)[0]
    assert '_video_find_cue' not in block
    assert block.count('_video_recognize_at_point')==1
    assert block.count('_video_scan_missing_dialogue')==0
    assert 'Chỉ quét vùng nghi thiếu' not in block
    assert block.count('_video_recognize_all_missing')==1
    assert 'add_action.setVisible(browser_hidden)' in block
    assert 'delete_action.setVisible(browser_hidden)' in block
    assert 'edit_menu.aboutToShow.connect(refresh_edit_menu)' in block
    assert 'find_shortcut.setContext(Qt.WidgetWithChildrenShortcut)' in SOURCE
    assert 'find_shortcut.activated.connect(self._video_find_cue)' in SOURCE
    assert "menu.addAction('Quét lời thoại bị bỏ sót…'" not in SOURCE
    for name in PALETTES:
        css=shell_colors(name)
        assert 'QToolButton#videoEditCommands' in css
        assert 'QMenu#videoEditMenu::item' in css

def test_valid_empty_distinct_from_invalid(project):
    p,sig,stamp,self=project
    empty=stamp()
    assert validated_speech_spans(empty,p,4000)==()
    assert validated_speech_spans({},p,4000) is None
    assert validated_speech_spans(empty,p,6000) is None
    assert validated_spans({},p,4000)==()
    p.write_bytes(b'changed')
    assert validated_speech_spans(empty,p,4000) is None

@pytest.mark.parametrize('case',['missing','stale','wrong_mode','empty','known','covered'])
def test_recovery_director(project,case):
    p,sig,stamp,self=project
    if case=='missing': self._speech_map_stamp={}
    elif case=='stale': self._speech_map_stamp=dict(stamp(),duration_ms=10000)
    elif case=='wrong_mode': self._speech_map_stamp=stamp(mode='music_gap_scan')
    elif case=='empty': self._speech_map_stamp=stamp()
    else: self._speech_map_stamp=stamp([(RATE,2*RATE)])
    if case=='covered': self._video_recovery_context.return_value=(str(p),sig,'state',[Cue(1000,2000,'hello')])
    box=Mock(); method('_video_recognize_all_missing',QMessageBox=box)(self)
    box.warning.assert_not_called()
    if case in ('missing','stale','wrong_mode'):
        self._video_scan_missing_dialogue.assert_called_once_with(recover=True)
        self._video_prompt_missing_regions.assert_not_called()
    else:
        self._video_scan_missing_dialogue.assert_not_called()
        assert self._video_prompt_missing_regions.call_args.args[-2]==(((1000,2000),) if case=='known' else ())

@pytest.mark.parametrize('current,choice,changed,run',[(True,True,False,True),(True,False,False,False),(False,True,False,False),(True,True,True,False)])
def test_prompt_rechecks_context_and_preserves_user_confirmation(project,current,choice,changed,run,recovery_dialog):
    p,sig,stamp,self=project
    self._video_recovery_current=Mock(side_effect=[current,not changed]); self.video_status=Mock(); self._video_run_missing_regions=Mock()
    dialog,factory=recovery_dialog; dialog.exec.return_value=int(choice)
    box=Mock(); method('_video_prompt_missing_regions',QMessageBox=box,QDialog=S(Accepted=1))(self,str(p),sig,'state',[],[(1000,2000)],'dialogue')
    assert self._video_run_missing_regions.called==run
    if run: assert self._video_run_missing_regions.call_args.kwargs==dict(packed=True,recovery_mode='balanced',all_selected=True)
    if not current: factory.assert_not_called()

def test_user_can_keep_single_budget(project,recovery_dialog):
    p,sig,stamp,self=project
    self._video_recovery_current=Mock(return_value=True)
    self.video_status=Mock()
    self._video_run_missing_regions=Mock()
    dialog,factory=recovery_dialog
    dialog.exhaustive.return_value=False
    method('_video_prompt_missing_regions',QMessageBox=Mock(),QDialog=S(Accepted=1))(self,str(p),sig,'state',[],[(1000,2000)],'dialogue')
    assert self._video_run_missing_regions.call_args.kwargs==dict(packed=True,recovery_mode='balanced')

@pytest.mark.parametrize('recover',[False,True])
def test_scan_completion_routes_once(project,recover):
    p,sig,stamp,self=project
    self._video_recovery_current=Mock(return_value=True); self.video_status=Mock(); self.pro_timeline=Mock(); self._timeline_refresh=Mock(); self._video_autosave_session=Mock(); self.video_asr_resume=Mock(); self.video_asr_resume.isChecked.return_value=False; self.enqueue=Mock()
    box=Mock(); timer=Mock(); method('_video_scan_missing_dialogue',QMessageBox=box,QTimer=timer,PROJECT_DIR=p.parent)(self,recover=recover)
    box.warning.assert_not_called()
    callback=self.enqueue.call_args.kwargs['success']
    callback(dict(schema=1,sample_rate=RATE,mode='gap_scan',duration_seconds=4,speech_spans=[(RATE,2*RATE)]))
    assert self._speech_map_stamp['spans_ms']==[(1000,2000)]
    self._video_prompt_missing_regions.assert_not_called()
    assert not timer.singleShot.called
    assert callable(getattr(self,'_subtitle_completion_pending',None))==recover
    if recover:
        self._subtitle_completion_pending()
        self._video_prompt_missing_regions.assert_called_once()
    assert box.information.called== (not recover)

@pytest.mark.parametrize('visible,locked,selected,busy,linked,expected',[
    (True,False,True,False,False,(False,False,False,True)),
    (False,False,True,False,False,(True,True,True,True)),
    (False,True,True,False,False,(True,False,False,False)),
    (False,False,False,True,False,(True,True,False,False)),
    (False,False,True,False,True,(True,True,True,False)),
])
def test_menu_refresh_context(visible,locked,selected,busy,linked,expected):
    self=S(pro_timeline=S(canvas=S(locked=locked)),_video_selected_row=Mock(return_value=0 if selected else -1),_queue_active=busy,queue=[],_video_loaded_path='v.mp4',_alignment_translation_link={} if linked else None)
    editor=Mock(); editor.isVisible.return_value=visible
    add,delete,recovery=Mock(),Mock(),Mock()
    method('refresh_edit_menu',self=self,editor=editor,add_action=add,delete_action=delete,recovery_menu=recovery)()
    show,enable_add,enable_delete,enable_recovery=expected
    add.setVisible.assert_called_once_with(show); delete.setVisible.assert_called_once_with(show)
    add.setEnabled.assert_called_once_with(enable_add); delete.setEnabled.assert_called_once_with(enable_delete)
    recovery.menuAction.return_value.setEnabled.assert_called_once_with(enable_recovery)
    if visible or locked: self._video_selected_row.assert_not_called()


def test_no_gaps_does_not_prompt_or_submit(project):
    p,sig,stamp,self=project
    self._video_recovery_current=Mock(return_value=True); self.video_status=Mock(); self._video_run_missing_regions=Mock()
    dialog=Mock(); box=Mock(); self._video_offer_completion=Mock()
    method('_video_prompt_missing_regions',QMessageBox=box,QInputDialog=dialog)(self,str(p),sig,'state',[],[],'dialogue')
    box.warning.assert_not_called(); dialog.getItem.assert_not_called(); self._video_run_missing_regions.assert_not_called()
    self._video_offer_completion.assert_called_once_with(str(p),sig,'state')


def test_timecode_group_unifies_manual_and_automatic():
    assert "timing_menu.addAction('Dời timecode…', self._video_choose_shift_scope)" in SOURCE
    assert "timing_menu.addAction('Căn chỉnh theo lời thoại…', self._video_align_existing)" in SOURCE
    assert "timing_menu.addAction('Sửa chồng lấn nhỏ…', self._video_repair_small_overlaps)" in SOURCE
    assert 'edit_menu.addMenu(timing_menu)' in SOURCE
    assert 'menu.addMenu(\'Tối ưu timecode\')' not in SOURCE


def test_deferred_prompt_errors_are_reported(project,recovery_dialog):
    p,sig,stamp,self=project
    self._video_recovery_current=Mock(return_value=True); self.video_status=Mock()
    self._video_run_missing_regions=Mock(side_effect=ValueError('model unavailable'))
    dialog,factory=recovery_dialog
    box=Mock()
    method('_video_prompt_missing_regions',QMessageBox=box,QDialog=S(Accepted=1))(self,str(p),sig,'state',[],[(1000,2000)],'dialogue')
    self._video_run_missing_regions.assert_called_once()
    box.warning.assert_called_once_with(self,'Nhận dạng vùng thiếu','model unavailable')
