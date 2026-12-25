from pathlib import Path

CODE = (Path(__file__).parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8')

def test_generic_widget_no_longer_forces_background():
    assert 'QWidget { font-family: "Segoe UI"; font-size: 10pt; color: #e7edf7; background-color: #111a2d; }' not in CODE
    assert 'QWidget { font-family: "Segoe UI"; font-size: 10pt; color: #e7edf7; }' in CODE

def test_cleanup_applied_after_all_theme_overrides():
    assert 'ACCESSIBILITY_STYLE if dark else LIGHT_ACCESSIBILITY_STYLE) + \'\\n\' + CLEAN_PANEL_STYLE' in CODE
    assert 'QLabel, QCheckBox, QRadioButton { background-color: transparent; border: none; }' in CODE

def test_creative_not_overwritten_by_neon_palette():
    assert 'if dark and not creative' in CODE

def test_input_background_remains_defined():
    assert 'QLineEdit, QComboBox, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox' in CODE
