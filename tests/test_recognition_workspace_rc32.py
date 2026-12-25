import ast
from pathlib import Path

SOURCE = ((Path(__file__).resolve().parents[1] / 'src/vnvoice/main.py').read_text() + (Path(__file__).resolve().parents[1] / 'src/vnvoice/main_widgets.py').read_text())
PART = SOURCE.split('    def _video_ai_tab(self):',1)[1].split('    def _toggle_asr_advanced',1)[0]


def test_page_width_and_independent_field_pairs():
    assert 'content.setMaximumWidth(' not in PART
    assert 'outer.addWidget(content, 1)' in PART and 'outer.addStretch(' not in PART
    for pair in ('asr_primary_pair','speaker_pair','translation_language_pair','gemini_pair'):
        assert PART.count(f'self.{pair} = _RecognitionPair(')==1
    pair=SOURCE.split('class _RecognitionPair',1)[1].split('class _RecognitionActions',1)[0]
    assert 'self.columns.setDirection(direction)' in pair
    assert 'QBoxLayout.LeftToRight if self.width() >= needed else QBoxLayout.TopToBottom' in pair
    assert not any(term in pair for term in ('takeAt(', 'setParent(', 'deleteLater('))


def test_theme_variants_and_button_contrast():
    node=next(n for n in ast.parse(SOURCE).body if isinstance(n,ast.FunctionDef) and n.name=='_recognition_style')
    from vnvoice.studio_palette import studio_palette, accent_text
    ns={"studio_palette":studio_palette,"accent_text":accent_text};exec(compile(ast.Module(body=[node],type_ignores=[]),'<style>','exec'),ns)
    styles=[ns['_recognition_style'](name) for name in ('dark','light','creative')]
    assert len(set(styles))==3
    for name,style in zip(('dark','light','creative'),styles):
        assert 'recognitionRole="primary"' in style and 'recognitionRole="secondary"' in style
        assert f'background: {studio_palette(name).accent}; color: #ffffff' in style
        assert 'recognitionRole]:disabled' in style
        assert 'recognitionRole]:focus' in style
        assert 'QComboBox QLineEdit' in style
    assert 'self.recognition_workspace.setStyleSheet(_recognition_style(' in SOURCE


def test_translation_and_speaker_visibility():
    assert 'self._gemini_translation_widgets = [self.gemini_pair, self.gemini_tools]' in PART
    # Since RC72, Sherpa count/engine remain visible in gender mode too.
    assert 'self.speaker_pair.setVisible(True)' in PART
    assert 'self.video_speaker_count.setEnabled(True)' in PART
    assert 'self.video_speaker_engine.setEnabled(True)' in PART
    assert 'translation.addWidget(self.gemini_pair)' in PART
    assert 'self.gemini_tools = actions(api_toggle, prompt_toggle)' in PART
    assert PART.index('translation.addWidget(self.translation_actions)') < PART.index('translation.addWidget(self.gemini_tools)')
    assert 'translation.addWidget(self.translation_language_pair)' in PART
    assert 'Kiểm tra engine đã chọn. Model offline: INSTALL_TRANSLATION.bat' not in SOURCE
    assert 'translate.clicked.connect(self._video_translate)' in PART
    assert 'recognize.clicked.connect(start_selected)' in PART
    assert "self._video_recognize(hybrid=mode == 'hybrid')" in PART
    assert 'self._visual_extract_soft()' in PART
