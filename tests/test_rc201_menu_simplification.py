from pathlib import Path
from vnvoice.recognition_director import build_plan

def test_export_menu_single_entry():
    source=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert "edit_menu.addAction('Xuất phụ đề…', self._video_export_subtitles)" in source
    assert "export_menu.addAction('Lưu ASS'" not in source
    assert 'ASS (*.ass);;SRT (*.srt);;WebVTT (*.vtt);;LRC (*.lrc)' in source

def test_distinct_recognition_modes_preserved():
    source=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    from vnvoice.recognition_workspace import QUALITY_CHOICES, normalize_options
    assert 'for label, value in QUALITY_CHOICES:' in source
    assert [value for _,value in QUALITY_CHOICES] == ['adaptive','fast','speech_first','speech_first_speaker','manual']
    for mode in ('adaptive','fast','batch','balanced','precise','speech_first','speech_first_speaker','manual'):
        assert normalize_options(dict(model_size='small',recognition_mode=mode,gap_recovery=True))['recognition_mode']==mode
    assert build_plan('precise','small',5,False)['speech_first'] is False
    assert build_plan('speech_first','small',5,False)['speech_first'] is True
    assert build_plan('batch','small',5,True)['speech_first'] is True
