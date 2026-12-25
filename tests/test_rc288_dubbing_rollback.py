from pathlib import Path
import ast
import pytest
from vnvoice.subtitle_dubbing import plan_cue_timing, dubbing_speed_limit
from vnvoice.video_tools import Cue

ROOT = Path(__file__).resolve().parents[1] / 'src/vnvoice'

def test_rc282_alignment_choices_restored():
    source = (ROOT / 'main.py').read_text(encoding='utf-8')
    choices = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == 'self.video_dub_alignment.addItem':
            choices.append((node.lineno, ast.literal_eval(node.args[1])))
    assert [v for _, v in sorted(choices)] == ['adaptive', 'safe', 'custom', 'natural_no_overlap', 'off', 'strict']
    # RC598: keep all historical modes, but choose natural speech by default.
    assert "self.video_dub_alignment.setCurrentIndex(self.video_dub_alignment.findData('natural_no_overlap'))" in source
    for name in ('_video_dub_preflight', '_video_dub_revision', '_dub_calibration_key', '_dub_prediction_settings'):
        assert name not in source
    for name in ('dubbing_preflight', 'dubbing_revision', 'dubbing_calibration'):
        assert not (ROOT / (name + '.py')).exists()

@pytest.mark.parametrize('mode', ['natural', 'sequential'])
def test_removed_alignment_modes_rejected(mode):
    with pytest.raises(ValueError):
        plan_cue_timing([Cue(0, 2000, 'Công cha')], [1000], 2000, alignment_mode=mode)

def test_original_speed_limits():
    assert dubbing_speed_limit('adaptive', 4) == 3
    assert dubbing_speed_limit('safe', 4) == 1.3
    assert dubbing_speed_limit('custom', 1.5) == 1.5
