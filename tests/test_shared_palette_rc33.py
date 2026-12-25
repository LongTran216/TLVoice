from pathlib import Path
from vnvoice.studio_palette import PALETTES, accent_text, studio_palette, shell_colors, preview_transport_style
from vnvoice.ui_contrast import contrast_ratio

SRC=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()

def test_palette_contrast_and_roles():
    for name,p in PALETTES.items():
        for bg in (p.background,p.surface,p.field,p.secondary,p.hover):
            assert contrast_ratio(p.text,bg)>=4.5
        for bg in (p.accent,p.accent_hover,p.accent_pressed):
            assert contrast_ratio(accent_text(p.accent),bg)>=4.5
        assert contrast_ratio(p.muted,p.field)>=4.5
        css=shell_colors(name)
        for selector in ('QFrame#hero','QFrame#studioPlayerDock','QListWidget#studioNav::item:selected','QProgressBar::chunk','QTabBar::tab:selected'):
            assert selector in css
        assert p.accent in preview_transport_style(name)
    assert studio_palette('unknown')==PALETTES['dark']

def test_integration_and_layout():
    assert 'style += shell_colors(self.preferences' in SRC
    assert 'self.player_dock.setStyleSheet' not in SRC
    assert 'hero_layout.addLayout(brand, 1)' in SRC
    assert 'content.setMaximumWidth(1200)' not in SRC
    assert 'scroller.verticalScrollBar().setValue(0)' in SRC
    assert 'casting_strip = actions(' in SRC
    assert 'QPalette.Highlight,p.accent' in SRC
