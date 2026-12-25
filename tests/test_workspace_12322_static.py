"""Dependency-free static checks for the 12.3.22 workspace patch."""
import ast
import tomllib
from vnvoice import __version__
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_workspace_patch():
    source = (ROOT / 'src/vnvoice/main.py').read_text(encoding='utf-8')
    ast.parse(source)
    assert 'inspector_scroll=QScrollArea()' not in source
    for marker in ('_subtitle_remove_analyze', '_subtitle_coords_changed',
                   "Không thể ghi đè lên video nguồn", "_remove_source_size=None",
                   'math.isfinite(duration)', 'root.addWidget(main, 1)'):
        assert marker in source, marker
    assert tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding="utf-8"))["project"]["version"] == __version__

if __name__ == '__main__':
    test_workspace_patch()
    print('Workspace 12.3.22 static checks: PASS')
