from pathlib import Path
from vnvoice.ui_contrast import contrast_ratio

CODE = (Path(__file__).parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8')

def test_overview_removed_and_navigation_kept():
    assert "('⌂  Tổng quan', self._overview_tab())" not in CODE
    assert "('KHÔNG GIAN LÀM VIỆC', (8,))" not in CODE
    assert 'def _overview_tab(' not in CODE
    assert "self._navigate_to_page(last_section if 0 <= last_section < len(self._workspace_sections) else 5)" in CODE
    assert "('Biên tập video', self._scroll_workspace(build_page('Video editor', self._video_tab)))" in CODE

def test_dark_theme_text_contrast():
    for foreground, background in [
        ('#f0f5ff','#0b1730'), ('#d5e4ff','#0c1830'),
        ('#f4f8ff','#294569'), ('#ffffff','#245c9d'),
        ('#b7c8e2','#0c1830'), ('#b2c3dd','#0b1730'),
        ('#aebdd3','#25334a'),
    ]:
        assert contrast_ratio(foreground,background) >= 4.5, (foreground, background)

def test_optional_dependency_boundaries():
    pyproject=(Path(__file__).parents[1]/'pyproject.toml').read_text(encoding='utf-8')
    assert 'tts_vieneu = ' in pyproject
    assert 'subtitle_offline = ' in pyproject
    assert 'speaker_diarization = ' in pyproject
