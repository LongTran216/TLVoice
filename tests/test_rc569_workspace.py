import ast
from pathlib import Path
from types import SimpleNamespace as NS

SOURCE = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
TREE = ast.parse(SOURCE)

class Widget:
    def __init__(self): self.visible=True; self.enabled=True; self.checked=False
    def setVisible(self,v): self.visible=v
    def setHidden(self,v): self.visible=not v
    def setEnabled(self,v): self.enabled=v
    def isChecked(self): return self.checked
    def setToolTip(self,v): pass

def test_mixer_context_and_layout_transitions():
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='_update_video_mix_controls')
    env={}; exec(compile(ast.Module(body=[node],type_ignores=[]),'<mix>','exec'),env)
    update=env[node.name]
    mode=['replace']; moves=[]
    w=NS(**{k:Widget() for k in ['video_pro_mix','video_mix_panel','_mix_volume_row','video_original_volume','video_narration_volume','_mix_narration_label']})
    w.video_audio_mode=NS(currentData=lambda:mode[0]); w._mix_track_grid=NS(addWidget=lambda *a:moves.append('pro')); w._mix_basic_volumes=NS(insertWidget=lambda *a:moves.append('basic'),indexOf=lambda *a:2)
    update(w); assert not w.video_pro_mix.visible and not moves
    mode[0]='mix'; update(w); assert w.video_pro_mix.visible and not moves
    w.video_pro_mix.checked=True; update(w); assert w.video_mix_panel.visible and moves==['pro','pro']
    for _ in range(100): update(w)
    assert len(moves)==2
    mode[0]='original'; update(w); assert not w.video_mix_panel.visible and not w.video_narration_volume.visible and moves==['pro','pro','basic','basic']
    mode[0]='mix'; update(w); assert w.video_mix_panel.visible and len(moves)==6

def test_model_center_scan_only_on_open():
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='toggle_model_center')
    calls=[]; w=NS(model_center_toggle=NS(setArrowType=lambda a:None),_ui_settings=NS(setValue=lambda *a:None),_refresh_whisper_models=lambda:calls.append('whisper'),_refresh_sherpa=lambda:calls.append('sherpa'))
    env=dict(self=w,model_center=Widget(),Qt=NS(DownArrow=1,RightArrow=2)); exec(compile(ast.Module(body=[node],type_ignores=[]),'<center>','exec'),env)
    env[node.name](False); assert calls==[]
    env[node.name](True); assert calls==['whisper','sherpa']
    env[node.name](False); assert len(calls)==2

def test_initial_scan_guard_and_api_disclosure():
    section=SOURCE.split('    def _settings_tab(self):',1)[1].split('    def _audit_shared_model_cache',1)[0]
    assert "if opened:\n            self._refresh_whisper_models()\n            self._refresh_sherpa()" in section
    assert 'api_body.setVisible(False)' in section and 'local_api.toggled.connect(api_body.setVisible)' in section
    assert '_RecognitionActions(version_button, diagnostics_button)' in section
