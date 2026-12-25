from pathlib import Path
import ast
import pytest
from vnvoice.activity_visual import ACTIVITY_STATES, activity_style
from vnvoice.ui_contrast import contrast_ratio
from vnvoice.premium_visual import FINISHES
ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT/'src/vnvoice/main.py').read_text()

@pytest.mark.parametrize('state', ACTIVITY_STATES)
def test_semantic_color(state):
    text, tip, ink, bg, border = ACTIVITY_STATES[state]
    assert text and tip and contrast_ratio(ink,bg) >= 4.5
    assert f'color:{ink}' in activity_style(state)
    assert f'background:{bg}' in activity_style(state)

def test_status_transitions_and_local_style():
    tree = ast.parse(SOURCE)
    methods = {n.name:ast.get_source_segment(SOURCE,n) for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)}
    for method,state in [('_launch_worker','running'),('_on_worker_waiting','waiting'),('_on_worker_admitted','running'),('request_cancel','cancelling'),('_on_worker_cancelled','ram_pause'),('_task_failed','failed'),('_task_done','completed')]:
        assert '_set_activity_state' in methods[method] and state in methods[method]
    assert methods['_task_done'].index('callback(result)') < methods['_task_done'].index("_set_activity_state('completed')")
    assert 'header_state.setStyleSheet' in methods['_set_activity_state']

def test_disclosure_and_shortcuts():
    assert "self.model_center_toggle.toggled.connect(toggle_model_center)" in SOURCE
    assert "model_center.setVisible(opened)" in SOURCE
    assert "setValue('model_center_open', opened)" in SOURCE
    assert "self.model_center_toggle.setChecked(True)" in SOURCE
    assert 'model_settings_link.clicked.connect(self._open_model_center)' in SOURCE
    assert 'model_link.clicked.connect(self._open_model_center)' in SOURCE
    assert {'sapphire','carbon','halo'} <= FINISHES.keys()
