from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parents[1]
CODE=(ROOT/'src/vnvoice/main.py').read_text(encoding='utf-8')
def test_removal_ui_no_ocr_pro():
    tree=ast.parse(CODE)
    for name in ('_subtitle_removal_tab','_subtitle_balanced_preview','_subtitle_remove_start'):
        node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name)
        body=ast.unparse(node)
        assert 'preview_pro' not in body and 'remove_balanced' not in body and 'OCR + OpenCV' not in body

def test_version_consistency():
    import tomllib
    from vnvoice import __version__
    assert tomllib.loads((ROOT/'pyproject.toml').read_text(encoding="utf-8"))['project']['version']==__version__
