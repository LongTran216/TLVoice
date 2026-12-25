from pathlib import Path
from vnvoice.studio_palette import studio_palette, shell_colors
from vnvoice.ui_contrast import contrast_ratio

SRC=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()

def test_graphite_palette():
    p=studio_palette('dark')
    assert p.background=='#16171b' and p.accent=='#514c88'
    assert contrast_ratio('#ffffff',p.accent_hover)>=4.5
    assert 'QComboBox::drop-down' in shell_colors('dark')

def test_compact_workflow_source_contract():
    part=SRC.split('    def _video_ai_tab(self):',1)[1].split('    def _toggle_asr_advanced',1)[0]
    assert 'other.setChecked(False)' in part
    assert 'recognition_active_section' in part
    assert 'recognition_panel_' not in part
    assert 'speaker_strip = _CompactCommandBar(speaker_btn)' in part
    assert 'report_strip = _CompactCommandBar(report_btn)' in part
    assert 'setup_layout.addWidget(speaker_strip)' in part
    assert 'speaker_btn.clicked.connect(self._video_diarize)' in part
    assert 'dock_header.addLayout(dock_actions)' in SRC
    assert 'dock_layout.addLayout(dock_actions)' not in SRC
