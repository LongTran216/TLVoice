import ast
from pathlib import Path

SOURCE = ((Path(__file__).resolve().parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8') + (Path(__file__).resolve().parents[1] / 'src/vnvoice/main_widgets.py').read_text(encoding='utf-8'))
TREE = ast.parse(SOURCE)


def test_removed_typography_template_controls_and_handlers():
    labels = {n.value for n in ast.walk(TREE) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    assert not labels.intersection({'Lưu mẫu chữ…', 'Nạp mẫu chữ…', 'Thư viện mẫu chữ…'})
    methods = {n.name for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef)}
    assert not methods.intersection({'_video_save_typography_preset', '_video_load_typography_preset', '_video_typography_library', '_video_apply_typography_preset'})


def test_native_font_and_style_export_wiring_remain():
    assert 'class _BoundedFontCombo(QFontComboBox)' in SOURCE
    assert 'self.video_font_name = _BoundedFontCombo()' in SOURCE
    assert 'self.video_font_name.currentFontChanged' in SOURCE
    assert "font_name=self.video_font_name.currentText().strip() or 'Arial'" in SOURCE
    assert 'self._video_style()' in SOURCE
    assert 'self._video_caption_policy()' in SOURCE
    assert 'self._subtitle_columns = _WorkspaceColumns(typography, effects, compact=True)' in SOURCE
