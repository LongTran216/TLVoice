from pathlib import Path
from types import SimpleNamespace as S
import numpy as np
from vnvoice.local_asr_segmentation import split_long_span, accept_children
from vnvoice.precision_asr import split_word_segments
from vnvoice.subtitle_quality import asr_review
from vnvoice.video_tools import Cue


def test_shorter_acoustic_split_with_sentence_evidence():
    a=np.full(4*16000,.1,dtype=np.float32); a[30400:33600]=0
    assert len(split_long_span(a,0,len(a)))==1
    assert len(split_long_span(a,0,len(a),sentence_boundaries=True))==2
    a[:]=.1
    assert len(split_long_span(a,0,len(a),sentence_boundaries=True))==1


def test_reject_missing_content():
    assert not accept_children('一二三四五六七八九十', ['一二三四','五六七八'])
    assert accept_children('一二三四。五六七八！',['一二三四','五六七八'])


def test_word_gap_and_short_sentence():
    words=[S(start=0,end=.8,word='你好。'),S(start=.85,end=1.4,word='今天'),S(start=1.9,end=2.5,word='再见')]
    seg=S(start=0,end=2.5,text='你好。今天再见',words=words)
    assert [r.text for r in split_word_segments([seg])]==['你好。','今天','再见']


def test_review_language_and_long():
    cues=[Cue(0,6000,'你好'),Cue(6000,7000,'ありがとう')]
    assert any(i[0]==1 and '5 giây' in i[2] for i in asr_review(cues,language='zh'))
    assert any(i[0]==2 and 'kana' in i[2] for i in asr_review(cues,language='zh'))
    assert not any('kana' in i[2] for i in asr_review(cues,language='ja'))


def test_workspace_ocr_removed():
    code=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert 'section("ocr",' not in code
    assert 'def _visual_recognize(' not in code
    assert 'Trích phụ đề mềm có sẵn' in code
    assert 'def _subtitle_remove_detect_ocr' in code
    assert 'Tùy chỉnh nâng cao' in code


def test_advanced_layout_has_single_ownership():
    code=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    part=code.split('    def _video_ai_tab(self):',1)[1].split('    def _toggle_asr_advanced',1)[0]
    asr=part.split('        speaker_group = QFrame()',1)[0]
    assert 'primary_form = QFormLayout()' in asr and 'self._asr_signal_form = whisper_form' in asr
    assert 'takeAt(' not in asr and 'deleteLater(' not in asr and 'removeWidget(' not in asr
    assert 'tuning.toggled.connect(self._toggle_asr_advanced)' in asr
    assert sum('primary_form.addRow' in line and 'self.video_asr_model)' in line for line in asr.splitlines())==1
    assert asr.count('primary_form.addRow(self.asr_primary_pair)')==1
    pair=next(line for line in asr.splitlines() if 'self.asr_primary_pair = _RecognitionPair' in line)
    for field in ('video_source_lang','asr_profile'):
        assert pair.count('self.'+field+')')==1
    for field in ('video_asr_beam','video_asr_alignment','video_asr_glossary'):
        assert sum('whisper_form.addRow' in line and ("self."+field+")") in line for line in asr.splitlines())==1
    assert asr.count('whisper_form.insertRow(0, \'Chế độ ASR\', self.video_asr_mode)') == 1
    assert asr.count('recovery_form.addRow(self.video_asr_resume)') == 1


def test_smart_profile_preserves_selected_whisper_without_inspecting_models():
    from vnvoice.recognition_presets import recognition_preset

    def unexpected_inspection(model):
        raise AssertionError(model)

    for model in ('small', 'medium', 'large-v3-turbo', 'large-v3'):
        plan = recognition_preset('smart', unexpected_inspection, unexpected_inspection, current_model=model)
        assert plan['model'] == model and plan['language'] is None
        assert plan['mode'] == 'adaptive' and plan['alignment'] == 'precise'
    assert recognition_preset('smart', unexpected_inspection, unexpected_inspection, current_model='sensevoice') is None
