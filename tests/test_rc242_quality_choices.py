from vnvoice.recognition_workspace import QUALITY_CHOICES, normalize_options
from vnvoice.recognition_director import build_plan
from vnvoice.recognition_presets import recognition_preset
from vnvoice.adaptive_batch import choose_batch


def test_desktop_choices_and_presets():
    modes = [key for _, key in QUALITY_CHOICES]
    assert modes == ['adaptive','fast','speech_first','speech_first_speaker','manual']
    for kind in ('cpu','precision'):
        assert recognition_preset(kind, lambda _: {'ready':True}, lambda _: {'ready':False})['mode'] in modes


def test_default_batch_cannot_run_with_recall():
    plan = build_plan('batch','medium',5,True,True)
    assert plan['speech_first'] and plan['audit']
    assert choose_batch('small',527,8,{'available':12*2**30}) == 0
    assert choose_batch('medium',120,8,{'available':5*2**30}) == 0


def test_legacy_modes_preserved():
    for mode in ('batch','balanced','precise'):
        opts = dict(model_size='small',recognition_mode=mode, gap_recovery=True)
        assert normalize_options(opts)['recognition_mode'] == mode


def test_visible_deep_and_fast_are_distinct():
    assert build_plan('speech_first','small',5,False)['speech_first']
    assert build_plan('speech_first','small',5,True)['deep']
    assert not build_plan('fast','small',5,True)['audit']
    assert build_plan('manual','small',7,False)['options']['beam_size']==7
