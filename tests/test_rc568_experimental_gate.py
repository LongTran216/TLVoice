import ast
from pathlib import Path
from types import SimpleNamespace as NS

TEXT=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
TREE=ast.parse(TEXT)

def test_split_context_reset():
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='refresh_split_option')
    state={'checked':True}
    widget=NS(**{method:lambda v,k=k:state.update({k:v}) for method,k in [('setChecked','checked'),('setEnabled','enabled'),('setVisible','visible')]})
    env={'self':NS(video_split_clusters=widget)}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<split>','exec'),env)
    env['refresh_split_option'](2)
    assert state==dict(checked=False,enabled=False,visible=False)
    env['refresh_split_option'](0)
    assert state==dict(checked=False,enabled=True,visible=True)

def test_classifier_session_only():
    section=TEXT.split('self.video_classifier_variant = QComboBox()',1)[1].split('speaker_btn = role(',1)[0]
    assert 'setCurrentIndex(0)' in section
    assert '_ui_settings' not in section and 'os.environ' not in section
    assert 'classifier_pair.setVisible(classifier_needed)' in TEXT

def test_busy_guard_precedes_expensive_probes():
    section=TEXT.split('    def _video_diarize_impl',1)[1].split('    def _video_direct_gender_done',1)[0]
    assert section.index('if self._queue_active or self.queue:') < section.index('signature = source_signature(video)') < section.index('valid_model(model_path(variant), variant)')
    assert section.count('if self._queue_active or self.queue:')==1
